#!/usr/bin/env python3
"""批量出成片：按每个项目的成片单，用 预览合成.py 合成，
基础降噪（afftdn）后响度调到 -16 LUFS、moov 前置（网页里进度条好拖），存 06-成片/<草稿名>_预览.mp4；同一项目旧的 *_预览.mp4 挪进 06-成片/作废/。
已有同名预览、且成片单没再改过就跳过；--重做 强制重出。默认两条并行（1728×3072 HEVC 解码重，再多反而慢）。
用法：<venv python> 批量预览.py <项目目录>... [--并行 2] [--重做]
"""
import argparse, glob, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument("projs", nargs="+"); ap.add_argument("--并行", type=int, default=2); ap.add_argument("--重做", action="store_true"); a = ap.parse_args()
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
sys.path.insert(0, os.path.join(R, "20-工具/项目")); import 步骤
a.projs = [步骤.find(p) for p in a.projs]
for p in a.projs: 步骤.gate(p, 9)   # 前 8 步没做完不出片
def one(proj):
    proj = os.path.abspath(proj); pj = json.load(open(os.path.join(proj, "项目.json"))); n = pj["成片单名"]; o = os.path.join(proj, "06-成片")
    src = os.path.join(proj, "04-成片单", n)   # v3.1 默认直出：读项目里的成片单；没有就读 CapCut 草稿（老项目）
    out = os.path.join(o, f"{n}_预览.mp4")
    dj = os.path.join(src, "draft_info.json")
    if os.path.exists(out) and not a.重做 and not (os.path.exists(dj) and os.path.getmtime(dj) > os.path.getmtime(out)): return f"跳过（已有）{os.path.basename(out)}"
    for f in glob.glob(os.path.join(o, "*_预览.mp4")):
        if f != out: os.makedirs(os.path.join(o, "作废"), exist_ok=True); shutil.move(f, os.path.join(o, "作废", os.path.basename(f)))
    raw = out.replace("_预览.mp4", "_预览_raw.mp4")
    r = subprocess.run([sys.executable, os.path.join(R, "20-工具/出片/预览合成.py"), src, raw, "--淡入淡出", "0.03", "--进度项目", proj], capture_output=True, text=True)
    if r.returncode: return f"失败 {n}：{r.stderr[-400:]}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af", "afftdn=nf=-25,highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    os.remove(raw); subprocess.run([sys.executable, os.path.join(R, "20-工具/出片/进度.py"), proj, "出片", "--完成"], capture_output=True); return f"完成 {os.path.basename(out)}"
with ThreadPoolExecutor(a.并行) as ex:
    for m in ex.map(one, a.projs): print(m, flush=True)
