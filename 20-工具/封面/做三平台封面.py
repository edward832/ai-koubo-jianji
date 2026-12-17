#!/usr/bin/env python3
"""三平台通用封面。
一张 1080×1920 母版同时给抖音、视频号、小红书用：三个平台的主页和信息流都只露中间 3:4（y 240–1680），
所以字和脸全部放在安全区 y 270–1420、左右各留 70；上下多出来的部分只有背景和衣服。
用法：20-工具/py 20-工具/封面/做三平台封面.py <项目目录> <人像号> [版本号]
输出 <项目>/07-封面/三平台/：母版 9:16、3:4 裁切版、缩小核对图（模拟信息流里的小图，看字还清不清楚）。
"""
import json, os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920
SAFE = (70, 270, 1010, 1420)   # 字和脸不许出这个框
CROP = (0, 240, 1080, 1680)    # 三个平台露出的 3:4
SONG = str(Path(__file__).resolve().parents[1] / "Remotion引擎/public/fonts/SourceHanSansCN-Heavy.otf")   # 开放版用思源黑体 Heavy（开源字体，随包附带）
WHITE, GOLD = (255, 255, 255), (255, 208, 96)


def fit(text, max_w, size):
    while ImageFont.truetype(SONG, size).getlength(text) > max_w: size -= 2
    return ImageFont.truetype(SONG, size)


def draw_text(c, xy, s, font, fill):
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((xy[0] + 3, xy[1] + 5), s, font=font, fill=(0, 0, 0, 200))
    c.paste(sh.filter(ImageFilter.GaussianBlur(8)), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(c).text(xy, s, font=font, fill=fill)
    return ImageDraw.Draw(c).textbbox(xy, s, font=font)


def main(proj, no, ver="v3"):
    pj = json.load(open(proj + "/项目.json")); t1, t2 = pj["标题"]["一级"], pj["标题"]["二级"]
    cov = proj + "/07-封面/"; out = cov + "三平台/"; os.makedirs(out, exist_ok=True)
    face = next(json.loads(l)["脸"] for l in open(cov + "原帧/脸框.jsonl") if l.strip() and Path(json.loads(l)["图"]).stem == no)
    # 背景：深蓝，人身后一团冷光，把人从底色里托出来
    c = Image.new("RGB", (W, H), (12, 18, 32)); g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse((80, 700, 1300, 1900), fill=95)
    c.paste(Image.new("RGB", (W, H), (58, 84, 136)), (0, 0), g.filter(ImageFilter.GaussianBlur(200)))
    # 人像：边缘向里收 2 像素再羽化，去掉抠像的白边和毛刺；轻提亮
    p = Image.open(f"{cov}人像/{no}.png").convert("RGBA"); a = p.split()[3].filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.6))
    rgb = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(p.convert("RGB")).enhance(1.07)).enhance(1.06)).enhance(1.04); p = rgb.convert("RGBA"); p.putalpha(a)
    fw = 400; s = fw / face[2]; p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
    px, py = int(600 - (face[0] + face[2] / 2) * s), int(1090 - (face[1] + face[3] / 2) * s)
    # 头发不许顶到标题：先量好两行标题的底，人像不够低就往下挪（脸仍留在安全区里），还不够就报出来
    mw = SAFE[2] - SAFE[0]; f1 = fit(t1, mw, 150); f2 = fit(t2, mw, 190); md = ImageDraw.Draw(Image.new("RGB", (W, H)))
    tb = md.textbbox((SAFE[0], md.textbbox((SAFE[0], SAFE[1] + 10), t1, font=f1)[3] + 34), t2, font=f2)[3]
    x0 = max(0, 600 - fw // 2 - px); hair = py + p.split()[3].crop((x0, 0, x0 + fw, p.height)).point(lambda v: 255 if v > 128 else 0).getbbox()[1]   # 只看脸正上方这一条，抬起的手不算
    down = max(0, min(tb + 12 - hair, int(SAFE[3] - 1090 - fw / 2))); py += down; hair += down
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow.paste((0, 0, 0, 150), (px + 10, py + 16), p.split()[3]); c.paste(glow.filter(ImageFilter.GaussianBlur(26)), (0, 0), glow.filter(ImageFilter.GaussianBlur(26)))
    c.paste(p, (px, py), p)
    # 底部压暗，平台叠标题时不花
    m = Image.new("L", (1, H))
    for y in range(H): m.putpixel((0, y), int(max(0, (y - 1450) / 470) * 215))
    c.paste(Image.new("RGB", (W, H), (8, 10, 18)), (0, 0), m.resize((W, H)))
    # 两行标题：第一行白，第二行金色、尽量大，都不出安全区
    b1 = draw_text(c, (SAFE[0], SAFE[1] + 10), t1, f1, WHITE); b2 = draw_text(c, (SAFE[0], b1[3] + 34), t2, f2, GOLD)
    face_top = int(1090 + down - fw / 2)
    warn = [w for w, bad in [("标题出安全区", b2[2] > SAFE[2] or b1[1] < SAFE[1]), ("标题压到脸", b2[3] > face_top - 10), ("头发顶到标题", hair < b2[3]), ("脸出安全区", 1090 + down + fw / 2 > SAFE[3])] if bad]
    base = f"{out}口播剪辑_{pj['编号']}_{pj['短名']}_封面_{ver}"
    c.save(base + "_母版9比16.jpg", quality=94); c.crop(CROP).save(base + "_3比4.jpg", quality=94)
    # 核对图：母版画出安全区和 3:4 线；再把三种露出方式缩到信息流里的真实大小
    chk = c.copy(); d = ImageDraw.Draw(chk); d.rectangle(SAFE, outline=(0, 255, 120), width=4); d.rectangle(CROP, outline=(255, 80, 80), width=4)
    sheet = Image.new("RGB", (1500, 760), (30, 32, 38)); sheet.paste(chk.resize((405, 720)), (20, 20))
    sheet.paste(c.resize((270, 480)), (470, 20)); sheet.paste(c.crop(CROP).resize((270, 360)), (780, 20)); sheet.paste(c.crop(CROP).resize((180, 240)), (1090, 20)); sheet.paste(c.crop(CROP).resize((120, 160)), (1310, 20))
    dd = ImageDraw.Draw(sheet); lab = ImageFont.truetype(SONG, 22)
    for x, y, s_ in [(470, 510, "竖屏全图"), (780, 390, "3:4 信息流"), (1090, 270, "主页三列"), (1310, 190, "更小")]: dd.text((x, y), s_, font=lab, fill=(220, 220, 220))
    sheet.save(base + "_核对.jpg", quality=90)
    print(base + "_母版9比16.jpg"); print("自检：", "；".join(warn) if warn else "标题和脸都在安全区内，互不遮挡", f"｜标题字号 {f1.size}/{f2.size}")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *(sys.argv[3:4]))
