#!/usr/bin/env python3
"""从 A roll 剪辑单直接生成 CapCut 草稿（不依赖 capcut-cli），照 10-地基/成片单模板/样板.json 的结构和样式。
用法：python3 建草稿.py <项目目录> [--标题一 文字] [--标题二 文字] [--倍速 1.1] [--增益 1.26]
做的事：
- 主轨：按 02-A_roll/A_roll方案.json 的片段引用原片（不复制），统一倍速（默认用方案的「建议倍速」），音量增益，每段开音频降噪
- 字幕：用我们自己的字级转写生成（不用 CapCut 识别）：停顿 ≥0.35 秒且在词边界上才断句，超过 11 字在词边界切开（jieba + 词典专有名词，优先语气词后），按 10-地基/专有名词词典.md 纠错，去掉单独的语气词，带字级时间；套经纬风样式
- 标题一级/二级：全程常驻，可在 CapCut 里改字
- 压暗：10-地基/包装/压暗.png（让字幕和标题更清楚）
- 词典自检：词典里同一个词互相改（A→B 又 B→A）就停下
- `--只看字幕 out.txt`：只出断句结果，不建草稿（改断句规则后先用它看）
- 成片单名 = 项目.json 的「成片单名」；已存在就停（不覆盖）
"""
import argparse, copy, json, os, re, shutil, subprocess, time, uuid
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--标题一"); ap.add_argument("--标题二"); ap.add_argument("--倍速", type=float); ap.add_argument("--增益", type=float, default=None); ap.add_argument("--只看字幕", help="只把断句结果写到这个文本文件，不建草稿"); ap.add_argument("--断句算法", help="覆盖项目.json「字幕断句算法」：打分 / 均分"); ap.add_argument("--不用改行", action="store_true", help="评估断句算法用：忽略字幕纠错.json 的「改行」")
a = ap.parse_args()
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目")); import 步骤; a.proj = 步骤.find(a.proj); 步骤.gate(a.proj, 4)   # 前 3 步没做完不建成片单
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
TPL = json.load(open(os.path.join(ROOT, "10-地基/成片单模板/样板.json")))
pj = json.load(open(os.path.join(a.proj, "项目.json")))
plan = json.load(open(os.path.join(a.proj, "02-A_roll/A_roll方案.json")))
W = json.load(open(os.path.join(a.proj, "01-预处理/转写/字级.json")))["words"]
name = pj["成片单名"]
# 成片单存在项目 04-成片单/<名>/draft_info.json（格式兼容 CapCut 草稿），由 预览合成.py 直接出片
SHEET = os.path.join(a.proj, "04-成片单", name)
if not a.只看字幕:
    if os.path.exists(SHEET): raise SystemExit(f"成片单已存在：{SHEET}（不覆盖，新版本用新名字）")
import 当前版本 as active
spd = a.倍速 or (1.0 if active.conversation(pj) else plan.get("建议倍速", 1.0)); gain = a.增益 if a.增益 else pj.get("预处理", {}).get("音量增益", 1.0)
t1 = a.标题一 or pj.get("标题", {}).get("一级", ""); t2 = a.标题二 or pj.get("标题", {}).get("二级", "")
US = 1_000_000
nid = lambda: str(uuid.uuid4()).upper()
d = copy.deepcopy(TPL["顶层"]); d["id"] = nid(); d["name"] = name
M = {k: [] for k in TPL["素材表键"]}; d["materials"] = M; d["tracks"] = []
def clone(sample, mat_patch=None):
    seg = copy.deepcopy(sample["segment"]); seg["id"] = nid(); refs = []
    main_kind = None
    for k, objs in sample["materials"].items():
        for o in objs:
            o = copy.deepcopy(o); old = o["id"]; o["id"] = nid()
            if old == sample["segment"]["material_id"]:
                seg["material_id"] = o["id"]; main_kind = k
                if mat_patch: mat_patch(o)
            else:
                refs.append(o["id"])
            M.setdefault(k, []).append(o)
    seg["extra_material_refs"] = refs
    return seg
def track(key, name_):
    t = copy.deepcopy(TPL["轨道"][key]); t["id"] = nid(); t["name"] = name_; t["segments"] = []; d["tracks"].append(t); return t
def probe(p):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", p], capture_output=True, text=True).stdout)
    v = next(s for s in o["streams"] if s["codec_type"] == "video"); return float(o["format"]["duration"]), v["width"], v["height"]
# 主轨
src = plan["片段"][0]["源文件"]; sdur, sw, sh = probe(src)
square = active.square(pj)
if any(q["源文件"] != src for q in plan["片段"]):
    raise SystemExit("多源剪辑须先按选段稿拼好主轨并映射字级时间，不能只取第一机位")
if square:
    if (sw, sh) != (1080, 1080) or len(plan["片段"]) != 1 or spd != 1:
        raise SystemExit("方形 B 版需要单段原速 1080×1080 主轨和对应字级时间，请先完成取景与拼接")
    column = pj.get("标题", {}).get("栏目")
    credit = pj.get("系列署名")
    if not a.只看字幕 and not all((column, credit, t1, t2)):
        raise SystemExit("方形 B 版请填写标题.栏目、一级、二级和项目的系列署名")
def patch_video(path, dur, w, h, kind="video"):
    def f(o):
        o.update({"path": path, "material_name": os.path.basename(path), "width": w, "height": h, "local_material_id": str(uuid.uuid4())})
        if kind == "video": o["duration"] = round(dur * US)
        if "unique_id" in o: o["unique_id"] = uuid.uuid4().hex
    return f
tm = track("主轨", "主轨"); t = 0
for p in plan["片段"]:
    sd = p["e"] - p["s"]; td = sd / spd
    seg = clone(TPL["样例"]["主轨"], patch_video(src, sdur, sw, sh))
    seg["source_timerange"] = {"start": round(p["s"] * US), "duration": round(sd * US)}
    seg["target_timerange"] = {"start": round(t * US), "duration": round(td * US)}
    seg["speed"] = spd; seg["volume"] = gain
    for o in M["speeds"]:
        if o["id"] in seg["extra_material_refs"]: o["speed"] = spd
    if square: seg["clip"]["transform"]["y"] = -.085417
    tm["segments"].append(seg); t += td
total = t; d["duration"] = round(total * US)
# 源时间 → 成片时间
def s2t(x):
    acc = 0
    for p in plan["片段"]:
        if p["s"] <= x <= p["e"]: return acc + (x - p["s"]) / spd
        acc += (p["e"] - p["s"]) / spd
    return None
def s2tw(w, x):   # 字记住自己属于哪个片段（钩子前置时两个片段在原片首尾相接，边界上的时间按 s2t 会归错片段）
    if "pi" not in w: return s2t(x)
    return sum(p["e"] - p["s"] for p in plan["片段"][:w["pi"]]) / spd + (x - plan["片段"][w["pi"]]["s"]) / spd
# 压暗
for key, png, st, du in [("压暗", "压暗.png", 0, total)]:
    path = os.path.join(ROOT, "10-地基/包装", "方形转竖屏_B版.png" if square else png)
    tr = track(key, "B版墨绿渐变" if square else key)
    seg = clone(TPL["样例"][key], patch_video(path, 10800, 1080, 1920, "photo"))
    seg["source_timerange"] = {"start": 0, "duration": round(du * US)}; seg["target_timerange"] = {"start": round(st * US), "duration": round(du * US)}
    if square: seg["render_index"] = 14000
    tr["segments"].append(seg)
# 字幕
FILL = set("嗯呃额啊哦")
def text_seg(key, txt, st, du, words=None):
    def f(o):
        c = json.loads(o["content"]); c["text"] = txt
        for s_ in c.get("styles", []): s_["range"] = [0, len(txt)]
        o["content"] = json.dumps(c, ensure_ascii=False)
        o["words"] = words or {"start_time": [], "end_time": [], "text": []}
        if "recognize_text" in o: o["recognize_text"] = ""
    seg = clone(TPL["样例"][key], f)
    seg["target_timerange"] = {"start": round(st * US), "duration": round(du * US)}
    if seg.get("source_timerange"): seg["source_timerange"] = {"start": 0, "duration": round(du * US)}
    return seg
# 专有名词词典纠错（10-地基/专有名词词典.md：正确写法 | 常见误识别）
DICT = []
for ln_ in open(os.path.join(ROOT, "10-地基/专有名词词典.md"), encoding="utf-8"):
    c_ = [x.strip() for x in ln_.strip().strip("|").split("|")]
    if ln_.startswith("|") and len(c_) >= 2 and c_[0] not in ("正确写法", "") and not set(c_[0]) <= set("-: "):
        DICT += [(w_.strip(), c_[0]) for w_ in re.split(r"[、/,，;；]", c_[1]) if w_.strip() and w_.strip() != c_[0]]
# 项目字幕纠错（02-A_roll/字幕纠错.json：{"纠错":[[错,对],…],"语气词":"哎"}，）：只对这条视频成立的同音错字、数字写法，不进公共词典
_PF = os.path.join(a.proj, "02-A_roll/字幕纠错.json"); PFIX = json.load(open(_PF)) if os.path.exists(_PF) else {}
DICT += [(w_, r_) for w_, r_ in PFIX.get("纠错", []) if w_ and w_ != r_]
# 词典自检：同一个词既是某行的「正确写法」又是另一行的「误识别」，或同一误识别对应两个写法 → 停下（会互相改来改去）
FILL |= set(PFIX.get("语气词", ""))
FILL -= set(PFIX.get("不当语气词", ""))   # 「额外」「金额」的「额」被转写成单独一个词，会被当语气词删掉
_ok = {r_ for _, r_ in DICT}; _map = {}
_bad = [f"{w_}→{r_}（{w_} 又是正确写法）" for w_, r_ in DICT if w_ in _ok]
for w_, r_ in DICT:
    if _map.setdefault(w_, r_) != r_: _bad.append(f"{w_}→{_map[w_]} / {r_}")
if _bad: raise SystemExit("专有名词词典有冲突，先改 10-地基/专有名词词典.md：\n  " + "\n  ".join(sorted(set(_bad))))
DICT.sort(key=lambda x: -len(x[0]))
def fix_text(t_):
    for w_, r_ in DICT: t_ = t_.replace(w_, r_)
    return t_
try:
    import jieba; jieba.setLogLevel(60)
except ImportError:
    jieba = None
if pj.get("字幕断句") == "标点":   # 按字中点归到片段（剪口落在字边界附近时不丢字），时间夹到片段内
    keep = []
    for w in W:
        m_ = (w["s"] + w["e"]) / 2; p_ = next((p for p in plan["片段"] if p["s"] <= m_ <= p["e"]), None)
        if p_: keep.append(dict(w, s=max(w["s"], p_["s"]), e=min(w["e"], p_["e"]), s0=w["s"], pi=plan["片段"].index(p_)))
else:
    keep = [w for w in W if s2t(w["s"]) is not None and s2t(w["e"] - 0.001) is not None]
_hide = {(round(x["s"], 2), x["w"]) for x in plan.get("字幕不显示", [])}   # 粗剪标的单字口误：画面留着，字幕不出
keep = [w for w in keep if (round(w.get("s0", w["s"]), 2), w["w"]) not in _hide]
keep.sort(key=lambda w: s2tw(w, w["s"]) or 0)   # 挑句可把钩子提到前面（片段不按原片顺序），字幕按成片顺序排
# 先按停顿 ≥0.35 秒断句，再把超过 11 字的句子在词边界（jieba 分词）切开
# 停顿不在专有名词中间断（转写偶尔在一个名字中间停 0.35 秒以上，如「安｜迪」）；跨主轨片段的跳接照断
if jieba:
    for w_ in ["招生官", "寄宿家庭", "寄宿学校", "美高", "托福", "访校", "性价比"] + [r_ for _, r_ in DICT if r_]: jieba.add_word(w_)
_all = "".join(w["w"] for w in keep); NOCUT = set()
for w_ in {x for pair in DICT for x in pair if x} | {"招生官", "寄宿家庭", "寄宿学校"}:
    for m_ in re.finditer(re.escape(w_), _all): NOCUT.update(range(m_.start() + 1, m_.end()))
# 断句方式（项目.json「字幕断句」="标点"，）：按转写自带的标点（ct-punc，近似说话人的气口）断，停顿 ≥0.6 秒也断；
# 超过 11 字的句子按字数均分到词边界（不再贪心切到 11 字，避免「扎堆的｜去悼念」这类断法）
PUNCT_MODE = pj.get("字幕断句") == "标点"; PBREAK = set(); PSTRONG = set()
if PUNCT_MODE:
    for sg_ in json.load(open(os.path.join(a.proj, "01-预处理/转写/字级.json"))).get("segments", []):
        t_ = sg_["text"].lower(); ws_ = sg_.get("words", []); cpos = 0
        for i_, x_ in enumerate(ws_):
            f_ = t_.find(x_["word"].lower(), cpos)
            if f_ < 0: continue
            cpos = f_ + len(x_["word"]); nxt = t_[cpos:].lstrip()[:1]
            if nxt and nxt in "，。？！、；：,.?!;:": PBREAK.add(round(x_["start"], 2))
            if nxt and nxt in "。？！.?!": PSTRONG.add(round(x_["start"], 2))
        if ws_: PBREAK.add(round(ws_[-1]["start"], 2)); PSTRONG.add(round(ws_[-1]["start"], 2))
_gpos = {}; _p = 0
for w in keep: _gpos[id(w)] = _p; _p += len(w["w"])
sents, cur, pos_ = [], [], 0
for w in keep:
    jump = cur and abs(s2tw(w, w["s"]) - s2tw(cur[-1], cur[-1]["e"])) > 0.6
    if PUNCT_MODE:
        if cur and (jump or round(cur[-1].get("s0", cur[-1]["s"]), 2) in PBREAK or (w["s"] - cur[-1]["e"] >= 0.6 and pos_ not in NOCUT)):
            sents.append(cur); cur = []
        cur.append(w); pos_ += len(w["w"]); continue
    if cur and (jump or (w["s"] - cur[-1]["e"] >= 0.35 and pos_ not in NOCUT)):
        sents.append(cur); cur = []
    cur.append(w); pos_ += len(w["w"])
if cur: sents.append(cur)

# v3.1 打分断句（项目.json「字幕断句算法」默认「打分」，写「均分」回到旧法）：
# 弱标点（逗号）拆开的短句先并成一组，组内用动态规划挑切点：每行 ≤11 字，行数少、不留 1–2 字短行；
# 切点按中文习惯打分（由 160 多处人工改行总结）：不让「的了着们」等开头，不切开「按|小时」「三十块|钱」「留学|顾问」，
# 副词、连词、代词、「是」留在下一行开头（「他|拿到」「也|可以」「因为|…」），有停顿、逗号的地方优先切。
ALGO = a.断句算法 or pj.get("字幕断句算法", "打分")
PART = set("的了着过们地得吗呢吧啊嘛呀哈")
def _score_cut(prev, nxt, gap, comma, pp="x"):
    pw, pf = prev; nw, nf = nxt; c = 0.0
    if comma: c -= 12
    if gap >= 0.3: c -= 8
    elif gap >= 0.15: c -= 3
    if nw[0] in PART: c += 40
    if pw == "的" or pw.endswith("的") and pf == "uj":
        c += 14 if nf[:1] in ("n", "v", "a") and nf != "v" else 0
    if nf[:1] == "r": c -= 6
    if nf[:1] == "c": c -= 8
    if nf[:1] == "d": c -= 5
    if nf[:1] == "p": c -= 4
    if nw in ("是", "就是", "还是", "也是"): c -= 5
    if pf[:1] == "r": c += 13   # 代词别落在行尾：「告诉你我|是」「发现他|这个」
    if pf[:1] == "d": c += 9
    if pf[:1] == "c": c += 9
    if pf[:1] == "p": c += 12
    if pw in ("是",): c += 6
    if pf[:1] in ("m", "q") and nf[:1] in ("n", "q", "m"): c += 14
    if pf[:1] in ("n", "vn", "j") and nf[:1] in ("n", "vn"): c += 7
    if pf[:1] == "v" and nf[:1] in ("n", "r", "m"): c += 7   # 动词和宾语别拆
    if pf[:1] == "v" and nf[:1] == "v": c += 5
    if pf[:1] == "d" and nf[:1] == "d": c += 6
    if pf[:1] in ("n", "r", "m", "q") and nf[:1] == "f": c += 10   # 「学生|身上」
    if pf[:1] in ("n", "f", "s") and nf[:1] == "v": c -= 3   # 主语、地点后接动作：「在评论区|留言」
    if pf[:1] == "t": c += 6
    if nf[:1] == "t": c -= 3
    if pf[:1] == "a" and nf[:1] == "n": c += 6
    return c
def _dp_lines(ws, comma_after):
    """ws：一组转写词；comma_after：在哪些词后面有逗号。返回切成的行（词列表的列表）。"""
    txt = "".join(w["w"] for w in ws); L = len(txt)
    if L <= 11 and not comma_after: return [ws]
    toks = [(t.word, t.flag) for t in pseg.cut(txt)] if pseg else [(ch, "x") for ch in txt]
    wb = {}; p = 0
    for i, w in enumerate(ws): p += len(w["w"]); wb[p] = i
    tb = {}; p = 0
    for k, (t, f) in enumerate(toks): p += len(t); tb[p] = k
    base = _gpos.get(id(ws[0]), 0)
    cand = [b for b in sorted(wb) if 0 < b < L and b in tb and base + b not in NOCUT]
    cost = {}
    for b in cand:
        i = wb[b]; k = tb[b]
        cost[b] = _score_cut(toks[k], toks[k + 1], ws[i + 1]["s"] - ws[i]["e"], i in comma_after, toks[k - 1][1] if k else "x")
    pts = [0] + cand + [L]; best = {0: (0.0, None)}
    def lc(n): return 7 + (30 if n <= 2 else 8 if n == 3 else 0) + (1.5 * (n - 9) ** 2 if n > 9 else 0) + (200 * (n - 11) if n > 11 else 0)
    for j in pts[1:]:
        opts = [(best[i][0] + lc(j - i) + (cost.get(j, 0) if j < L else 0), i) for i in pts if i < j and i in best and (j - i <= 11 or i == max(x for x in pts if x < j))]
        best[j] = min(opts)
    cuts = []; j = L
    while j: cuts.append(j); j = best[j][1]
    cuts = sorted(cuts); out = []; part = []; p = 0; ci = 0
    for w in ws:
        part.append(w); p += len(w["w"])
        if p == cuts[ci]: out.append(part); part = []; ci += 1
    if part: out.append(part)
    return out
try:
    import jieba.posseg as pseg
except Exception:
    pseg = None
# 超过 11 字的句子在词边界切开（jieba + 词典专有名词；优先切在语气词「呢啊吧了的吗嘛」后），英文单词不拆
TAIL = set("呢啊吧了的吗嘛呀哈")
lines = []
if PUNCT_MODE and ALGO == "打分":   # 弱标点拆开、且没有跳接/长停顿/句末标点的相邻短句并成一组再切
    grp, ca = [], set()
    def _flush():
        global grp, ca
        if grp: lines.extend(_dp_lines(grp, ca))
        grp, ca = [], set()
    for sn in sents:
        if grp:
            a_, b_ = grp[-1], sn[0]
            strong = round(a_.get("s0", a_["s"]), 2) in PSTRONG or abs(s2tw(b_, b_["s"]) - s2tw(a_, a_["e"])) > 0.6 or b_["s"] - a_["e"] >= 0.6
            if strong: _flush()
            else: ca.add(len(grp) - 1)
        grp += sn
    _flush(); sents = []
for sn in sents:
    txt_ = "".join(w["w"] for w in sn)
    if len(txt_) <= 11: lines.append(sn); continue
    bounds = set(); pos = 0
    for tok in (jieba.cut(txt_) if jieba else list(txt_)):
        pos += len(tok); bounds.add(pos)
    wb = set(); pos = 0
    for w in sn: pos += len(w["w"]); wb.add(pos)          # 转写词边界（英文单词是一个词）
    bounds &= wb
    tails = {i + 1 for i, ch in enumerate(txt_) if ch in TAIL} & bounds
    if PUNCT_MODE:   # 均分：切成 ceil(L/11) 段，每个切点取离等分点最近的词边界（不切专有名词）
        import math
        Lx = len(txt_); n_ = math.ceil(Lx / 11); ok_ = sorted(b for b in bounds if 0 < b < Lx and _gpos.get(id(sn[0]), 0) + b not in NOCUT)
        cuts_ = []; prev = 0
        for k in range(1, n_):
            tgt = Lx * k / n_; c_ = [b for b in ok_ if b > prev + 2 and Lx - b >= 2 and b - prev <= 11]
            if not c_: break
            b = min(c_, key=lambda b: abs(b - tgt) - (0.6 if b in tails else 0)); cuts_.append(b); prev = b
        if cuts_ and Lx - cuts_[-1] <= 11:
            pos = 0; part = []; ci = 0
            for w in sn:
                part.append(w); pos += len(w["w"])
                if ci < len(cuts_) and pos == cuts_[ci]: lines.append(part); part = []; ci += 1
            if part: lines.append(part)
            continue
    chunk_start, pos, cur = 0, 0, []
    for w in sn:
        if cur and pos + len(w["w"]) - chunk_start > 11:
            pref = [b for b in tails if chunk_start + 5 <= b <= pos]
            cands = pref or [b for b in bounds if chunk_start + 4 <= b <= pos]
            cut_at = max(cands) if cands else pos
            left = []; acc = chunk_start
            while cur and acc + len(cur[0]["w"]) <= cut_at:
                acc += len(cur[0]["w"]); left.append(cur.pop(0))
            if not left: left, cur, acc = cur, [], pos
            lines.append(left); chunk_start = acc
        cur.append(w); pos += len(w["w"])
    if cur: lines.append(cur)
# 项目字幕改行（字幕纠错.json「改行」：[[原连续几行用|连, 新断法用|连], …]，按纠错前的文字匹配，只改断句不改字，）
lines = [[w for w in ln if not (w["w"] in FILL and len(ln) > 1)] or ln for ln in lines]
for old_, new_ in ([] if a.不用改行 else PFIX.get("改行", [])):
    ol = old_.split("|"); nl = new_.split("|"); hit_ = False
    if "".join(ol) != "".join(nl): raise SystemExit(f"改行前后文字不一致：{old_} → {new_}")
    for i_ in range(len(lines) - len(ol) + 1):
        if ["".join(w["w"] for w in lines[i_ + k]) for k in range(len(ol))] == ol:
            ws_ = [w for k in range(len(ol)) for w in lines[i_ + k]]; out2 = []; j_ = 0
            for part in nl:
                acc = []; 
                while j_ < len(ws_) and len("".join(w["w"] for w in acc)) < len(part): acc.append(ws_[j_]); j_ += 1
                if "".join(w["w"] for w in acc) != part: raise SystemExit(f"改行切在词中间：{part}")
                out2.append(acc)
            lines[i_:i_ + len(ol)] = out2; hit_ = True; break
    if not hit_: print(f"改行没找到：{old_}")
if a.只看字幕:
    out_ = []
    for ln in lines:
        ln = [w for w in ln if not (w["w"] in FILL and len(ln) > 1)] or ln
        t_ = fix_text("".join(w["w"] for w in ln))
        if not all(ch in FILL for ch in t_): out_.append(t_)
    open(re.sub(r"\.txt$", "", a.只看字幕) + "_纠错前.txt", "w").write("\n".join("".join(w["w"] for w in ln) for ln in lines))
    open(a.只看字幕, "w").write("\n".join(out_)); print(f"字幕 {len(out_)} 句 → {a.只看字幕}"); raise SystemExit(0)
ts = track("字幕", "字幕_我们的转写")
for ln in lines:
    ln = [w for w in ln if not (w["w"] in FILL and len(ln) > 1)] or ln
    raw = "".join(w["w"] for w in ln); txt = fix_text(raw)
    if all(ch in FILL for ch in txt): continue
    st = s2tw(ln[0], ln[0]["s"]); en = s2tw(ln[-1], ln[-1]["e"])
    if txt == raw:
        words = {"start_time": [round((s2tw(w, w["s"]) - st) * 1000) for w in ln], "end_time": [round((s2tw(w, w["e"]) - st) * 1000) for w in ln], "text": [w["w"] for w in ln]}
    else:   # 纠过错：字级时间按整句均分（卡点误差在 0.1 秒级）
        L_ = len(txt); span = (en - st) * 1000
        words = {"start_time": [round(span * i / L_) for i in range(L_)], "end_time": [round(span * (i + 1) / L_) for i in range(L_)], "text": list(txt)}
    ts["segments"].append(text_seg("字幕", txt, st, max(0.3, en - st), words))
# 字幕不重叠：每句最晚在下一句开始时结束（最短 0.3 秒的规矩在后面有空间时才生效）
_ss = sorted(ts["segments"], key=lambda x: x["target_timerange"]["start"])
for x, y in zip(_ss, _ss[1:]):
    room = y["target_timerange"]["start"] - x["target_timerange"]["start"]
    if x["target_timerange"]["duration"] > room: x["target_timerange"]["duration"] = max(1, room)
if square: t1, t2, subject = column, t1, t2
for key, txt in [("标题_一级", t1), ("标题_二级", t2)]:
    tr = track(key, key); tr["segments"].append(text_seg(key, txt, 0, total))
t3 = subject if square else pj.get("标题", {}).get("三级", "")   # 标题可有第三行，样式同二级，往下错一行（行距 = 一级到二级的距离）
if t3:
    tr = track("标题_二级", "标题_三级"); sg3 = text_seg("标题_二级", t3, 0, total)
    y1, y2 = TPL["样例"]["标题_一级"]["segment"]["clip"]["transform"]["y"], TPL["样例"]["标题_二级"]["segment"]["clip"]["transform"]["y"]
    sg3["clip"]["transform"]["y"] = round(y2 - (y1 - y2), 4); sg3["render_index"] = sg3.get("render_index", 0) + 1; tr["segments"].append(sg3)
if square:
    tr = track("字幕", "系列署名")
    tr["segments"].append(text_seg("字幕", credit, 0, total))
    for tr in d["tracks"]:
        z = {"标题_一级":14001, "标题_二级":14002, "标题_三级":14003,
             "系列署名":14572, "字幕_我们的转写":14565}.get(tr["name"])
        if z:
            for segment in tr["segments"]: segment["render_index"] = z
# 主轨在最前，其余按样板的 render_index（片段里自带）
out = json.dumps(d, ensure_ascii=False)
os.makedirs(SHEET); open(os.path.join(SHEET, "draft_info.json"), "w").write(out)
snap = os.path.join(a.proj, "05-草稿记录"); os.makedirs(snap, exist_ok=True)
open(os.path.join(snap, f"v1_建草稿_{time.strftime('%Y%m%d_%H%M%S')}.json"), "w").write(out)
print(f"{name} → {SHEET}：主轨 {len(tm['segments'])} 段，字幕 {len(ts['segments'])} 句，时长 {total:.2f} 秒，倍速 {spd}，增益 {gain}")
