#!/usr/bin/env python3
"""总进度页：一条片子 10 步，现在第几步，下一个要使用者做什么（步骤定义在 20-工具/项目/步骤.py）。
完成与否照成果文件自动核对；漏了的步标红；正在跑的步显示用时，渲染显示百分比。每 3 秒自动刷新。
用法：python3 进度.py <项目目录或编号> <在做什么> [--百分比 0-100] [--说明 文字] [--完成] [--打开]
      在做什么：建项目 / 转写 / 粗剪 / 成片单 / 口播定稿 / B-roll 分镜 / 关键帧 / B-roll 制作 / 出片 / 复听 / 审片台 / 封面
      python3 进度.py <项目> --打开     只重出并打开网页
import：from 进度 import update; update(项目目录, "出片", pct=42.0)
写 <项目>/06-成片/进度.json 和 口播剪辑_进度.html；计时给自己复盘用。
"""
import argparse, html, json, os, subprocess, sys, time, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目")); import 步骤
WORK = {"建项目": 1, "转写": 2, "粗剪": 3, "成片单": 4, "口播定稿": 5, "B-roll 分镜": 6, "关键帧": 7, "B-roll 制作": 8, "出片": 9, "复听": 9, "审片台": 9, "封面": 10}

def load(proj):
    try: return json.load(open(os.path.join(proj, "06-成片/进度.json")))
    except Exception: return {"步骤": {}}

def put(f, t): open(f + ".tmp", "w").write(t); os.replace(f + ".tmp", f)

def update(proj, work, pct=None, note=None, done=False):
    if work not in WORK: raise SystemExit("在做什么只能写：" + " / ".join(WORK))
    os.makedirs(os.path.join(proj, "06-成片"), exist_ok=True); now = time.time(); d = load(proj); s = d["步骤"].get(work)
    if s is None or ("完成" in s and not done): s = d["步骤"][work] = {"开始": now, "之前用时": (s or {}).get("之前用时", 0) + (s["完成"] - s["开始"] if s else 0)}   # 返工重做：重新计时，旧用时留给复盘
    if pct is not None: s["百分比"] = round(min(100, max(0, pct)), 1)
    if note is not None: s["说明"] = note
    if done: s["完成"] = now; s["百分比"] = 100
    else: d["当前"] = work
    d["更新"] = now; put(os.path.join(proj, "06-成片/进度.json"), json.dumps(d, ensure_ascii=False, indent=1)); return render(proj, d)

def dur(x): x = int(x); return f"{x // 3600} 小时 {x % 3600 // 60} 分" if x >= 3600 else f"{x // 60} 分 {x % 60:02d} 秒" if x >= 60 else f"{x} 秒"

def render(proj, d=None):
    proj = os.path.abspath(proj); d = d or load(proj); now = time.time(); E = html.escape; pj = json.load(open(os.path.join(proj, "项目.json")))
    st = 步骤.summary(步骤.check(proj)); run = {}
    for w, s in d["步骤"].items():
        if w in WORK and "完成" not in s and w == d.get("当前") and not (w == "审片台" and st[9][0] == "做了"): run[WORK[w]] = (w, s)
    cur = max(run) if run else 步骤.current(st); reach = max([n for n in st if st[n][0] == "做了"] + [cur]); finished = not any(v[0] == "没做" for v in st.values()); rows = []
    for n, nm, tip, you in 步骤.STEPS:
        s, why = st[n]; x = "；".join(why); bar = ""
        if n in run:
            w, r = run[n]; el = now - r["开始"]; p = r.get("百分比"); wait = w == "审片台"; cls = "run"; s = "等你看片" if wait else "正在做：" + w; x = r.get("说明", "")
            if not wait: x = "已用 " + dur(el) + (f"，大约还要 {dur(el * (100 - p) / p)}" if p and p > 3 else "") + ("　" + x if x else "")
            bar = f'<div class="bar"><i style="width:{p}%"></i></div>' if p is not None else ""
        elif s == "没做": cls = "todo" if n >= cur else "miss"; s = "漏了" if n < cur else ("下一步" if n == cur else "还没到"); x = x if cls == "miss" else ""
        else:
            cls = {"做了": "done", "跳过": "skip", "提醒": "skip", "不适用": "na"}[s]; t = sum(v.get("之前用时", 0) + v["完成"] - v["开始"] for w, v in d["步骤"].items() if WORK.get(w) == n and "完成" in v and not d.get("用时不准"))
            s = {"做了": "做完了", "提醒": "做完了，有提醒", "不适用": "这条不用做"}.get(s, s); x = x or ("用时 " + dur(t) if t >= 1 else "")
        rows.append(f'<li class="{cls}{" now" if n == cur else ""}"><b class="n">{n}</b><div class="m"><div class="t">{E(nm)}<small>{E(tip)}</small></div>{bar}<div class="x">{E(s)}{"　" + E(x) if x else ""}</div></div>{f"<em>{E(you)}</em>" if you else ""}</li>')
    miss = [步骤.NAMES[n] for n in st if st[n][0] == "没做" and n < cur]; you = next((y for n, _, _, y in 步骤.STEPS if n >= cur and y and st[n][0] == "没做"), "")
    title = f"{步骤.LAST} 步全部做完" if finished else f"第 {cur} 步，共 {步骤.LAST} 步：{步骤.NAMES[cur]}"; place = os.path.basename(os.path.dirname(proj)).split("-")[-1]
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">{'' if finished else '<meta http-equiv="refresh" content="3">'}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>口播剪辑 进度 · {E(pj.get('编号', ''))} {E(pj.get('短名', ''))}</title><style>
body{{font:16px/1.55 -apple-system,"PingFang SC",sans-serif;background:#f4f5f7;color:#1b2433;margin:0;padding:30px 20px}}.w{{max-width:760px;margin:auto}}h1{{font-size:28px;margin:0 0 4px}}.sub{{color:#5c6675;margin:0 0 14px;font-size:15px}}
.seg{{display:flex;gap:4px;margin:0 0 14px}}.seg i{{flex:1;height:8px;border-radius:2px;background:#d3d7de}}.seg i.ok{{background:#26704a}}.seg i.now{{background:#c77700}}.seg i.miss{{background:#b3312c}}
.you{{background:#17437f;color:#fff;border-radius:6px;padding:12px 16px;margin-bottom:14px}}.bad{{background:#b3312c;color:#fff;border-radius:6px;padding:12px 16px;margin-bottom:14px}}
ul{{list-style:none;padding:0;margin:0;background:#fff;border:1px solid #dcdfe5;border-radius:6px}}li{{display:flex;gap:14px;padding:11px 16px;border-bottom:1px solid #e8eaee;align-items:flex-start}}li:last-child{{border:0}}
.n{{width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font-size:14px;background:#e4e7ec;color:#5c6675;flex:none}}.done .n{{background:#26704a;color:#fff}}.run .n,.now .n{{background:#c77700;color:#fff}}.miss .n{{background:#b3312c;color:#fff}}.skip .n{{background:#e8c98a;color:#5b3d00}}.now{{background:#fff8ec}}
.m{{flex:1;min-width:0}}.t{{font-weight:600}}.t small{{font-weight:400;color:#6a7381;margin-left:10px;font-size:14px}}.x{{color:#5c6675;font-size:14px;overflow-wrap:anywhere}}.miss .x{{color:#b3312c}}em{{font-style:normal;font-size:14px;color:#17437f;flex:none;max-width:130px;text-align:right}}
.bar{{height:8px;background:#e8eaee;border-radius:3px;overflow:hidden;margin:6px 0}}.bar i{{display:block;height:100%;background:#c77700}}@media(max-width:520px){{.t small{{display:block;margin:0}}}}</style></head><body><div class="w">
<h1>{E(title)}</h1><p class="sub">{E(pj.get('编号', ''))} {E(pj.get('短名', ''))} · 在「{E(place)}」文件夹 · 更新于 {time.strftime('%m-%d %H:%M:%S')}</p>
<div class="seg">{''.join(f'<i class="{"now" if n == cur and not finished else "miss" if st[n][0] == "没做" and n < cur else "ok" if st[n][0] != "没做" else ""}"></i>' for n in st)}</div>
{f'<div class="bad">漏了：{E("、".join(miss))}。补上之前，后面的步骤开始不了。</div>' if miss else ''}{f'<div class="you">下一个要你做的：{E(you)}</div>' if you and not finished else ''}
<ul>{''.join(rows)}</ul></div></body></html>"""
    hp = os.path.join(proj, "06-成片/口播剪辑_进度.html"); put(hp, page); return hp

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("step", nargs="?"); ap.add_argument("--百分比", type=float); ap.add_argument("--说明"); ap.add_argument("--完成", action="store_true"); ap.add_argument("--打开", action="store_true")
    a = ap.parse_args(); proj = 步骤.find(a.proj); hp = update(proj, a.step, a.百分比, a.说明, a.完成) if a.step else render(proj)
    s = 步骤.summary(步骤.check(proj)); n = WORK[a.step] if a.step and not a.完成 else 步骤.current(s); print(f"第 {n} 步，共 {步骤.LAST} 步：{步骤.NAMES[n]}\n{hp}")
    if a.打开:
        if subprocess.run("lsof -iTCP:8730 -sTCP:LISTEN", shell=True, capture_output=True).returncode: subprocess.Popen([sys.executable, os.path.join(步骤.ROOT, "20-工具/检查/批注服务.py"), "8730"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); time.sleep(1)
        url = "http://localhost:8730/" + urllib.parse.quote(os.path.relpath(hp, 步骤.B)); subprocess.run(["open", url])
