#!/usr/bin/env python3
"""总纲：一条片子的 10 步。
步骤的名字、顺序、算不算完成，只在这里定一次；总进度页、流程核对、各工具的关卡都读这里。
算不算完成只看成果文件和 项目.json 里的记录，不听 AI 自己说。
用法：python3 步骤.py <项目目录或编号>            打印 12 步现状
      python3 步骤.py <项目目录或编号> --关 8     要开始第 8 步：前面有没做的就退出 1
"""
import glob, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")); B = os.path.join(ROOT, "02-项目")
STATES = ["1-剪辑中", "2-待发布", "3-已发布"]   # 项目在哪个文件夹 = 什么状态；原片在 01-素材收件箱
STEPS = [(1, "建项目", "登记原片，不搬不改原片", "选切法"), (2, "转写", "变成带时间的文字", ""), (3, "粗剪", "删说错重来和长停顿", ""),
         (4, "成片单", "字幕、标题、变速、音量", "定片内标题"), (5, "口误复核", "查口误，定下人说话这条线", ""), (6, "B-roll 分镜", "定点位、写画面", ""),
         (7, "关键帧", "每个画面出一张图，逐张复查", "看画面，说「按这个做」"), (8, "B-roll 制作", "渲染动画并插进成片", ""), (9, "出片和审片", "渲染、复听、你批注", "在审片台批注"),
         (10, "封面", "从原片挑照片做封面", "选封面")]
LAST = STEPS[-1][0]
NAMES = {n: s for n, s, *_ in STEPS}

def find(p):
    """给文件夹路径、文件夹名或编号（P001），返回项目文件夹的现在位置。"""
    if os.path.isdir(p) and os.path.abspath(p) != ROOT: return os.path.abspath(p)
    k = os.path.basename(p.rstrip("/"))
    m = [d for d in all_projects() if os.path.basename(d) == k] or [d for d in all_projects() if os.path.basename(d).startswith(k + "_")]
    if len(m) != 1: raise SystemExit(f"找不到项目：{p}" if not m else f"「{p}」对上了多个：{[os.path.basename(x) for x in m]}")
    return m[0]

def all_projects():
    return sorted(d for s in [*STATES, ""] for d in glob.glob(os.path.join(B, s, "P[0-9]*")) if os.path.isdir(d))

def check(proj):
    """返回 [(步号, 项, 状态, 说明)]；状态：做了 / 没做 / 跳过 / 提醒 / 不适用"""
    proj = os.path.abspath(proj); pj = json.load(open(os.path.join(proj, "项目.json"))); J = lambda *a: os.path.join(proj, *a); has = lambda pat: bool(glob.glob(J(pat)))
    skip = pj.get("跳过", {}); name = pj.get("成片单名") or ""; draft = J("04-成片单", name, "draft_info.json")
    rows = []
    def item(n, what, ok, miss, must=True, na=None):
        s = skip.get(what)
        if na: rows.append((n, what, "不适用", na))
        elif ok: rows.append((n, what, "做了", ""))
        elif s and s.get("原话"): rows.append((n, what, "跳过", f"{s.get('理由', '')}（{s.get('时间', '')}：「{s['原话']}」）"))
        else: rows.append((n, what, "没做" if must else "提醒", miss))
    src = pj.get("原素材", []); gate = lambda k: bool(pj.get("关卡", {}).get(k, {}).get("决定"))
    item(1, "原素材在本机", bool(src) and all(s["路径"] and os.path.exists(s["路径"]) for s in src), "项目.json「原素材」里的文件找不到")
    item(2, "转写", has("01-预处理/转写/字级.json"), "没有 01-预处理/转写/字级.json")
    item(3, "粗剪", has("02-A_roll/A_roll方案.json"), "没有 02-A_roll/A_roll方案.json")
    item(4, "成片单", os.path.exists(draft), f"没有 04-成片单/{name}/draft_info.json")
    item(5, "口误复核", has("02-A_roll/口误.json"), "没有 02-A_roll/口误.json")
    item(6, "B-roll 分镜", has("03-B_roll/分镜工程/分镜草案.json") and has("03-B_roll/分镜工程/src/分镜数据.json"), "没有 03-B_roll/分镜工程/分镜草案.json")
    item(7, "B-roll 关键帧", has("03-B_roll/分镜工程/定格/*.jpg") and has("03-B_roll/分镜工程/关键帧复查.md"), "没有定格图或 关键帧复查.md")
    item(7, "关键帧拍板", gate("分镜拍板"), "项目.json 关卡「分镜拍板」是空的：画板给使用者看过、他说了「按这个做」后写上")
    item(8, "B-roll 制作并插入", has("03-B_roll/B-roll成品/点位表.json") and os.path.exists(draft) and "B-roll" in open(draft).read(), "B-roll 没渲染，或没插进现行成片单")
    prev = J("06-成片", f"{name}_预览.mp4"); rep = J("06-成片", "复听报告.md"); mt = os.path.getmtime
    item(9, "出片", os.path.exists(prev) and os.path.exists(draft) and mt(prev) >= mt(draft), f"没有 06-成片/{name}_预览.mp4，或成片比成片单旧（改了没重出）")
    item(9, "复听", os.path.exists(rep) and os.path.exists(prev) and mt(rep) >= mt(prev), "出片后没复听", must=False)
    item(9, "成片放行", gate("成片放行"), "使用者还没说通过")
    cov = pj.get("封面", {}).get("定稿", "")
    item(10, "封面", bool(cov) and os.path.exists(J(cov)), "封面还没定（挑封面.py 出候选，在审片台选）", must=False)
    return rows

def summary(rows):
    """把细项合成 12 步：{步号: (状态, [说明])}"""
    out = {}
    for n, *_ in STEPS:
        r = [x for x in rows if x[0] == n]; st = [x[2] for x in r]
        s = next((k for k in ("没做", "跳过", "提醒") if k in st), "做了" if "做了" in st else "不适用")
        out[n] = (s, [f"{x[1]}：{x[3]}" for x in r if x[2] in ("没做", "跳过", "提醒")])
    return out

def current(s): return next((n for n, *_ in STEPS if s[n][0] == "没做"), LAST)

def gate(proj, n):
    """要开始第 n 步：前面的步必须都有成果。"""
    if not os.path.exists(os.path.join(proj, "项目.json")): return
    bad = [r for r in check(proj) if r[0] < n and r[2] == "没做"]
    if bad:
        print(f"第 {n} 步「{NAMES[n]}」不能开始，前面有漏步：\n" + "\n".join(f"  第 {r[0]} 步 {r[1]}：{r[3]}" for r in bad) + "\n补做；真要跳，先问使用者，把使用者的原话写进 项目.json「跳过」。", file=sys.stderr); sys.exit(1)

if __name__ == "__main__":
    p = find(sys.argv[1])
    if "--关" in sys.argv: gate(p, int(sys.argv[sys.argv.index("--关") + 1])); sys.exit()
    s = summary(check(p)); c = current(s); print(f"{os.path.basename(p)} · 第 {c} 步，共 {LAST} 步：{NAMES[c]}")
    for n, nm, *_ in STEPS: print(f"  {n:>2} {nm}：{s[n][0]}" + ("　" + "；".join(s[n][1]) if s[n][1] else ""))
