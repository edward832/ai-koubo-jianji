#!/usr/bin/env python3
"""按分镜数据的关键帧时刻，从原片取同一画面，存成 分镜工程/帧/<编号>.jpg（1080×1920），给定格预览当底图。
用法：python3 抽人像帧.py <项目目录> <原片路径>
需要：<项目>/03-B_roll/分镜工程/src/分镜数据.json（每点有 no、key）、<项目>/03-B_roll/草稿时间/主轨映射.json
"""
import json, os, subprocess, sys
proj, src = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目"))
import 当前版本 as active
pj = active.load(os.path.join(proj, "项目.json"))
current = active.paths(proj, pj)
plan = json.load(open(current["分镜"]))
main = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/主轨映射.json")))
out = current["草案"].parent / "帧"; os.makedirs(out, exist_ok=True)
def src_of(t):
    for st, du, ss, sd in main:
        if st <= t < st + du: return ss + (t - st) * sd / du
for p in plan:
    s = src_of(p["key"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", src, "-frames:v", "1", "-vf", ("scale=1080:1080,pad=1080:1920:0:502:color=0x0d201e" if active.square(pj) else "scale=1080:1920:flags=lanczos"), "-q:v", "3", os.path.join(out, f"{p['no']}.jpg")], check=True)
print(f"抽了 {len(plan)} 帧 → {out}")
