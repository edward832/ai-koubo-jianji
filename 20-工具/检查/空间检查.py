"""只读统计项目磁盘占用。默认查本仓库的 02-项目，也可以传一个或多个项目目录。"""
import argparse
from collections import Counter
import os
from pathlib import Path
import re
import stat


def classify(p):
    if ('.cache', 'webpack') == p.parts[-5:-3] and p.parts[-3].startswith('remotion-production-') and re.fullmatch(r'(index|\d+)\.pack(\.old)?', p.name):
        return '渲染缓存'
    if p.parent.name == '01-预处理' and p.name == '音频16k.raw':
        return '音频缓存'
    if p.parts[-3:-1] == ('06-成片', '作废') and '预览' in p.name and p.suffix == '.mp4':
        return '作废预览'
    if ('03-B_roll' in p.parts and p.parent.parent.name.startswith('B-roll成品')
            and re.fullmatch(r'图形层_S\d+\.mov', p.name)):
        clip = p.parent / (p.parent.name + '.mp4')
        if not clip.is_symlink() and clip.is_file() and clip.stat().st_size:
            return '已有合成片段的图层'
    return '其他项目文件'


def scan(root):
    sizes, counts, seen = Counter(), Counter(), set()
    def fail(err):
        raise err
    for parent, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if d not in {'_模板', '.git', '.venv', 'node_modules'})
        for name in sorted(names):
            f = Path(parent) / name
            s = f.lstat()
            key = (s.st_dev, s.st_ino)
            if not stat.S_ISREG(s.st_mode) or key in seen:
                continue
            seen.add(key)
            group = classify(f)
            if s.st_nlink > 1:
                group = '其他项目文件'
            sizes[group] += s.st_blocks * 512
            counts[group] += 1
    return sizes, counts


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('roots', type=Path, nargs='*')
    for root in ap.parse_args().roots or [Path(__file__).resolve().parents[2] / '02-项目']:
        if root.is_symlink() or not root.is_dir():
            ap.error(f'需要实际目录 {root}')
        sizes, counts = scan(root.resolve())
        print(f'{root}  共 {sum(sizes.values()) / 1e9:.3f} GB')
        for key, n in sizes.most_common():
            print(f'  {key}  {counts[key]} 项  {n / 1e6:.1f} MB')
    print('仅统计。硬链接按每个目录内的实体计一次。图层、预览和缓存仍需核对引用、合成结果及运行状态。')
