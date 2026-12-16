"""Windows first run. Install missing project dependencies only in the local venv."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    if sys.version_info < (3, 12):
        raise SystemExit('请安装 Python 3.12–3.14，详见 docs/start.md')
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            raise SystemExit(f'找不到 {tool}，请安装 FFmpeg 并加入 PATH，详见 docs/start.md')
    py = ROOT/'.venv/Scripts/python.exe'
    if py.is_file() and not (py.parent.parent/'Lib/site-packages/numpy/__init__.py').exists():
        if subprocess.call([sys.executable, '-c', 'import numpy,PIL'], stderr=subprocess.DEVNULL) == 0:
            py = Path(sys.executable)
    if not py.is_file():
        print('首次启动，正在为 EditDJI 创建独立环境…', flush=True)
        subprocess.run([sys.executable, '-m', 'venv', str(ROOT/'.venv')], check=True)
    if subprocess.call([str(py), '-c', 'import numpy,PIL'], stderr=subprocess.DEVNULL):
        if subprocess.call([str(py), '-m', 'pip', '--version'], stderr=subprocess.DEVNULL):
            subprocess.run([str(py), '-m', 'ensurepip'], check=True)
        print('正在为选片台安装 NumPy 和 Pillow，首次安装需要联网…', flush=True)
        subprocess.run([str(py), '-m', 'pip', 'install', '-r', 'requirements.txt'], cwd=ROOT, check=True)
    return subprocess.call([str(py), '-X', 'utf8', 'scripts/server.py', '--open'], cwd=ROOT)


if __name__ == '__main__':
    raise SystemExit(main())
