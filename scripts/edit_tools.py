"""Local helpers for an editor. RGB frames, pixel coordinates, seconds, Rec.709."""
from pathlib import Path
import argparse
import subprocess
import tempfile
import numpy as np


def smooth_track(points, sigma=1.8):
    """One [x,y] anchor per frame. Split at cuts and occlusions before smoothing."""
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or not len(p) or not np.isfinite(p).all():
        raise ValueError("需要逐帧的有效二维坐标")
    if not 0 < sigma <= 60:
        raise ValueError("请检查平滑半径")
    radius = round(3*sigma)
    weights = np.exp(-0.5*(np.arange(-radius, radius+1)/sigma)**2)
    weights /= weights.sum()
    return np.stack([np.convolve(np.pad(c, radius, mode='edge'), weights, 'valid')
                     for c in p.T], axis=1)


def _box(x, radius):
    summed = np.pad(x, radius+1, mode='reflect').cumsum(1, dtype=float).cumsum(0)
    n = 2*radius+1
    return ((summed[n:-1,n:-1]-summed[:-n-1,n:-1]-summed[n:-1,:-n-1]
             + summed[:-n-1,:-n-1])/(n*n)).astype('f')


def light_skin(rgb, center, radius, strength=0.0):
    """Return a copy. Explicitly supply a tracked face center and radius, no detection."""
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError('需要 RGB uint8 视频帧')
    if not 0 <= strength <= 1 or radius < 1:
        raise ValueError('请检查强度和半径')
    frame = rgb.copy()
    cx, cy = map(round, center)
    h, w = frame.shape[:2]
    if strength == 0 or not (0 <= cx < w and 0 <= cy < h):
        return frame
    r = round(radius)
    left, top = max(0, cx-r), max(0, cy-r)
    crop = frame[top:cy+r, left:cx+r]
    a = crop.astype('f')
    red, green, blue = a.transpose(2,0,1)
    y = .213*red + .715*green + .072*blue
    v,u = np.ogrid[top:top+y.shape[0],left:left+y.shape[1]]
    edge = np.clip((1-((u-cx)/(.91*r))**2-((v-cy)/r)**2)*2.3, 0, 1)
    skin = (np.clip((red-green-3)/14,0,1)*np.clip((red-blue-4)/16,0,1)
            *np.clip((y-52)/44,0,1)*np.clip((240-y)/50,0,1))
    mean = _box(y,4)
    protect = 130/(np.maximum(_box(y*y,4)-mean*mean,0)+130)
    alpha = _box(skin,3)*edge*strength
    delta = .39*(mean-y)*protect + 7.8*(1-((y-142)/155)**2)*(.45+.55*protect)
    crop[:] = np.clip(np.rint(a+alpha[:,:,None]*(delta[:,:,None]+[-.9,.65,1.2])),0,255)
    return frame


def steady_preview(source, dest, start, seconds):
    """Silent two-pass 720p proof of one SDR shot. FFmpeg needs libvidstab."""
    if not np.isfinite([start, seconds]).all() or start < 0 or seconds <= 0:
        raise ValueError('请检查入点和长度')
    source = Path(source).resolve(strict=True)
    dest = Path(dest).resolve()
    if dest.exists() or dest.suffix.lower() != '.mp4':
        raise ValueError('请选择未被占用的 MP4 文件名')
    base = ['ffmpeg','-nostdin','-v','error','-n','-ss',str(start),'-t',str(seconds),
            '-i',str(source),'-map','0:v:0','-an','-map_metadata','-1']
    scale = 'fps=30,scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,format=yuv420p,'
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(base+['-vf',scale+'vidstabdetect=shakiness=6:accuracy=12:result=shot.trf',
                             '-f','null','-'],cwd=work,check=True)
        transform = ('vidstabtransform=input=shot.trf:smoothing=14:optalgo=gauss:'
                     'maxshift=17:maxangle=0.013:optzoom=0:zoom=7:interpol=bicubic')
        subprocess.run(base+['-vf',scale+transform,'-c:v','libx264','-crf','16',str(dest)],
                       cwd=work,check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='对单段 SDR 镜头制作静音防抖预览，不覆盖已有文件')
    p.add_argument('source')
    p.add_argument('dest')
    p.add_argument('--start', type=float, default=0)
    p.add_argument('--seconds', type=float, default=3)
    opt = p.parse_args()
    steady_preview(opt.source, opt.dest, opt.start, opt.seconds)
