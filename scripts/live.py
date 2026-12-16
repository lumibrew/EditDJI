"""Render a local 3 s Live MP4 from one or three selected source intervals."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

from catalog import ROOT, connect
from frames import filters, lut
from server import library
from bundle import STYLES, locate

# Creative adjustments run in SDR after technical conversion.
LOOKS = {
    'natural': 'null',
    'island': ("curves=master='0/0.025 0.25/0.205 0.53/0.56 0.82/0.88 1/0.98',"
               "colorbalance=rs=-0.045:bs=0.065:rm=-0.025:bm=0.035:rh=0.025:bh=-0.027,"
               "eq=saturation=1.10"),
    'amber': ("curves=master='0/0.045 0.28/0.245 0.7/0.76 1/0.965',"
              "colorbalance=rs=-0.015:bs=0.035:rm=0.035:bm=-0.035:rh=0.045:bh=-0.055,"
              "eq=saturation=0.94"),
}


def resolve(rows, args):
    items = {x['id']: x for x in library()['items']}
    db = connect()
    try:
        for row in rows:
            uid = row['id']
            x = items.get(uid)
            if not x or x['skip']:
                raise ValueError('原片离线或已排除，请重新选片')
            paths = db.execute('SELECT path,size,mtime FROM files WHERE id=?', (uid,))
            path = next((Path(p) for p, size, t in paths if Path(p).is_file()
                         and Path(p).stat().st_size == size and Path(p).stat().st_mtime_ns == t), None)
            if not path:
                raise ValueError('原片已改变，请重新入库')
            start = float(row['start'])
            if not math.isfinite(start) or start < 0 or start + 3 > x['duration'] + 1e-6:
                raise ValueError('选区无效，请在 Live 候选里重新选取三秒')
            if not (x['mode'] in ('Rec.709', 'Rec.2100 HLG') or lut(x)):
                if not (args.assume_709 and x['mode'] == '待确认'):
                    raise ValueError(f"{x['name']} 色彩模式未确认、暂不支持或缺少对应还原 LUT")
            mark = None
            if args.watermarks:
                name = x['camera'].removeprefix('DJI ').replace(' ', '_') + '__dji_white.png'
                mark = next((p for p in args.watermarks.glob('*.png') if p.name == name), None)
                if not mark or not name.startswith('Osmo_'):
                    raise ValueError('缺少机型水印 ' + name)
            yield x, path, start, mark
    finally:
        db.close()


def render(inputs, args, temp):
    tri = len(inputs) == 3
    cmd = ['ffmpeg', '-v', 'error', '-n', '-filter_complex_threads', '4']
    look = LOOKS.get(args.look)
    if args.look in STYLES:
        style = locate(STYLES[args.look]).relative_to(ROOT).as_posix()
        if any(c in style for c in ("'", "[", "]", ",", ";", ":")):
            raise ValueError('请检查调色文件名')
        look = f"format=gbrp16le,lut3d=file='{style}'"
    chain = []
    idx = 0
    for j, (x, path, start, mark) in enumerate(inputs):
        w, h = (1080, 640) if tri else ((1080, 1920) if x['h'] > x['w'] else (1920, 1080))
        if tri and x['h'] > x['w']:
            raise ValueError('三拼需要三条横向素材，以免过度裁切')
        cmd += ['-threads', '3', '-ss', str(start), '-t', '3.1', '-i', str(path)]
        f = (f'[{idx}:v:0]fps=30:start_time=0,trim=end_frame=90,setpts=PTS-STARTPTS,'
             + filters(x, 1920) + f',scale={w}:{h}:force_original_aspect_ratio=increase,'
             + f'crop={w}:{h},setsar=1,' + look + ',format=yuv420p')
        idx += 1
        if args.sticker and j == len(inputs)//2:
            cmd += ['-loop', '1', '-framerate', '30', '-i', str(args.sticker.resolve())]
            f += (f'[s{j}];[{idx}:v]scale={w//6}:-2,format=rgba,'
                  f'fade=in:0:9:alpha=1,fade=out:80:9:alpha=1[art];'
                  f"[s{j}][art]overlay=x=W*0.06:y='H*0.13-5*sin(t*4.18879)':shortest=1")
            idx += 1
        if mark:
            cmd += ['-i', str(mark.resolve())]
            f += (f'[a{j}];[{idx}:v]scale={w//5}:-2,format=rgba[m{j}];'
                  f'[a{j}][m{j}]overlay=(W-w)/2:H-h-{round(h*.04722)}')
            idx += 1
        chain.append(f + f'[v{j}]')
    if tri:
        chain.append('[v0][v1][v2]vstack=3:shortest=1[out]')
    cmd += ['-filter_complex', ';'.join(chain), '-map', '[out]' if tri else '[v0]',
            '-an', '-map_metadata', '-1', '-frames:v', '90', '-c:v', 'libx264', '-crf', '16',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(temp)]
    subprocess.run(cmd, cwd=ROOT, check=True)
    probe = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(temp)])
    v = json.loads(probe)['streams'][0]
    if int(v['nb_frames']) != 90 or abs(float(v['duration'])-3) > .0001 or (v['width'], v['height']) != (w, h*len(inputs)):
        raise ValueError('输出时长或尺寸异常，请换一个区间')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--rows', nargs='+', type=int, default=[1], help='清单行号，从 1 开始。三行依次为上中下')
    p.add_argument('--look', choices=[*LOOKS, *STYLES], default='natural')
    p.add_argument('--watermarks', type=Path, nargs='?', const=ROOT/'assets/watermarks/white', help='各机型白色 PNG 所在文件夹')
    p.add_argument('--sticker', type=Path, help='透明 PNG，三拼仅加到中间格')
    p.add_argument('--assume-709', action='store_true', help='仅在确认待确认素材为 Rec.709 时使用')
    args = p.parse_args()
    try:
        clips = json.loads(args.manifest.read_text('utf-8-sig'))['clips']
        if len(args.rows) not in (1, 3) or any(n < 1 or n > len(clips) for n in args.rows):
            p.error('指定清单内的一行或三行')
        if args.output.suffix.lower() != '.mp4' or args.output.exists():
            p.error('请选择新的 .mp4 文件名')
        if args.sticker and (args.sticker.suffix.lower() != '.png' or not args.sticker.is_file()):
            p.error('请提供 PNG 贴纸')
        inputs = list(resolve([clips[n-1] for n in args.rows], args))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
            temp = Path(folder)/'live.mp4'
            render(inputs, args, temp)
            with args.output.open('xb') as out:
                out.write(temp.read_bytes())
        print(args.output)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
