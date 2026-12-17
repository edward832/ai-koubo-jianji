#!/usr/bin/env python3
"""出片时一起出封面候选，使用者在审片台里选。
整条原素材每秒取一帧 → 本机打分（清楚、睁眼）→ 分散取 16 张拼「候选照片.jpg」→ 前 4 名直接套默认模板出封面。
用法：20-工具/py 20-工具/封面/挑封面.py <项目目录或编号>            出候选（写 07-封面/候选/）
      20-工具/py 20-工具/封面/挑封面.py <项目> --加 7                  把候选照片里的第 7 张也出成封面
      20-工具/py 20-工具/封面/挑封面.py <项目> --定 3 --原话 "就这个"   使用者选定第 3 张：出定稿、登记 项目.json「封面」
"""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile, time
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "../项目")]; import 步骤; import 做三平台封面 as T
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--加", type=int); ap.add_argument("--定", type=int); ap.add_argument("--原话", default=""); a = ap.parse_args()
proj = 步骤.find(a.proj); pf = proj + "/项目.json"; pj = json.load(open(pf)); C = proj + "/07-封面/"; K = C + "候选/"; src = pj["原素材"][0]
score = lambda fs: [json.loads(l) for l in subprocess.run(["swift", H + "/人脸打分.swift", *fs], capture_output=True, text=True).stdout.splitlines() if l.startswith("{")]

def cover(i):
    """第 i 张候选照片 → 全尺寸原帧 → 抠像 → 套模板"""
    sec = json.load(open(K + "候选.json"))[i - 1]["秒"]; no = f"候选{i:02d}"; jpg = f"{C}原帧/{no}.jpg"
    for d in ("原帧", "人像"): os.makedirs(C + d, exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(sec), "-i", src["路径"], "-frames:v", "1", "-q:v", "2", jpg], check=True)
    subprocess.run(["swift", H + "/抠人像.swift", jpg, f"{C}人像/{no}.png"], check=True, capture_output=True)
    box = C + "原帧/脸框.jsonl"; old = [l for l in open(box) if f"/{no}.jpg" not in l] if os.path.exists(box) else []
    open(box, "w").write("".join(old) + json.dumps(score([jpg])[0], ensure_ascii=False) + "\n"); T.main(proj, no, no); return no

if a.定:
    no = cover(a.定); ver = f"定稿{time.strftime('%m%d%H%M')}"; T.main(proj, no, ver); b = f"07-封面/三平台/口播剪辑_{pj['编号']}_{pj['短名']}_封面_{ver}"
    pj["封面"] = {"定稿": b + "_母版9比16.jpg", "3比4": b + "_3比4.jpg", "模板": "三平台通用", "人像": no, "谁定": f"使用者 {time.strftime('%Y-%m-%d')}：「{a.原话}」" if a.原话 else sys.exit("要写上使用者的原话：--原话")}
    open(pf, "w").write(json.dumps(pj, ensure_ascii=False, indent=2)); print("封面定稿：", b)
elif a.加: cover(a.加)
else:
    if not pj.get("标题", {}).get("一级"): sys.exit("项目.json 还没有标题，先定标题")
    with tempfile.TemporaryDirectory() as t:
        cut = (["-ss", str(src["起"])] if src.get("起") else []) + (["-to", str(src["止"])] if src.get("止") else []); off = src.get("起") or 0
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-hwaccel", "videotoolbox", *cut, "-i", src["路径"], "-an", "-vf", "fps=1,scale=864:-2", "-q:v", "3", t + "/%05d.jpg"], check=True)
        fs = sorted(glob.glob(t + "/*.jpg")); r = [x for x in score(fs) if x.get("脸") and x.get("睁眼", 0) > 0.25]
        if not r: sys.exit("没有挑到睁着眼的正脸，手工挑")
        r.sort(key=lambda x: -(x["分"] + min(x["睁眼"], 0.4))); gap = max(3, len(fs) / 45); pick = []
        for x in r:
            s = int(os.path.basename(x["图"])[:5]) - 0.5 + off   # fps=1 的第 n 张取自第 n-0.5 秒附近
            if all(abs(s - p["秒"]) >= gap for p in pick): pick.append({"秒": s, "分": round(x["分"], 3), "睁眼": round(x["睁眼"], 3), "图": x["图"]})
            if len(pick) == 16: break
        if os.path.isdir(K): shutil.move(K, C + "候选_旧_" + time.strftime("%m%d%H%M%S"))
        os.makedirs(K); f = ImageFont.truetype(T.SONG, 40); sh = Image.new("RGB", (8 * 220, 2 * 391), (20, 24, 32))
        for i, p in enumerate(pick):
            im = Image.open(p.pop("图")).convert("RGB"); w = min(im.width, im.height * 9 // 16); im = im.crop(((im.width - w) // 2, 0, (im.width + w) // 2, im.height)).resize((216, 384)); x, y = i % 8 * 220 + 2, i // 8 * 391 + 2
            sh.paste(im, (x, y)); d = ImageDraw.Draw(sh); d.rectangle((x, y, x + 62, y + 52), fill=(0, 0, 0)); d.text((x + 8, y - 4), str(i + 1), font=f, fill=(255, 208, 96))
        sh.save(K + "候选照片.jpg", quality=90)
        json.dump(pick, open(K + "候选.json", "w"), ensure_ascii=False, indent=1)
    for i in range(1, min(4, len(pick)) + 1): cover(i)
    print("候选照片：", K + "候选照片.jpg")
