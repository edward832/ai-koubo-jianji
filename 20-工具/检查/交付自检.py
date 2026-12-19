#!/usr/bin/env python3
"""只读检查现行成片。--交付 比较已登记交付副本，--抽帧 生成逐点实帧供人工复核。"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '项目'))
import 步骤
import 当前版本 as active


def digest(f):
    h = hashlib.sha256()
    with f.open('rb') as source:
        for chunk in iter(lambda: source.read(2**20), b''):
            h.update(chunk)
    return h.digest()


def verify(f, length):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=index,codec_type,width,height,avg_frame_rate,sample_rate,duration:packet=stream_index,pts_time,duration_time',
        '-of', 'json', f]))
    streams = {s['codec_type']: s for s in data['streams']}
    v, a = streams['video'], streams['audio']
    if (v['width'], v['height'], Fraction(v['avg_frame_rate'])) != (1080, 1920, 30):
        raise ValueError('画幅或帧率不符')
    for stream in (v, a):
        if abs(float(stream['duration']) - length) > .05:
            raise ValueError('音视频时长与成片单不同')
        packets = sorted((float(p['pts_time']), float(p['duration_time'])) for p in data['packets']
                         if p['stream_index'] == stream['index'])
        if not packets or abs(packets[0][0]) > .05 or any(
                abs(t + dt - nxt) > .001 for (t, dt), (nxt, _) in zip(packets, packets[1:])):
            raise ValueError(stream['codec_type'] + ' 时间不连续')


def capture(f, layers, dest):
    from PIL import Image, ImageDraw
    width = 180
    sheet = Image.new('RGB', (width * min(5, len(layers)), 350 * ((len(layers)+4)//5)), '#152322')
    draw = ImageDraw.Draw(sheet)
    for i, s in enumerate(layers):
        key = s['key']
        if not s['start'] <= key < s['end']:
            key = (s['start'] + s['end'])/2
        raw = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(key), '-threads', '2',
             '-i', f, '-frames:v', '1', '-vf', 'scale=180:320', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
        x, y = (i % 5)*width, (i//5)*350
        sheet.paste(Image.frombytes('RGB', (180, 320), raw), (x, y))
        draw.text((x+8, y+328), f"{i+1:02d}   {key:.2f}s", fill='white')
    with dest.open('xb') as fp:
        sheet.save(fp, format='JPEG', quality=92)


def check(p, args):
    pj = active.load(p/'项目.json')
    f = active.video(p, pj)
    if args.交付:
        copy = p / pj['本地交付']['video']
        if digest(f) != digest(copy):
            raise ValueError('交付副本与当前预览内容不同')
        f = copy
    paths = active.paths(p, pj)
    if pj.get('跳过', {}).get('B-roll 制作并插入', {}).get('原话'):
        layers, length = [], active.load(paths['草稿'])['duration']/1e6
        note = '已记录跳过动画'
    else:
        layers, length = active.check_tracks(paths, pj)
        profile = active.profile_for(pj)
        note = f"画面 {active.coverage(layers, length, profile):.1%}" if profile else '普通口播'
    verify(f, length)
    if args.抽帧 and layers:
        capture(f, layers, args.抽帧/(p.name+'.jpg'))
    print(f"{p.name}  {len(layers)} 处  {note}  {f.name}", flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('projects', nargs='+')
    ap.add_argument('--交付', action='store_true')
    ap.add_argument('--抽帧', type=Path)
    args = ap.parse_args()
    if args.抽帧:
        args.抽帧.mkdir(parents=True, exist_ok=True)
    failed = False
    for project in args.projects:
        try:
            check(Path(步骤.find(project)), args)
        except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
            failed = True
            print(project, '未通过', error, file=sys.stderr)
    sys.exit(int(failed))
