#!/usr/bin/env python3
"""不打开 CapCut，按草稿 draft_info.json 用 ffmpeg 合成一版「预览成片」（CapCut 导出不了时的替代，也可用来自检）。
用法：python3 预览合成.py <草稿文件夹> <输出.mp4> [--到 秒] [--淡入淡出 0.03]（只合成前若干秒，试跑用）
- 主轨：按片段的素材入点、时长、倍速剪接（音频同倍速不变调），音量按片段 volume
- 其他视频轨（B-roll、贴片、压暗）：按时间叠上去（mov 带透明，png 静图）
- 文字轨（字幕、标题）：用 PIL 画成透明图叠上去（本机 ffmpeg 没有字幕滤镜），思源黑体
注意：这是近似预览——降噪、CapCut 字幕描边细节等以 CapCut 导出为准。
"""
import argparse, json, os, subprocess, tempfile
ap = argparse.ArgumentParser(); ap.add_argument("draft"); ap.add_argument("out"); ap.add_argument("--到", type=float); ap.add_argument("--淡入淡出", type=float, default=0, help="主轨每段声音首尾淡入淡出秒数（剪点规矩 0.03）"); ap.add_argument("--进度项目", help="项目目录：渲染百分比写进它的进度页（进度.py，）")
a = ap.parse_args()
d = json.load(open(os.path.join(a.draft, "draft_info.json"))); US = 1e6
if any(t.get("name") == "B版墨绿渐变" for t in d["tracks"]):
    from 方形B版 import main as render_square
    render_square()
    raise SystemExit(0)
vids = {v["id"]: v for v in d["materials"]["videos"]}; texts = {t["id"]: t for t in d["materials"]["texts"]}
total = d["duration"] / US if not a.到 else a.到
main = d["tracks"][0]["segments"]
inputs = []; fc = []; vlab = []; alab = []
for i, s in enumerate(main):
    ss = s["source_timerange"]["start"] / US; sd = s["source_timerange"]["duration"] / US; sp = s.get("speed", 1.0); vol = s.get("volume", 1.0)
    st = s["target_timerange"]["start"] / US
    if st >= total: break
    inputs += ["-ss", f"{ss:.3f}", "-t", f"{sd:.3f}", "-i", vids[s["material_id"]]["path"]]   # 每段单独快速定位，不从头解码
    fc.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{sp},fps=30,scale=1080:1920:flags=bicubic,setsar=1[v{i}]")
    fd = a.淡入淡出; od = sd / sp
    fade = f",afade=t=in:d={fd},afade=t=out:st={max(0, od - fd):.3f}:d={fd}" if fd else ""
    fc.append(f"[{i}:a]asetpts=PTS-STARTPTS,atempo={sp},volume={vol}{fade}[a{i}]")
    vlab.append(f"[v{i}]"); alab.append(f"[a{i}]")
n = len(vlab)
fc.append("".join(v + a_ for v, a_ in zip(vlab, alab)) + f"concat=n={n}:v=1:a=1[base][aout]")
cur = "[base]"; k = n
for t in d["tracks"][1:]:
    if t["type"] != "video": continue
    for s in sorted(t["segments"], key=lambda x: x.get("render_index", 0)):
        st = s["target_timerange"]["start"] / US; du = s["target_timerange"]["duration"] / US
        if st >= total: continue
        p = vids[s["material_id"]]["path"]
        if p.lower().endswith((".png", ".jpg")):
            inputs += ["-loop", "1", "-t", f"{min(du, total - st) + 0.1:.3f}", "-i", p]
        else:
            inputs += ["-i", p]
        fc.append(f"[{k}:v]scale=1080:1920,format=yuva420p,setpts=PTS-STARTPTS+{st}/TB[o{k}]")
        fc.append(f"{cur}[o{k}]overlay=eof_action=repeat:enable='between(t,{st},{st+du})'[c{k}]"); cur = f"[c{k}]"; k += 1
# 文字（字幕、标题）：本机 ffmpeg 没有字幕滤镜，用 PIL 画成透明 PNG，再按时间拼成一条叠加流
from PIL import Image, ImageDraw, ImageFont
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Remotion引擎/public/fonts")
HEAVY = ImageFont.truetype(os.path.join(FD, "SourceHanSansCN-Heavy.otf"), 69)
T1 = ImageFont.truetype(os.path.join(FD, "SourceHanSansCN-Heavy.otf"), 81)
light = os.path.join(FD, "SourceHanSansCN-Light.otf"); T2 = ImageFont.truetype(light if os.path.exists(light) else os.path.join(FD, "SourceHanSansCN-Heavy.otf"), 76)
# 本次字幕图片只需保留到 ffmpeg 退出。异常退出也清理，不扫描外部目录。
with tempfile.TemporaryDirectory(prefix="koubo-subs-") as tmp:
    def png(name, draw_fn):
        im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im)); f = os.path.join(tmp, name); im.save(f); return f
    def spaced(dr, x, y, txt, font, sp, **kw):
        for ch in txt:
            dr.text((x, y), ch, font=font, **kw); x += dr.textlength(ch, font=font) + sp
    blank = png("blank.png", lambda dr: None)
    events = []
    titles = {}
    for t in d["tracks"]:
        if t["type"] != "text": continue
        for s in t["segments"]:
            st = s["target_timerange"]["start"] / US; en = st + s["target_timerange"]["duration"] / US
            txt = json.loads(texts[s["material_id"]]["content"])["text"]
            if t.get("name") in ("标题_一级", "标题_二级", "标题_三级"): titles[t["name"]] = txt
            elif st < total: events.append((st, min(en, total), txt))
    events.sort()
    lst = [];  now = 0.0
    for n, (st, en, txt) in enumerate(events):
        if st > now: lst.append((blank, st - now))
        def f(dr, txt=txt):
            w = dr.textlength(txt, font=HEAVY); x = (1080 - w) / 2
            dr.text((x + 3, 1310 + 3), txt, font=HEAVY, fill=(0, 0, 0, 140))
            dr.text((x, 1310), txt, font=HEAVY, fill=(247, 247, 247, 255), stroke_width=3, stroke_fill=(0, 0, 0, 230))
        lst.append((png(f"s{n}.png", f), max(0.04, en - max(st, now)))); now = max(now, en)
    if now < total: lst.append((blank, total - now))
    cl = os.path.join(tmp, "subs.txt")
    open(cl, "w").write("".join(f"file '{p_}'\nduration {du:.3f}\n" for p_, du in lst) + f"file '{lst[-1][0]}'\n")
    inputs += ["-f", "concat", "-safe", "0", "-i", cl]
    fc.append(f"[{k}:v]format=yuva420p,fps=30[subs]"); fc.append(f"{cur}[subs]overlay=eof_action=pass[cs]"); cur = "[cs]"; k += 1
    def tf(dr):
        for key, font, y, sp in (("标题_一级", T1, 190, 12.5), ("标题_二级", T2, 292, 11), ("标题_三级", T2, 394, 11)):
            tx = titles.get(key, "")
            spaced(dr, 77 + 2.5, y + 2.5, tx, font, sp, fill=(0, 0, 0, 140)); spaced(dr, 77, y, tx, font, sp, fill=(255, 255, 255, 255))
    tpng = png("title.png", tf)
    inputs += ["-loop", "1", "-t", f"{total + 0.1:.3f}", "-i", tpng]
    fc.append(f"[{k}:v]format=yuva420p[ttl]"); fc.append(f"{cur}[ttl]overlay=eof_action=pass[vout]"); k += 1
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-r", "30", a.out]
    if a.进度项目:   # 读 ffmpeg 的 -progress，把渲染百分比写进进度页
        import sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from 进度 import update
        cmd[1:1] = ["-progress", "pipe:1", "-nostats"]; pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True); last = 0
        update(a.进度项目, "出片", pct=0, note=os.path.basename(a.out).replace("_预览_raw.mp4", ""))
        for ln in pr.stdout:
            if ln.startswith("out_time_us=") and time.time() - last > 2:
                try: update(a.进度项目, "出片", pct=int(ln.split("=")[1]) / 1e6 / total * 100); last = time.time()
                except ValueError: pass
        if pr.wait(): raise SystemExit(pr.returncode)
    else: subprocess.run(cmd, check=True)
    print("ok", a.out, f"{total:.2f} 秒，叠加 {k-1} 层")
