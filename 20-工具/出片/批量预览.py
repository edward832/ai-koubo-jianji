#!/usr/bin/env python3
"""按项目现行草稿出片。已存在的同版预览可复用，--重做 强制重出，不挪动历史版本。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'项目'), str(HERE.parent/'检查')]
import 步骤
import 当前版本 as active
from 交付自检 import verify


def one(proj):
    pj = active.load(proj/'项目.json')
    files = active.paths(proj, pj)
    src, out = files['草稿'], files['成片']
    draft = active.load(src)
    duration = draft['duration']/1e6
    if out.is_file() and out.stat().st_mtime_ns >= src.stat().st_mtime_ns and not args.重做:
        verify(out, duration)
        return f'复用 {out.name}'
    square = active.square(pj) or any(t.get('name') == 'B版墨绿渐变' for t in draft['tracks'])
    engine = HERE / ('方形B版.py' if square else '预览合成.py')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        raw, result = Path(tmp)/'raw.mp4', Path(tmp)/'result.mp4'
        subprocess.run([sys.executable, engine, src.parent, raw, '--淡入淡出', '0.03', '--进度项目', proj], check=True)
        samples = round(duration*30)*1600
        filt = ('aresample=48000,apad=pad_dur=0.4,highpass=f=65,afftdn=nr=4:nf=-54:tn=0:gs=5,'
                f'atrim=start_sample=1200:end_sample={samples+1200},asetpts=N/SR/TB,'
                f'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad,atrim=end_sample={samples},asetpts=N/SR/TB')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',raw,'-c:v','copy','-af',filt,
                        '-c:a','aac','-ar','48000','-b:a','192k','-movflags','+faststart',result], check=True)
        verify(result, duration)
        result.replace(out)
    subprocess.run([sys.executable, HERE/'进度.py', proj, '出片', '--完成'], check=True, stdout=subprocess.DEVNULL)
    return f'完成 {out.name}'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('projects', nargs='+')
    ap.add_argument('--并行', type=int, default=2)
    ap.add_argument('--重做', action='store_true')
    args = ap.parse_args()
    projects = list(dict.fromkeys(Path(步骤.find(p)).resolve() for p in args.projects))
    for project in projects:
        步骤.gate(project, 9)
    with ThreadPoolExecutor(args.并行) as pool:
        for message in pool.map(one, projects):
            print(message, flush=True)
