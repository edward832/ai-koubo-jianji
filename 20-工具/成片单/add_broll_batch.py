#!/usr/bin/env python3
"""按点位表把一整套 B-roll 插进 CapCut 草稿（主轨不动，全部放在主轨之上的叠加轨）。

用法：python3 add_broll_batch.py <草稿文件夹> <B-roll点位表.json> <素材根目录> <快照目录> <快照前缀>

- 素材：<素材根目录>/<id>_<标题>/<id>_<标题>.(mov|mp4)，mov 优先（贴片带透明）
- 轨道（tracks 顺序，从下到上）：主轨(tracks[0]) → B-roll(整屏) → B-roll_贴片 → 压暗 → 人名条 → 文字
- 层级 render_index：整屏 = 压暗-2，贴片 = 压暗-1（都在压暗之下，标题、字幕、人名条之下）
- 已有的「B-roll」「B-roll_贴片」轨上的片段会被这套替换（只改这份草稿；素材文件不动）
- 写入前后各存一份快照；根目录 draft_info.json 与 Timelines/<id>/draft_info.json 写成一样
- 写入前确认 CapCut 没在运行（否则它关闭时会用内存旧版本覆盖）
- 规矩：已插入过草稿的素材文件不许改名、不许挪动、不许删（CapCut 打开草稿后会把素材登记进 draft_meta_info.json 的素材库，挪走就弹「链接媒体」）。新版本一律用新文件名/新目录，旧文件原地保留
"""
import copy, glob, json, os, subprocess, sys, time, uuid


def new_id():
    return str(uuid.uuid4()).upper()


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,pix_fmt:format=duration", "-of", "json", path],
                         check=True, capture_output=True, text=True).stdout
    info = json.loads(out)
    v = [s for s in info["streams"] if s.get("codec_type") == "video"][0]
    has_audio = any(s.get("codec_type") == "audio" for s in info["streams"])
    return round(float(info["format"]["duration"]) * 1e6), int(v["width"]), int(v["height"]), has_audio, v.get("pix_fmt", "")


def find_track(tracks, name):
    return next((t for t in tracks if t.get("name") == name), None)


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    draft_dir, table, media_root, snap_dir, prefix = sys.argv[1:6]
    if subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True).returncode == 0:
        if os.environ.get("CAPCUT_HOME_ONLY") != "1":
            sys.exit("CapCut 正在运行，先退出再写草稿（确认这份草稿没在 CapCut 里打开时，可设 CAPCUT_HOME_ONLY=1 继续）")
        print("注意：CapCut 在运行，按调用方确认只停在首页、这份草稿没打开")
    root_p = os.path.join(draft_dir, "draft_info.json")
    tl_ps = glob.glob(os.path.join(draft_dir, "Timelines", "*", "draft_info.json"))
    raw = open(root_p, "rb").read()
    for p in tl_ps:
        if open(p, "rb").read() != raw:
            print(f"注意：{p} 和根目录 draft_info.json 不一样，以根目录为准")
    ts = time.strftime("%Y%m%d_%H%M%S")
    open(os.path.join(snap_dir, f"{prefix}前_{ts}.json"), "wb").write(raw)

    d = json.loads(raw)
    mats, tracks = d["materials"], d["tracks"]
    main_t = tracks[0]
    if main_t.get("type") != "video" or main_t.get("name") != "主轨":
        sys.exit(f"tracks[0] 不是主轨：{main_t.get('name')}")
    main_sig = [(s["material_id"], s["target_timerange"]["start"], s["target_timerange"]["duration"],
                 s["source_timerange"]["start"]) for s in main_t["segments"]]
    dark_t = find_track(tracks, "B版墨绿渐变") or find_track(tracks, "压暗")
    if not dark_t or not dark_t["segments"]:
        sys.exit("缺少有效的 B 版渐变或压暗轨，无法定位图层")
    dark_ri = min(s.get("render_index", 0) for s in dark_t["segments"])
    main_ri = max(s.get("render_index", 0) for s in main_t["segments"])
    ri_full, ri_card = dark_ri - 2, dark_ri - 1
    assert ri_full > main_ri

    vids = {v["id"]: v for v in mats["videos"]}
    mat_tpl = vids[main_t["segments"][0]["material_id"]]
    seg_tpl = dark_t["segments"][0]
    index = {o["id"]: (k, o) for k, lst in mats.items() if isinstance(lst, list)
             for o in lst if isinstance(o, dict) and "id" in o}

    # 清空旧 B-roll 轨（只是这份草稿里的片段）
    for name in ("B-roll", "B-roll_贴片"):
        t = find_track(tracks, name)
        if t is not None:
            print(f"清空旧轨「{name}」上的 {len(t['segments'])} 段")
            t["segments"] = []

    def ensure_track(name, after):
        t = find_track(tracks, name)
        if t is None:
            t = copy.deepcopy({k: v for k, v in dark_t.items() if k != "segments"})
            t["id"] = str(uuid.uuid4()).upper()
            t["name"] = name
            t["is_default_name"] = False
            t["segments"] = []
            tracks.insert(tracks.index(after) + 1, t)
        return t

    t_full = ensure_track("B-roll", main_t)
    # 贴片轨紧跟整屏轨
    t_card = find_track(tracks, "B-roll_贴片")
    if t_card is None:
        t_card = ensure_track("B-roll_贴片", t_full)
    else:
        tracks.remove(t_card)
        tracks.insert(tracks.index(t_full) + 1, t_card)

    segs = json.load(open(table, encoding="utf-8"))["segments"]
    if not segs: sys.exit("点位表为空，保留原草稿。请先核对本轮分镜。")
    report = []
    for s in segs:
        # 先找和标题完全对应的目录（同编号有旧版本目录时不会拿错），找不到再按编号找
        import re as _re
        exact = os.path.join(media_root, f"{s['id']}_" + _re.sub(r"[\s·/：:]", "", s.get("title", "")))
        pat = exact if os.path.isdir(exact) else os.path.join(media_root, f"{s['id']}_*")
        files = sorted(glob.glob(os.path.join(pat, f"{s['id']}_*.mov"))) + \
                sorted(glob.glob(os.path.join(pat, f"{s['id']}_*.mp4")))
        if s.get("path"):
            selected = os.path.join(os.path.dirname(table), s["path"])
            files = [selected] if os.path.isfile(selected) else []
        elif len({os.path.dirname(f) for f in files}) > 1:
            sys.exit(f"{s['id']} 存在多个同编号目录，请在点位表指定 path")
        if not files:
            sys.exit(f"找不到 {s['id']} 的素材")
        f = os.path.realpath(files[0])
        dur, w, h, has_audio, pix = probe(f)
        mat = copy.deepcopy(mat_tpl)
        mat.update({"id": new_id(), "type": "video", "path": f, "material_name": os.path.basename(f),
                    "duration": dur, "width": w, "height": h, "unique_id": uuid.uuid4().hex,
                    "local_material_id": str(uuid.uuid4())})
        if "has_audio" in mat:
            mat["has_audio"] = has_audio
        if "has_sound_separated" in mat:
            mat["has_sound_separated"] = False
        if "audio_fade" in mat:
            mat["audio_fade"] = None
        mats["videos"].append(mat)

        seg = copy.deepcopy(seg_tpl)
        seg.update({"id": new_id(), "material_id": mat["id"], "speed": 1.0, "volume": 0.0,
                    "keyframe_refs": [], "common_keyframes": []})
        start = round(s["start"] * 1e6)
        seg["source_timerange"] = {"start": 0, "duration": dur}
        seg["target_timerange"] = {"start": start, "duration": dur}
        refs = []
        for rid in seg_tpl.get("extra_material_refs", []):
            if rid in index:
                kind, obj = index[rid]
                o = copy.deepcopy(obj)
                o["id"] = new_id()
                if kind == "speeds":
                    o["speed"] = 1.0
                    if "curve_speed" in o: o["curve_speed"] = None
                    if "mode" in o: o["mode"] = 0
                mats[kind].append(o)
                refs.append(o["id"])
        seg["extra_material_refs"] = refs
        card = s["form"] != "整屏"
        t = t_card if card else t_full
        seg["render_index"] = ri_card if card else ri_full
        if dark_t["name"] == "B版墨绿渐变" and (s.get("视觉类型") or s.get("形式")) == "全屏插画":
            headings = [x["render_index"] for tr in tracks if tr.get("name","").startswith("标题_") for x in tr["segments"]]
            if headings: seg["render_index"] = max(headings) + 1
        if "raw_segment_id" in seg:
            seg["raw_segment_id"] = t["id"]
        seg["track_render_index"] = 0
        t["segments"].append(seg)
        report.append((s["id"], t["name"], seg["render_index"], start / 1e6, (start + dur) / 1e6, os.path.basename(f), pix))

    for t in (t_full, t_card):
        t["segments"].sort(key=lambda x: x["target_timerange"]["start"])
    # 校验：同轨不重叠；两轨之间同一时刻最多一段
    allseg = sorted([(x["target_timerange"]["start"], x["target_timerange"]["start"] + x["target_timerange"]["duration"])
                     for t in (t_full, t_card) for x in t["segments"]])
    for a, b in zip(allseg, allseg[1:]):
        if a[1] > b[0]:
            sys.exit(f"B-roll 重叠：{a} vs {b}")
    if max(x[1] for x in allseg) > d["duration"]:
        sys.exit("B-roll 超出成片时长")
    new_sig = [(s["material_id"], s["target_timerange"]["start"], s["target_timerange"]["duration"],
                s["source_timerange"]["start"]) for s in tracks[0]["segments"]]
    assert tracks[0] is main_t and new_sig == main_sig, "主轨被改动了"

    out = json.dumps(d, ensure_ascii=False).encode("utf-8")
    for p in [root_p] + tl_ps:
        open(p, "wb").write(out)
    open(os.path.join(snap_dir, f"{prefix}.json"), "wb").write(out)
    print("轨道顺序：", [f"{t.get('name')}({t['type']})" for t in tracks])
    for r in report:
        print(f"{r[0]:5} {r[1]:11} ri={r[2]} {r[3]:8.3f}–{r[4]:8.3f}s  {r[5]}  {r[6]}")


if __name__ == "__main__":
    main()
