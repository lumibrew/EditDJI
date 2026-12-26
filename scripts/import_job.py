"""Local single-job folder import with progress supplied by the CLI."""
import os, sys, subprocess, threading, re
from pathlib import Path
from catalog import ROOT

state={'phase':'idle'}
lock=threading.Lock()
PICKER=r"""
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$dlg = New-Object System.Windows.Forms.FolderBrowserDialog
$dlg.Description = 'EditDJI - Select a video folder'
$dlg.ShowNewFolderButton = $false
if ($dlg.ShowDialog() -eq 'OK') { [Console]::Write($dlg.SelectedPath) }
$dlg.Dispose()
"""
def pick():
    return subprocess.check_output(['powershell.exe','-NoProfile','-STA','-Command',PICKER],
         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).decode('utf-8-sig').strip()

def start(folder,recursive=True):
    if not lock.acquire(blocking=False):return False
    state.clear()
    state.update(phase='running',step=0,message='等待选择文件夹' if not folder else '检查文件夹')
    threading.Thread(target=worker,args=(folder,recursive),daemon=True).start()
    return True

def worker(folder,recursive):
    try:
        raw=folder.strip().strip('"') or pick()
        if not raw:
            state.update(phase='cancelled',message='已取消选择')
            return
        path=Path(raw)
        if not path.is_absolute() or not path.is_dir() or path==path.parent:
            raise ValueError('请选择有效的活动文件夹，不能直接导入整块磁盘。')
        state.update(album=path.name,message='扫描活动目录')
        proc=subprocess.Popen([sys.executable,'-X','utf8','-u',str(ROOT/'scripts/import_media.py'),*([] if recursive else ['--flat']),str(path)],
            cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        (ROOT/'logs').mkdir(exist_ok=True)
        with (ROOT/'logs/import.log').open('w',encoding='utf8') as log:
            for line in proc.stdout:
                log.write(line)
                if line.startswith('STEP '):
                    _,step,msg=line.strip().split(' ',2)
                    state.update(step=int(step),message=msg,percent=0)
                elif line.startswith('PROGRESS '):
                    state.update(percent=int(line.split()[1]))
                elif line.startswith('SKIP 4'):
                    state.update(skipped=True)
                elif line.startswith('files '):state.update(count=int(line.split()[1]))
                elif line.startswith('FAILED '):state['errors']=state.get('errors',0)+1
        if proc.wait():raise RuntimeError
        state.update(phase='done',step=6,percent=100,message='入库完成' if state.get('count') else '此目录没有支持的视频')
    except ValueError as exc:state.update(phase='error',message=str(exc))
    except Exception:state.update(phase='error',message='导入失败，请尝试粘贴目录路径或查看 logs/import.log')
    finally:lock.release()

