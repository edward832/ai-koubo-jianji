#!/usr/bin/env python3
"""新建一个 口播剪辑 项目：从 02-项目/_模板 复制文件夹，写 项目.json（按 _模板/项目.json 的结构）。
用法：python3 新建项目.py <短名> <拍摄日期YYYY-MM-DD> <切法> <原素材路径> [更多原素材...]
编号自动取下一个 P00x。不移动、不复制原素材，只记路径。
"""
import json, os, re, shutil, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
B = os.path.join(ROOT, "02-项目"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import 步骤
short, date, cut, *srcs = sys.argv[1:]
names = [os.path.basename(p) for p in 步骤.all_projects()]
nums = [int(m.group(1)) for d in names if (m := re.match(r"P(\d{3})[A-Z]?_", d))]
no = f"P{(max(nums) + 1) if nums else 1:03d}"
dst = os.path.join(B, 步骤.STATES[0], f"{no}_{date.replace('-', '')}_{short}")
shutil.copytree(os.path.join(B, "_模板"), dst)
pj = json.load(open(os.path.join(dst, "项目.json")))
pj.update({"编号": no, "短名": short, "拍摄日期": date, "切法": cut, "原素材": [{"路径": s, "起": None, "止": None} for s in srcs],
           "成片单名": f"口播剪辑_{no}_{short}", "建立时间": time.strftime("%Y-%m-%d"), "当前步骤": "看总进度页：20-工具/出片/进度.py"})
open(os.path.join(dst, "项目.json"), "w").write(json.dumps(pj, ensure_ascii=False, indent=2))
print(dst)
subprocess.run([sys.executable, os.path.join(ROOT, "20-工具/出片/进度.py"), dst, "建项目", "--打开"])   # 开工第一分钟就把总进度页打开
