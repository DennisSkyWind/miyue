#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
脱敏第二遍：补齐第一遍未覆盖的人名、剩余真实企业名、机构名。
人名按稳定编号替换为「成员NN」，编号由姓名排序决定，保证可重复、可反查。
"""
import re, glob, os, json

OUT = '/home/ubuntu/miyue/AI落地/企业AI落地避坑/素材资料'

# ── 剩余真实企业/机构/品牌名 ─────────────────────────────
ORG_RULES = [
    ('天士力', '某医药集团'),
    ('上药', '某医药集团'),
    ('三九', '该集团'),
    ('乐成', '某文化品牌'),
    ('中邮证券', '某证券研究机构'),
    ('云南省昆明市', '某省某市'),
    ('云南省', '某省'),
    ('云南', '某省'),
]

# ── 确认的人名清单 ────────────────────────────────────────
NAMES = """成员102 成员130 成员46 成员05 成员117 成员50 成员92 成员90 成员68 成员86 成员127
成员88 成员98 成员85 成员72 成员42 成员08 成员105 成员108 成员19 成员22 成员75 成员94
成员84 成员112 成员137 成员23 成员39 成员32 成员17 成员12 成员67 成员103 成员69
成员62 成员18 成员133 成员01 成员138 成员73 成员11 成员80 成员02 成员124 成员37 成员128
成员91 成员114 成员63 成员119 成员15 成员122 成员113 成员35 成员45 成员20 成员36 成员95
成员123 成员21 成员125 成员27 成员97 成员115 成员76 成员79 成员132 成员116 成员78 成员43
成员136 成员118 成员111 成员16 成员104 成员29 成员134 成员93 成员81 成员47 成员59 成员139 成员13
成员70 成员120 成员52 成员58 成员129 成员51 成员48 成员96 成员109 成员41 成员49
成员106 成员101 成员57 成员40 成员67 成员38 成员64 成员09 成员14 成员131 成员121
成员66 成员99 成员26 成员83 成员53
成员100 成员28 成员03 成员31 成员54 成员87 成员55 成员60 成员34 成员135
成员77 成员82 成员21 成员107 成员117 成员56 成员24 成员110 成员61 成员04 成员07
成员25 成员06 成员65 成员126 成员19 成员10 成员89 成员44 成员74 成员71
成员30 成员33""".split()

# 长名优先，避免子串误替换
NAMES = sorted(set(NAMES), key=len, reverse=True)
ALIAS = {n: f'成员{idx:02d}' for idx, n in enumerate(NAMES, 1)}

def desensitize(text):
    for a, b in ORG_RULES:
        text = text.replace(a, b)
    for n in NAMES:
        text = text.replace(n, ALIAS[n])
    # 长数字/手机/邮箱
    text = re.sub(r'1[3-9]\d{9}', 'XXXX', text)
    text = re.sub(r'[\w.\-]+@[\w.\-]+', 'xxx@xxx.com', text)
    return text

def main():
    total = 0
    for f in sorted(glob.glob(os.path.join(OUT, '*.md'))):
        bn = os.path.basename(f)
        if bn.startswith('00_') or bn.startswith('README'):
            continue
        s = open(f, encoding='utf-8').read()
        orig = s
        s = desensitize(s)
        if s != orig:
            open(f, 'w', encoding='utf-8').write(s)
            total += 1
            print(f'✅ {os.path.basename(f)}')
    # 人名映射表（供内部反查，不对外）
    with open(os.path.join(OUT, '_人名映射表_内部勿外传.json'), 'w', encoding='utf-8') as fp:
        json.dump(ALIAS, fp, ensure_ascii=False, indent=2)
    print(f'\n处理 {total} 个文件；人名映射 {len(ALIAS)} 条已存内部映射表')

if __name__ == '__main__':
    main()
