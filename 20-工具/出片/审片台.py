#!/usr/bin/env python3
"""审片台：一页看完要审的视频，逐条批注（通过 / 要改 / 不要，按视频时间点写意见），边写边存。
- 切条项目（有 02-A_roll/切条方案.json）：一页列出全部子项目；普通项目：一页一条。
- 批注存 <项目>/06-成片/批注.json；每轮改完，上一轮存 批注_第N轮.json，AI 的改法写 改稿说明.json，页面上显示。
- 保存靠本机批注服务：用 bash 20-工具/出片/开审片台.sh <项目> 打开（会自动开服务、生成本页、用 Chrome 打开）。
用法：python3 审片台.py <项目目录>   输出 <项目>/06-成片/口播剪辑_<编号>_审片台.html（打印路径）
"""
import json, glob, os, html, sys, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目"))
import 当前版本 as active
par = os.path.abspath(sys.argv[1]); R = os.path.dirname(par); pp = json.load(open(par + "/项目.json"))
SP = par + "/02-A_roll/切条方案.json"
CH = par + "/06-成片/改稿说明.json"; chg = json.load(open(CH)) if os.path.exists(CH) else {}
rounds = len(glob.glob(par + "/06-成片/" + ("选题批注" if "--选题" in sys.argv else "批注") + "_第*轮.json")) + 1
def card(d, no, kind, title, gain, hook):
    pj = json.load(open(d + "/项目.json")); vid = [str(active.video(d, pj))]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vid[0]], capture_output=True, text=True).stdout or 0) if vid else 0
    buttons = []
    if not pj.get("跳过", {}).get("B-roll 制作并插入", {}).get("原话"):
        layers, _ = active.check_tracks(active.paths(d, pj), pj)
        for layer in layers:
            start = layer['start']
            label = html.escape(str(layer['视觉类型'] or layer['id']))
            buttons.append(f"""<button type="button" onclick="const v=this.closest('section').querySelector('video');v.currentTime={max(0,start-.6):.3f};v.play()">{int(start//60)}:{start%60:04.1f} {label}</button>""")
    jumps = '<h3>看补画面与文字提示</h3>' + ' '.join(buttons) if buttons else ''
    return {"号": no, "类型": kind, "标题": title, "收获": gain, "钩子": hook, "草稿": pj["成片单名"], "时长": f"{int(dur // 60)}:{dur % 60:04.1f}",
            "视频": os.path.relpath(vid[0], par + "/06-成片") if vid else "", "字幕": active.captions(d, pj), "改": chg.get(no), "附": jumps + extra(d, no)}
def extra(d, no):
    """成片下面的封面候选和三平台标题文案；选择存 批注.json 的 封面 / 文案意见"""
    pj = json.load(open(d + "/项目.json")); rel = lambda f: html.escape(os.path.relpath(f, par + "/06-成片")); done = pj.get("封面", {}).get("3比4"); out = ""
    cs = sorted(glob.glob(d + "/07-封面/三平台/*_封面_候选[0-9][0-9]_3比4.jpg"))
    if done and os.path.exists(d + "/" + done): out += f'<h3>封面（已定）</h3><div class="cov"><figure><img src="{rel(d + "/" + done)}"></figure></div>'
    elif cs:
        out += '<h3>选封面</h3><div class="cov">' + "".join(f'<figure data-c="{os.path.basename(f).split("_候选")[1][:2]}"><img src="{rel(f)}"><figcaption>{int(os.path.basename(f).split("_候选")[1][:2])} 号</figcaption></figure>' for f in cs) + "</div>"
        if os.path.exists(d + "/07-封面/候选/候选照片.jpg"): out += f'<details><summary>都不满意？从这 16 张照片里挑，把号码写在整体意见里</summary><img class="wide" src="{rel(d + "/07-封面/候选/候选照片.jpg")}"></details>'
    f = par + "/06-成片/发布方案.json"
    for c in (json.load(open(f))["条"] if os.path.exists(f) else []):
        if c["号"] == no: out += f'<h3>发布标题和文案</h3><p><b>{html.escape(c["标题"])}</b></p><p>{html.escape(c["文案"])}</p><p class="small">{html.escape(c["话题"])}</p>'
    return out
MODE = "选题" if "--选题" in sys.argv else "成片"
SAVE = "选题批注.json" if MODE == "选题" else "批注.json"
OK = "要这条" if MODE == "选题" else "通过"
items = []
if MODE == "选题":
    CJ = par + "/06-成片/候选.json"
    if not os.path.exists(CJ): raise SystemExit("需先准备含原声试听、标题、文字稿和时间的 06-成片/候选.json")
    for c in json.load(open(CJ))["条"]:
        items.append({"号": c["号"], "类型": c["类型"], "标题": c["标题"], "收获": c["收获"], "钩子": c["钩子"], "草稿": "",
                      "时长": f"原速 {int(c['时长'] // 60)}:{c['时长'] % 60:04.1f}", "视频": c["试听"], "字幕": c["文字稿"], "改": chg.get(c["号"])})
elif os.path.exists(SP):
    for folder, c in active.selected(par):
        d = str(folder)
        items.append(card(d, c["号"], c["类型"], c["标题"], c["收获"], c["钩子"]))
else:
    t = pp.get("标题", {}); items.append(card(par, pp["编号"], "长" , [t.get("一级", pp["短名"]), t.get("二级", ""), *([t["三级"]] if t.get("三级") else [])], t.get("理由", ""), ""))
LEAD = ("先听一遍每条候选（原声原速，还没剪口误、没加字幕），看标题、观众能带走什么、挑的原话；点「要这条 / 要改 / 不要」，要改的写一句怎么改。<b>边写边自动保存</b>，全部看完点右上角「全部批完，交给 AI」，AI 就开剪。"
        if MODE == "选题" else
        "看一条，点「通过 / 要改 / 不要这条」；要改的在视频停住的地方点「＋ 加批注」写一句就行。<b>边写边自动保存</b>，全部看完点右上角「全部批完，交给 AI」，AI 会自动收到。<br>" + pp.get("包装说明", "视频是直出成片（字幕、标题、压暗、基础降噪）。"))
E = html.escape
cards = "".join(f"""<section class="card" id="c{it['号']}"><div class="vid">{('<audio controls preload="metadata" src="' + E(it['视频']) + '"></audio>') if MODE == "选题" else ('<video controls preload="metadata" src="' + E(it['视频']) + '"></video>')}</div>
<div class="info"><div class="tag {'long' if it['类型']=='长' else 'short'}">{it['号']} · {'长条' if it['类型']=='长' else '短条'} · 第 {rounds} 轮 · {it['时长']}</div>
<h2>{E(it['标题'][0])}<span>{E(' / '.join(it['标题'][1:]))}</span></h2>
{('<p><b>' + ('观众带走' if len(items) > 1 or MODE == '选题' else '标题来由') + '：</b>' + E(it['收获']) + '</p>') if it['收获'] else ''}{('<p><b>钩子：</b>' + E(it['钩子']) + '</p>') if it['钩子'] else ''}{('<div class="chg"><b>上一轮你说：</b>'+E(it['改']['使用者意见'])+'<br><b>这次改了：</b>'+E(it['改']['怎么改'])+'</div>') if it.get('改') else ''}{('<p class="small">成片单：' + E(it['草稿']) + '</p>') if it['草稿'] else ''}
{it.get('附', '')}
<details{' open' if MODE == "选题" else ''}><summary>{'挑的原话' if MODE == "选题" else '全文字幕'}（{len(it['字幕'])} 段）</summary><div class="txt">{'<br>'.join(E(t) for t in it['字幕'])}</div></details>
<div class="review"><div class="st">
<button data-s="{OK}">✓ {OK}</button><button data-s="要改">✎ 要改</button><button data-s="不要">✕ 不要这条</button></div>
<textarea class="all" placeholder="整体意见（可不写）：比如「太长了」「钩子换一句」「标题改成…」"></textarea>
<div class="addrow"><button class="add">＋ 在当前播放位置加一条批注</button><span class="hint">先停在要说的地方</span></div>
<ul class="notes"></ul></div></div></section>""" for it in items)
page = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>口播剪辑_{pp['编号']} {E(pp['短名'])} · {'选题台' if MODE == '选题' else '审片台'}</title>
<style>body{{font-family:-apple-system,"PingFang SC",sans-serif;background:#f5f3ef;color:#222;padding:32px;max-width:1200px;margin:auto}}
h1{{font-size:26px;margin:0 0 6px}} .lead{{color:#555;margin:0 0 24px;line-height:1.7}}
#bar{{position:sticky;top:0;z-index:9;background:#222;color:#fff;padding:10px 16px;border-radius:10px;margin-bottom:18px;display:flex;gap:18px;font-size:14px}}
#bar b{{color:#ffd27a}} #saved{{margin-left:auto;color:#9c9}}
.card{{display:flex;gap:24px;background:#fff;border-radius:14px;padding:20px;margin-bottom:20px;box-shadow:0 1px 4px #0001;border-left:6px solid #ddd}}
.card.s通过,.card.s要这条{{border-left-color:#3a8a55}} .vid audio{{width:300px;position:sticky;top:60px}} #done{{margin-left:12px;padding:5px 14px;border-radius:8px;border:none;background:#ffd27a;color:#222;font-weight:600;cursor:pointer}} #done.on{{background:#3a8a55;color:#fff}} #warn{{color:#ffb4a0}} .card.s要改{{border-left-color:#d08a1e}} .card.s不要{{border-left-color:#999;opacity:.6}}
.vid video{{width:270px;height:480px;background:#000;border-radius:10px;position:sticky;top:60px}}
.info{{flex:1;min-width:0}} h2{{margin:8px 0 12px;font-size:22px}} h2 span{{font-weight:400;color:#888;margin-left:10px;font-size:17px}}
.tag{{display:inline-block;font-size:13px;padding:3px 10px;border-radius:20px;color:#fff}} .long{{background:#b5482f}} .short{{background:#4a7a5c}}
p{{line-height:1.7;margin:6px 0}} .small{{color:#888;font-size:13px}} .txt{{color:#444;font-size:14px;line-height:1.8;max-height:260px;overflow:auto;background:#faf8f4;padding:10px;border-radius:8px}}
.chg{{background:#eef5ee;border-radius:8px;padding:8px 12px;margin:8px 0;font-size:14px;line-height:1.7}} .review{{margin-top:14px;border-top:1px dashed #ddd;padding-top:12px}} .st button{{font-size:15px;padding:7px 14px;margin-right:8px;border-radius:8px;border:1px solid #ccc;background:#fff;cursor:pointer}}
.st button.on[data-s=通过],.st button.on[data-s=要这条]{{background:#3a8a55;color:#fff;border-color:#3a8a55}} .st button.on[data-s=要改]{{background:#d08a1e;color:#fff;border-color:#d08a1e}} .st button.on[data-s=不要]{{background:#777;color:#fff;border-color:#777}}
textarea{{width:100%;box-sizing:border-box;margin-top:10px;min-height:54px;font:inherit;font-size:14px;padding:8px;border:1px solid #ddd;border-radius:8px}}
.addrow{{margin-top:8px}} .add{{padding:6px 12px;border-radius:8px;border:1px solid #b5482f;color:#b5482f;background:#fff;cursor:pointer}} .hint{{color:#999;font-size:13px;margin-left:8px}}
.notes{{list-style:none;padding:0;margin:8px 0 0}} .notes li{{display:flex;gap:8px;align-items:flex-start;margin-bottom:6px}}
.notes .t{{flex:none;cursor:pointer;background:#f1e6d8;color:#8a4a1e;border-radius:6px;padding:4px 8px;font-variant-numeric:tabular-nums;font-size:13px;margin-top:4px}}
.notes textarea{{margin:0;min-height:36px}} .notes .x{{flex:none;border:none;background:none;color:#bbb;cursor:pointer;font-size:18px}}
h3{{margin:18px 0 8px;font-size:17px}} .cov{{display:flex;gap:10px;flex-wrap:wrap}} .cov figure{{margin:0;width:150px;border:4px solid transparent;border-radius:8px;cursor:pointer;text-align:center;font-size:14px}} .cov img{{width:100%;border-radius:5px;display:block}} .cov figure.on{{border-color:#3a8a55;background:#3a8a55;color:#fff}} .wide{{width:100%}}
#offline{{display:none;background:#fde8e8;color:#a33;padding:10px 14px;border-radius:8px;margin-bottom:14px}}</style></head><body>
<h1>口播剪辑 {'选题台' if MODE == '选题' else '审片台'} · {pp['编号']} {E(pp['短名'])}{(' → ' + str(len(items)) + ' 条切片') if len(items) > 1 else ''} · 第 {rounds} 轮</h1>
<div id="offline">现在保存不了批注：请用 bash 20-工具/出片/开审片台.sh 打开本页（本机批注服务没开时，告诉 Claude 一声）。</div>
<p class="lead">{LEAD}</p>
<div id="bar"><span>{OK} <b id="n{OK}">0</b></span><span>要改 <b id="n要改">0</b></span><span>不要 <b id="n不要">0</b></span><span>没看 <b id="n没看">{len(items)}</b></span><span id="saved"></span><span id="warn"></span><button id="done">全部批完，交给 AI</button></div>
{cards}
<script>
const P={json.dumps(os.path.basename(par))}, IDS={json.dumps([it['号'] for it in items])}, TITLES={json.dumps({it['号']: it['标题'][0] for it in items}, ensure_ascii=False)};
let S={{条:{{}},批完:""}}; const OKW={json.dumps(OK, ensure_ascii=False)}, SAVE={json.dumps(SAVE, ensure_ascii=False)}; IDS.forEach(k=>S.条[k]={{标题:TITLES[k],状态:"",整体意见:"",批注:[]}});
const fmt=s=>Math.floor(s/60)+":"+(s%60).toFixed(1).padStart(4,"0");
let tm; function save(){{clearTimeout(tm); tm=setTimeout(async()=>{{
  try{{const r=await fetch("/save?p="+encodeURIComponent(P)+"&f="+encodeURIComponent(SAVE),{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify(S)}});
  const j=await r.json(); document.getElementById("saved").textContent="已保存 "+j.时间.slice(11);}}catch(e){{document.getElementById("offline").style.display="block";}}}},500);}}
function draw(){{const n={{[OKW]:0,要改:0,不要:0,没看:0}};
  IDS.forEach(k=>{{const c=document.getElementById("c"+k), s=S.条[k]; c.className="card"+(s.状态?" s"+s.状态:""); n[s.状态||"没看"]++;
    c.querySelectorAll(".st button").forEach(b=>b.classList.toggle("on",b.dataset.s===s.状态)); c.querySelectorAll(".cov figure[data-c]").forEach(f=>f.classList.toggle("on",f.dataset.c===s.封面)); c.querySelector(".all").value=s.整体意见;
    const ul=c.querySelector(".notes"); ul.innerHTML=""; s.批注.sort((a,b)=>a.秒-b.秒).forEach((x,i)=>{{const li=document.createElement("li");
      li.innerHTML='<span class="t">'+fmt(x.秒)+'</span><textarea placeholder="这里要怎么改？"></textarea><button class="x" title="删掉">×</button>';
      const ta=li.querySelector("textarea"); ta.value=x.文字; ta.oninput=()=>{{x.文字=ta.value;touch();save();}};
      li.querySelector(".t").onclick=()=>{{const v=c.querySelector("video,audio"); v.currentTime=x.秒; v.play();}};
      li.querySelector(".x").onclick=()=>{{s.批注.splice(i,1);touch();draw();save();}}; ul.appendChild(li);}});}});
  Object.keys(n).forEach(k=>document.getElementById("n"+k).textContent=n[k]);
  const d=document.getElementById("done"); d.classList.toggle("on",!!S.批完); d.textContent=S.批完?"已交给 AI（"+S.批完.slice(11,16)+"）":"全部批完，交给 AI"; NV=n.没看;}}
let NV=0, armed=false;
function touch(){{if(S.批完){{S.批完="";document.getElementById("warn").textContent="改动了：改完再点一次「全部批完」";}}}}
document.getElementById("done").onclick=()=>{{if(S.批完) return;
  if(NV&&!armed){{armed=true;document.getElementById("warn").textContent="还有 "+NV+" 条没看，确定批完就再点一次";return;}}
  const t=new Date(),z=x=>String(x).padStart(2,"0"); S.批完=t.getFullYear()+"-"+z(t.getMonth()+1)+"-"+z(t.getDate())+" "+z(t.getHours())+":"+z(t.getMinutes())+":"+z(t.getSeconds());
  document.getElementById("warn").textContent="AI 会自动收到，不用再在对话里说"; draw(); save();}};
IDS.forEach(k=>{{const c=document.getElementById("c"+k), s=()=>S.条[k];
  c.querySelectorAll(".st button").forEach(b=>b.onclick=()=>{{s().状态=s().状态===b.dataset.s?"":b.dataset.s; if(s().状态==="要改"&&!s().批注.length&&!s().整体意见) c.querySelector(".all").focus(); touch();draw();save();}});
  c.querySelectorAll(".cov figure[data-c]").forEach(f=>f.onclick=()=>{{s().封面=s().封面===f.dataset.c?"":f.dataset.c;touch();draw();save();}});
  c.querySelector(".all").oninput=e=>{{s().整体意见=e.target.value;touch();save();}};
  c.querySelector(".add").onclick=()=>{{const v=c.querySelector("video,audio"); touch(); v.pause(); s().批注.push({{秒:Math.round(v.currentTime*10)/10,文字:""}}); if(!s().状态) s().状态="要改"; draw(); save();
    const tas=[...c.querySelectorAll(".notes li")].find(li=>li.querySelector(".t").textContent===fmt(Math.round(v.currentTime*10)/10)); tas&&tas.querySelector("textarea").focus();}};}});
if(location.protocol==="file:") document.getElementById("offline").style.display="block";
fetch(SAVE,{{cache:"no-store"}}).then(r=>r.ok?r.json():null).then(j=>{{if(j&&j.条) IDS.forEach(k=>j.条[k]&&Object.assign(S.条[k],j.条[k])); if(j&&j.批完) S.批完=j.批完; draw();}}).catch(()=>draw());
</script></body></html>"""
out = f"{par}/06-成片/口播剪辑_{pp['编号']}_{'选题台' if MODE == '选题' else '审片台'}.html"; open(out, "w").write(page); print(out)
