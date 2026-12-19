"""定位现行项目的分镜、成片和时间表。只读，禁止按文件名字典序猜版本。"""
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def conversation(pj):
    return pj.get('素材类型') in ('饭局', '访谈', '会议', '多人对谈', '长素材切片')


def square(pj):
    return Path(pj.get('包装版式') or '').name in ('方形转竖屏_B版.md', '方形转竖屏_B版')


def paths(proj, pj):
    p = Path(proj).resolve()
    n = pj.get('成片单名') or ''
    f = pj.get('本场分镜') or {}
    sb = p / (f.get('当前分镜') or '03-B_roll/分镜工程/分镜草案.json')
    return dict(
        草案=sb, 分镜=sb.parent / 'src/分镜数据.json',
        定格=sb.parent / '定格', 复查=p / (f.get('复查') or sb.parent / '关键帧复查.md'),
        点位=p / (f.get('时间表') or '03-B_roll/B-roll成品/点位表.json'),
        草稿=p / '04-成片单' / n / 'draft_info.json', 成片=p / '06-成片' / (n + '_预览.mp4'))


def output_table(proj, pj):
    """新版本用项目记录，显式 BROLL_DIR 只影响本次生成。"""
    import os
    override = os.environ.get("BROLL_DIR")
    if override:
        return Path(proj).resolve() / '03-B_roll' / override / '点位表.json'
    return paths(proj, pj)['点位']


def video(proj, pj):
    files = paths(proj, pj)
    f, draft = files['成片'], files['草稿']
    if not pj.get('成片单名') or not f.is_file() or not f.stat().st_size:
        raise ValueError(f'缺少现行成片 {f}，请先出片')
    if not draft.is_file() or draft.stat().st_mtime_ns > f.stat().st_mtime_ns:
        raise ValueError(f'{f.name} 与现行草稿版本不一致')
    return f


def kind(s):
    # 全透明只是技术格式。文字提示、字幕不能当插画。
    return s.get('视觉类型') or s.get('variant') or s.get('形式') or s.get('form')


def visual(s, profile):
    return kind(s) in profile['计入画面']


def coverage(points, duration, profile):
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('片长无效')
    total = right = 0
    for s in sorted(points, key=lambda e: e['start']):
        if visual(s, profile):
            a, b = max(0, s['start']), min(s['end'], duration)
            total += max(0, b - max(a, right))
            right = max(right, b)
    return total / duration


def profile_for(pj):
    rhythm = load(ROOT / '10-地基/B-roll标准.json')['节奏']
    if not conversation(pj):
        return None
    mode = rhythm['对谈']
    if '画面占比目标' in pj:
        mode['密度目标'] = pj['画面占比目标']
    return mode


def check_tracks(files, pj):
    """点位、分镜和实际插入的两个轨道逐一配对，兼容旧版目录约定。"""
    draft = load(files['草稿'])
    table = load(files['点位'])
    plan = sorted(load(files['分镜']), key=lambda x: x['start'])
    points = sorted(table['segments'], key=lambda x: x['start'])
    tracks = [(t['name'], s) for t in draft['tracks']
              if t.get('name') in ('B-roll', 'B-roll_贴片') for s in t['segments']]
    tracks.sort(key=lambda x: x[1]['target_timerange']['start'])
    if not points or len(points) != len(tracks) or len(points) != len(plan):
        raise ValueError(f'分镜 {len(plan)}、点位 {len(points)}、实际入轨 {len(tracks)}，须非空且一致')
    materials = {v['id']: Path(v['path']) for v in draft['materials']['videos'] if v.get('path')}
    duration = draft['duration'] / 1e6
    profile = profile_for(pj)
    result = []
    last = 0
    for point, form, (track, seg) in zip(points, plan, tracks):
        ident = point['id']
        span = seg['target_timerange']
        a = span['start'] / 1e6
        b = a + span['duration'] / 1e6
        if a < last - .00001 or b <= a or b > duration + .034:
            raise ValueError(f'{ident} 实际入轨重叠、越界或时长无效')
        last = b
        for ref in (point, form):
            if not (abs(a-ref['start']) <= .034 and abs(b-ref['end']) <= .034):
                raise ValueError(f'{ident} 入轨时间与当前点位或分镜不符')
        if point.get('shot') and form.get('source') and point['shot'] != form['source']:
            raise ValueError(f'{ident} 镜头标识不同')
        expected = 'B-roll_贴片' if point['form'] == '贴片' else 'B-roll'
        if track != expected:
            raise ValueError(f'{ident} 所在轨道错误')
        material = materials[seg['material_id']].resolve()
        if not material.is_file() or not material.stat().st_size:
            raise ValueError(f'{ident} 缺少实际动画文件')
        if point.get('path'):
            match = material == (files['点位'].parent / point['path']).resolve()
        else:
            match = (material.parent.parent == files['点位'].parent.resolve()
                     and material.parent.name.startswith(ident+'_') and material.stem.startswith(ident+'_'))
        if not match:
            raise ValueError(f'{ident} 素材路径与现行点位表不同')
        if seg.get('visible') is False or (seg.get('clip') or {}).get('alpha', 1) == 0:
            raise ValueError(f'{ident} 片段不可见')
        category = kind(form) if profile and kind(form) in profile['计入画面'] + profile['非画面'] else kind(point)
        if profile and category not in profile['计入画面'] + profile['非画面']:
            raise ValueError(f'{ident} 请标明视觉类型，不能凭轨道名计算覆盖率')
        result.append(dict(id=ident, start=a, end=b, 视觉类型=category, path=str(material),
                           key=form.get('key', (a+b)/2)))
    return result, duration


def captions(proj, pj):
    """提取正在预览的字幕。普通口播整屏移除字幕时保留原声预演文本供复听。"""
    f = paths(proj, pj)
    d = load(f['草稿'])
    items = {m['id']: m for m in d['materials']['texts']}
    spans = [s for t in d['tracks'] if t.get('name', '').startswith('字幕') for s in t['segments']]
    lines = [json.loads(items[s['material_id']]['content'])['text']
             for s in sorted(spans, key=lambda x: x['target_timerange']['start'])]
    ranges = f['点位'].with_name('整屏时段.json')
    if not square(pj) and ranges.exists() and load(ranges):
        return (Path(proj) / '02-A_roll/字幕预演.txt').read_text().splitlines()
    if not lines:
        raise ValueError('当前草稿缺字幕轨')
    return lines


def sensitive(text):
    import re
    return bool(re.search(r'不|没|无|否|未|别|非|只|但|除非|需要|不能|千万|[0-9零〇一二两三四五六七八九十百千亿%]', text))


def selected(proj):
    """只读本轮切条方案，绝不把同前缀的弃片一起捞回来。"""
    root = Path(proj).resolve()
    plan = root/'02-A_roll/切条方案.json'
    if not plan.exists():
        return [(root, None)]
    prefix = load(root/'项目.json')['编号']
    result = []
    seen = set()
    for item in load(plan)['条']:
        if item.get('状态') in ('不要', '不要这条', '排除', '暂缓'):
            continue
        key = prefix + str(item['号'])
        matches = [p for p in root.parent.iterdir() if p.name.startswith(key + '_') and (p/'项目.json').is_file()]
        if len(matches) != 1 or key in seen:
            raise ValueError(f'{key} 片号重复或无法唯一匹配，请核对切条方案')
        seen.add(key)
        result.append((matches[0], item))
    if not result:
        raise ValueError('切条方案没有入选项目')
    return result


if __name__ == '__main__':
    import sys
    for directory, _ in selected(sys.argv[1]):
        print(directory)
