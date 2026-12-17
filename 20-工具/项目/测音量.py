#!/usr/bin/env python3
"""测原片响度，算出到 -16 LUFS 的音量增益（放大时峰值不超过 -1 dBTP）（写成 CapCut 主轨音量参数，不重编码视频）。
用法：python3 测音量.py <项目目录>   结果写进 项目.json 的 预处理.音量增益 / 调整前LUFS
"""
import json, os, re, subprocess, sys
proj = sys.argv[1]; pj = json.load(open(os.path.join(proj, "项目.json"))); src = pj["原素材"][0]["路径"]
err = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", src, "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(err[err.rindex("{"):err.rindex("}") + 1]); I = float(j["input_i"]); tp = float(j["input_tp"])
gain = 10 ** ((-16 - I) / 20)
cap = 10 ** ((-1.0 - tp) / 20)          # 放大后真峰值不超过 -1 dBTP，免得削波（CapCut 主轨音量没有限幅器）
gain = round(min(gain, cap), 2) if gain > 1 else round(gain, 2)
gain = max(gain, 1.0) if I < -16 else gain
pj.setdefault("预处理", {}).update({"调整前LUFS": I, "真峰值dBTP": tp, "音量增益": gain, "峰值上限dBTP": -1.0, "做法": "CapCut 主轨音量参数（不重编码）"})
open(os.path.join(proj, "项目.json"), "w").write(json.dumps(pj, ensure_ascii=False, indent=2))
print(f"响度 {I} LUFS，峰值 {tp} dBTP，增益 {gain} 倍")
