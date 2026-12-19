#!/usr/bin/env python3
"""方形转竖屏 B 版。单条原速方形主轨 + 1080×1920 透明 B-roll + B 版渐变、三行标题、字幕、系列署名。
20-工具/py 20-工具/出片/方形B版.py <草稿目录> <输出.mp4> [--到 秒] [--淡入淡出 秒] [--进度项目 项目]
输出含原声的中间片，响度处理交给批量预览。只读取草稿及其引用的素材。
"""
import argparse
import json
import math
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

US = 1_000_000
FPS = 30
TITLES = ('标题_一级', '标题_二级', '标题_三级')
GRADIENT = 'B版墨绿渐变'
CREDIT = '系列署名'
LAYERS = ('B-roll', 'B-roll_贴片')


def require(ok, message):
    if not ok:
        raise ValueError('方形 B 版：' + message)


@lru_cache(None)
def font(path, size):
    if path and Path(path).is_file():
        # 苹方在各版 macOS 的字体集合序号可能不同。
        for i in range(64):
            try:
                f = ImageFont.truetype(path, size, index=i)
            except OSError:
                break
            if f.getname() == ('PingFang SC', 'Semibold'):
                return f
    fallback = Path(__file__).resolve().parents[1] / 'Remotion引擎/public/fonts/SourceHanSansCN-Medium.otf'
    return ImageFont.truetype(str(fallback), size)


def draw_line(image, entry, size, cy, color, spacing=0, title=False, credit=False):
    """按 B 版安全区排版，保留字幕逐段强调色。"""
    text = entry['text']
    require(text.strip() and '\n' not in text, '存在空白或多行文字')
    styles = entry.get('styles') or [{}]
    f = font(styles[0].get('font', {}).get('path'), size)
    colors = [color] * len(text)
    if not title and not credit:
        require(len(text) <= 11, f'字幕超过 11 字，请重新断句：{text}')
        for style in styles:
            rgb = style.get('fill', {}).get('content', {}).get('solid', {}).get('color')
            if rgb:
                start, end = style.get('range', [0, len(text)])
                colors[start:end] = [tuple(round(v * 255) for v in rgb[:3])] * (end - start)
    if credit and not text.startswith('─'):
        text = f'─　{text}　─'
        colors = [color] * len(text)
    layer = Image.new('RGBA', image.size)
    pen = ImageDraw.Draw(layer)
    width = pen.textlength(text, font=f) + spacing * (len(text) - 1)
    x = 112 if title else 500 - width / 2
    require(x >= 80 and x + width <= (1000 if title else 900), f'文字超出安全区，请精简：{text}')
    # 统一基线，避免中西文及数字切换时逐字跳动。
    top, bottom = f.getbbox('国', anchor='ls')[1::2]
    baseline = round(cy - (top + bottom) / 2)
    for ch, fill in zip(text, colors):
        pen.text((round(x), baseline), ch, font=f, anchor='ls', fill=fill, stroke_width=1)
        x += pen.textlength(ch, font=f) + spacing
    if not title:
        shadow = Image.new('RGBA', layer.size)
        shadow.putalpha(layer.getchannel('A').filter(ImageFilter.GaussianBlur(2)).point(lambda a: a * .4))
        image.alpha_composite(shadow, (0, 2))
    image.alpha_composite(layer)


def artwork(tmp, tracks, vids, texts, n):
    def entry(seg):
        return json.loads(texts[seg['material_id']]['content'])

    for name in (*TITLES, CREDIT, GRADIENT):
        require(len(tracks.get(name, [])) == 1, f'需要一条常驻的「{name}」')
    path = vids[tracks[GRADIENT][0]['material_id']]['path']
    with Image.open(path) as im:
        require(im.size == (1080, 1920) and 'A' in im.getbands(), '需要 1080×1920 的透明渐变底图')
        header = im.crop((0, 0, 1080, 502)).convert('RGBA')
        footer = im.crop((0, 1180, 1080, 1920)).convert('RGBA')
    for name, (size, y, color, spacing) in zip(TITLES, (
            (56, 237, '#edcf94', 2.5), (82, 328, '#faf4e6', .75), (82, 420, '#ffd38c', .75))):
        line = entry(tracks[name][0])
        require(name == TITLES[0] or len(line['text']) <= 10, f'{name} 超过 10 字')
        draw_line(header, line, size, y, color, spacing, title=True)
    draw_line(footer, entry(tracks[CREDIT][0]), 44, 1422 - 1180, '#ffd38c', 2.8, credit=True)
    header.save(tmp / 'header.png')
    footer.save(tmp / 'footer.png')

    # 每个字幕使用整数帧边界。空档显式留白，不让上一条滞留。
    events = sorted((seg for name, segs in tracks.items() if name.startswith('字幕')
                     for seg in segs), key=lambda seg: seg['target_timerange']['start'])
    require(events, '没有找到字幕轨')
    Image.new('RGBA', (1080, 112)).save(tmp / 'blank.png')
    lines = ['ffconcat version 1.0']
    def add(file, frames):
        if frames > 0:
            lines.extend([f'file {file}', 'option framerate 30', f'duration {frames / FPS:.9f}'])
    last = 0
    for i, seg in enumerate(events):
        tr = seg['target_timerange']
        start = math.ceil(tr['start'] * FPS / US - .0001)
        end = math.ceil((tr['start'] + tr['duration']) * FPS / US - .0001)
        if start >= n:
            break
        require(start >= last and end > start, f'字幕重叠或时长不足一帧：第 {i+1} 行')
        add('blank.png', start - last)
        img = Image.new('RGBA', (1080, 112))
        draw_line(img, entry(seg), 66, 57, '#fffaf0')
        img.save(tmp / f's{i}.png')
        add(f's{i}.png', min(n, end) - start)
        last = min(n, end)
    add('blank.png', n - last)
    lines.extend(['file blank.png', 'option framerate 30'])
    (tmp / 'captions.ffconcat').write_text('\n'.join(lines) + '\n')


def command(args, tmp):
    d = json.loads((args.draft / 'draft_info.json').read_text())
    vids = {v['id']: v for v in d['materials']['videos']}
    texts = {v['id']: v for v in d['materials']['texts']}
    tracks = {}
    for track in d['tracks']:
        name = track.get('name', '')
        if track['segments']:
            require(name in ('主轨', *LAYERS, GRADIENT, CREDIT, *TITLES) or name.startswith('字幕'),
                    f'无法按 B 版解释轨道「{name}」，请核对草稿')
            tracks.setdefault(name, []).extend(track['segments'])
    require(len(tracks.get('主轨', [])) == 1, '需要一段拼好的方形主轨')
    main = tracks['主轨'][0]
    duration = d['duration'] / US
    n = round(min(args.到 if args.到 is not None else duration, duration) * FPS)
    require(n > 0 and args.淡入淡出 >= 0, '时长或淡入淡出参数无效')
    length = n / FPS
    require(main.get('speed', 1) == 1 and main['target_timerange']['start'] == 0
            and abs(main['source_timerange']['duration'] / US - duration) <= 1 / FPS,
            '需要覆盖全片的原速主轨')
    src = vids[main['material_id']]['path']
    meta = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                    '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src], text=True)
    require(meta.strip() == '1080,1080', '主轨需预先裁成 1080×1080，不能直接拉伸')
    artwork(tmp, tracks, vids, texts, n)
    args_in = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-filter_complex_threads', '3',
               '-ss', str(main['source_timerange']['start'] / US), '-threads', '3', '-i', src,
               '-i', tmp / 'header.png', '-i', tmp / 'footer.png',
               '-f', 'concat', '-safe', '0', '-i', tmp / 'captions.ffconcat']
    graph = [f'[0:v]fps=30,tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={n},'
             'settb=1/30,setpts=N,pad=1080:1920:0:502:color=0x0d201e,setsar=1[base]',
             '[base][1:v]overlay=repeatlast=1[v0]']
    # 全屏透明动画自行遮住标题。下方渐变、单行字幕和署名始终置顶。
    layers = [s for name in LAYERS for s in tracks.get(name, []) if s['target_timerange']['start'] / US < length]
    for i, seg in enumerate(sorted(layers, key=lambda s: s['render_index'])):
        source = vids[seg['material_id']]
        require((source['width'], source['height']) == (1080, 1920) and seg.get('speed', 1) == 1,
                'B-roll 需为原速 1080×1920 图层，方形插画请用透明画布承载')
        tr = seg['target_timerange']
        start = round(tr['start'] * FPS / US)
        frames = round(tr['duration'] * FPS / US)
        args_in += ['-ss', str(seg['source_timerange']['start'] / US), '-threads', '1', '-i', source['path']]
        graph += [f'[{4+i}:v]fps=30,trim=end_frame={frames},format=yuva420p,settb=1/30,setpts=N+{start}[l{i}]',
                  f'[v{i}][l{i}]overlay=eof_action=pass:repeatlast=0[v{i+1}]']
    fade = min(args.淡入淡出, length / 2)
    af = f"aresample=48000,volume={float(main.get('volume', 1))},apad,atrim=end_sample={n*1600},asetpts=N/SR/TB"
    if fade:
        af += f',afade=t=in:d={fade},afade=t=out:st={length-fade}:d={fade}'
    graph += [f'[v{len(layers)}][2:v]overlay=y=1180:repeatlast=1[ft]',
              '[3:v]format=yuva420p,fps=30[cc]', '[ft][cc]overlay=y=1280:eof_action=pass[v]',
              f'[0:a]{af}[a]']
    return length, args_in + ['-filter_complex', ';'.join(graph), '-map', '[v]', '-map', '[a]', '-t', str(length),
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-threads', '5',
                              '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-colorspace', 'bt709',
                              '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', args.out]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('draft', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--到', type=float)
    ap.add_argument('--淡入淡出', type=float, default=0)
    ap.add_argument('--进度项目')
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        length, cmd = command(args, Path(directory))
        if args.进度项目:
            from 进度 import update
            cmd[1:1] = ['-progress', 'pipe:1', '-nostats']
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as proc:
                last = 0
                for line in proc.stdout:
                    if line.startswith('out_time_us=') and time.monotonic() - last > 2:
                        update(args.进度项目, '出片', pct=min(100, int(line.split('=')[1]) / 1e4 / length))
                        last = time.monotonic()
                if proc.wait():
                    raise SystemExit(proc.returncode)
        else:
            subprocess.run(cmd, check=True)
    print(f'ok {args.out} {length:.2f} 秒，方形 B 版')


if __name__ == '__main__':
    main()
