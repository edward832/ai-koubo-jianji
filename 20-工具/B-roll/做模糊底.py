#!/usr/bin/env python3
"""模糊底：从原片取该时段画面（按主轨入点和变速），高斯模糊 + 压暗 35%，首尾 0.25 秒渐变，
再叠 Remotion 透明图形层，合成一段不透明 mp4 放「B-roll」轨。（CapCut 自带模糊特效没有可照写的样本，用此替代）
用法：python3 做模糊底.py <项目目录> <原片路径>
需要：分镜工程/src/分镜数据.json、草稿时间/主轨映射.json、B-roll成品/S<编号>_<标题>/图形层_S<编号>.mov
输出：B-roll成品/S<编号>_<标题>/S<编号>_<标题>.mp4（已存在就跳过，不覆盖已用素材）
"""
import glob, json, os, subprocess, sys
proj, SRC = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目"))
import 当前版本 as active
pj = active.load(os.path.join(proj, "项目.json"))
current = active.paths(proj, pj)
plan = json.load(open(current["分镜"]))
main = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/主轨映射.json")))
SIG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../10-地基/B-roll标准.json")))
for p in plan:
    if p["form"] != "模糊底": continue
    st, en = p["start"], p["end"]; w = en - st
    # 这段时间跨过的主轨片段（跨剪切点时分几截取原片再接起来，2026-11-21 路线 2.2 发现）
    pieces = []
    for a, du, ss, sd in main:
        t0, t1 = max(st, a), min(en, a + du)
        if t1 - t0 > 1e-3: spd = sd / du; pieces.append((ss + (t0 - a) * spd, (t1 - t0) * spd, spd, t1 - t0))
    if not pieces: sys.exit(f"S{p['no']} 不在主轨范围里")
    base = active.output_table(proj, pj).parent
    exact = os.path.join(base, f"S{p['no']}_" + __import__("re").sub(r"[\s·/：:]", "", p.get("title", "")))   # 同编号有旧版本目录时按标题找，不拿错
    d = exact if os.path.isdir(exact) else sorted(glob.glob(os.path.join(base, f"S{p['no']}_*")))[0]
    gfx = os.path.join(d, f"图形层_S{p['no']}.mov"); out = os.path.join(d, os.path.basename(d) + ".mp4")
    if os.path.exists(out): print("已存在，跳过", out); continue
    ins, fc = [], ""
    for k, (s0, sdur, spd, _) in enumerate(pieces):
        ins += ["-ss", f"{s0:.3f}", "-t", f"{sdur:.3f}", "-i", SRC]
        fc += f"[{k}:v]setpts=(PTS-STARTPTS)/{spd},fps=30,scale=1080:1920:flags=lanczos,format=yuv420p,setsar=1[p{k}];"
    n = len(pieces)
    fc += "".join(f"[p{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[src];"
    fc += (f"[src]split[sh][b0];"
           f"[b0]gblur=sigma=30:steps=3,colorchannelmixer=rr=0.65:gg=0.65:bb=0.65,format=yuva420p,"
           f"fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={w-0.25:.3f}:d=0.25:alpha=1[bl];"
           f"[sh][bl]overlay=format=auto[bg];[bg][{n}:v]overlay=format=auto,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-i", gfx,
                    "-filter_complex", fc, "-map", "[v]", "-t", f"{w:.3f}", "-r", "30", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-an", out], check=True)
    print("ok", out)
