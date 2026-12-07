#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《大模型时代的项目管理变革》工作区脱敏器。

★ 设计约束（沿用新书踩过的坑）：
  本脚本**不得硬编码任何待脱敏的真实值**，否则脚本本身就成了泄漏源。
  真实值一律从本地词表读取（--words，默认 tools/.desensitize_words.local.txt，
  该文件不入库、已被 .gitignore 排除）。

用法：
  python3 tools/desensitize_book2.py            # 干跑，只报告
  python3 tools/desensitize_book2.py --apply    # 实际改写
"""

import argparse
import json
import os
import re
import sys

# ★ 路径一律由 __file__ 推导，不写死家目录——否则脚本自身会暴露本机结构
_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE) + '/'
DEFAULT_WORDS = os.path.join(_HERE, '.desensitize_words.local.txt')
# 可选的补充词表（若不存在自动跳过），用环境变量指定，避免写死路径
MAP = os.environ.get('DESENS_EXTRA_WORDS', '')

# 文本类文件才需要改写
TEXT_EXT = ('.md', '.html', '.py', '.json', '.css', '.svg', '.sh', '.txt',
            '.yaml', '.yml', '.js')
# 构建产物目录：已实测 0 命中，但仍在扫描范围内（防止以后生成物带脏）

# ---- 定向规则（结构化，不含真实值）----
DIRECT = [
    # 署名行：作者：<任意非括号内容>（内部审阅版署名） -> 内部审阅版（署名待定）
    (re.compile(r'作者[：:]\s*[^（(\n]{1,20}[（(]\s*内部审阅版[^）)]*[）)]'),
     '内部审阅版（署名待定）'),
    # 文件名里的作者昵称（★ 规则内不得出现真实昵称）
    (re.compile(r'待[^、，。；\s\n]{1,6}确认清单'), '待确认清单'),
    # ★ 本地路径泛化：暴露用户名、家目录与内部工作区结构
    #   规则内只写「结构」不写「具体值」，家目录用通配
    (re.compile(r'/home/[a-z_]+/'), ''),
    (re.compile(r'\.copaw/workspaces/[^/\s]+/'), '内部工作区/'),
    (re.compile(r'/home/[a-z_]+'), '本机'),
    # ★ 平台名的"举例"语境：整句改写，避免替换后读着别扭
    #   ★ 规则内**不得出现真实平台名**，否则本脚本自身就是泄漏源
    (re.compile(r'走即时通讯——\*\*[^）]{2,30}\*\*'), '走企业现有的沟通工具即可'),
    (re.compile(r'直接(?:在|通过)[^，。；\s\n]{2,10}(?:里|中)?回复'), '直接在沟通工具里回复'),
    (re.compile(r'\*\*走即时通讯[^）]{0,30}\*\*'), '**走企业现有的沟通工具即可**'),
]


def load_words(paths):
    words = {}
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        if p.endswith('.json'):
            try:
                d = json.load(open(p, encoding='utf-8'))
            except Exception:
                continue
            def walk(o):
                if isinstance(o, dict):
                    for k, v in o.items():
                        if isinstance(v, str) and len(v) >= 2:
                            words.setdefault(v, '替换词')
                        else:
                            walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(d)
        else:
            for l in open(p, encoding='utf-8'):
                l = l.strip()
                if l and not l.startswith('#'):
                    if '|' in l:
                        a, b = l.split('|', 1)
                        words[a.strip()] = b.strip()
                    else:
                        words.setdefault(l, '替换词')
    return words


def collect_files(root):
    out = []
    for r, d, fs in os.walk(root):
        d[:] = [x for x in d if x not in ('__pycache__', '.git')]
        for fn in sorted(fs):
            fp = os.path.join(r, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext not in TEXT_EXT:
                continue
            # ★ 词表文件本身就是真实值的存放处，跳过（它也不入库）
            if os.path.basename(fp).startswith('.desensitize_words'):
                continue
            # ★ 本脚本自身也不能被改写：规则文本会被自己的规则命中
            if os.path.basename(fp) == 'desensitize_book2.py':
                continue
            out.append(fp)
    return out


def desensitize_text(t, words):
    """★ 顺序要紧：**先跑定向规则，再跑词表**。
    反过来的话，词表先把平台名换掉，定向规则的整句模式就匹配不到了。"""
    hits = {}
    for rx, rep in DIRECT:
        t, n = rx.subn(rep, t)
        if n:
            hits['[规则]'] = hits.get('[规则]', 0) + n
    for w, rep in words.items():
        if not w or w == rep:
            continue
        n = t.count(w)
        if n:
            t = t.replace(w, rep)
            hits[w] = n
    # ★ 后处理：逐行校验粗体标记是否成对。
    #   作者手写时偶有多打 ** 的行（如 "…**逐级汇总的节奏**"），
    #   只在整行 ** 数为奇数、且行尾是 ** 时，才去掉行尾那一个。
    #   ★ 绝不能用正则全局匹配 "行尾的 **"——那会误伤所有正常以加粗收尾的表格行。
    lines = t.split('\n')
    fixed = 0
    for i, ln in enumerate(lines):
        if ln.count('**') % 2 == 1 and ln.rstrip().endswith('**'):
            lines[i] = ln.rstrip()[:-2].rstrip()
            fixed += 1
    if fixed:
        t = '\n'.join(lines)
        hits['[粗体配对]'] = hits.get('[粗体配对]', 0) + fixed
    return t, hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--words', nargs='*', default=[DEFAULT_WORDS, MAP])
    ap.add_argument('--report', default='')
    a = ap.parse_args()

    words = load_words(a.words)
    if not words:
        print('★ 词表为空，先建本地词表')
        return 1
    print('词表 %d 词：%s' % (len(words), '、'.join(sorted(words)[:10])))

    files = collect_files(a.root)
    total = 0
    changed = []
    for fp in files:
        try:
            t = open(fp, encoding='utf-8').read()
        except Exception:
            continue
        t2, hits = desensitize_text(t, words)
        if hits:
            total += sum(hits.values())
            changed.append((os.path.relpath(fp, a.root), hits))
            if a.apply:
                open(fp, 'w', encoding='utf-8').write(t2)

    print('\n扫描文本文件 %d 个，命中 %d 个文件 / %d 处'
          % (len(files), len(changed), total))
    for rel, h in sorted(changed, key=lambda x: -sum(x[1].values()))[:25]:
        print('  %-56s %s' % (rel[:56],
              '、'.join('%s×%d' % (k, v) for k, v in sorted(h.items(), key=lambda x: -x[1]))[:52]))

    if a.report:
        json.dump({'files': [{'file': r, 'hits': h} for r, h in changed]},
                  open(a.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('报告已写:', a.report)

    if not a.apply:
        print('\n（干跑模式，未改文件；加 --apply 执行）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
