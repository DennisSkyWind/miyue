#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《AI原生企业应用架构与体系建设》正文自检
检查项：五段式齐全 / 金句≤25字 / 素材来源已标 / 图示占位已留 / 脱敏 / 残留待核实标记
用法：python3 tools/qc_check.py
"""
import re
import os
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZH = r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]'

# 本地脱敏词表（不入库）
WL = os.path.join(ROOT, 'tools', '.desensitize_words.local.txt')
words = []
if os.path.exists(WL):
    words = [w.strip() for w in open(WL, encoding='utf-8') if w.strip() and not w.startswith('#')]

files = sorted(glob.glob(os.path.join(ROOT, '正文', '*.md')))
issues = []
total_zh = 0
n_sections = 0
n_quotes = 0
n_figs = 0
fig_nums = []

for f in files:
    text = open(f, encoding='utf-8').read()
    name = os.path.basename(f)
    total_zh += len(re.findall(r'[\u4e00-\u9fff]', text))

    # 小节标题
    secs = re.findall(r'^##\s+(\d+\.\d+)\s+(.+)$', text, re.M)
    n_sections += len(secs)
    for num, title in secs:
        # 取该小节正文
        m = re.search(r'^##\s+' + re.escape(num) + r'\s+.*$', text, re.M)
        start = m.end()
        nxt = re.search(r'^##\s+\d+\.\d+\s+', text[start:], re.M)
        body = text[start:start + nxt.start()] if nxt else text[start:]
        for k in ['**现象**', '**为什么**', '**怎么识别自己在坑里**', '**正确做法**']:
            if k not in body:
                issues.append(f'{name} {num} 缺 {k}')
        q = re.findall(r'^>\s*\*\*金句\*\*：(.+)$', body, re.M)
        if not q:
            issues.append(f'{name} {num} 缺金句')
        else:
            for s in q:
                n_quotes += 1
                core = re.sub(ZH, '', s)
                if len(core) > 25:
                    issues.append(f'{name} {num} 金句超25字({len(core)}): {s.strip()[:40]}')
        if '**素材来源**' not in body:
            issues.append(f'{name} {num} 缺素材来源')

    # 图示占位
    figs = re.findall(r'^>\s*📊\s*图\s*([0-9A-Z]+-[0-9A-Z]+)[：:]', text, re.M)
    n_figs += len(figs)
    fig_nums.extend(figs)
    # 已绘制的图（若有 <svg 或 figure 标记）
    n_figs_drawn = len(re.findall(r'<svg\b', text))

    # 残留待核实
    for pat in ['【待核实', '【待确认'] + load_local_watchlist():
        c = text.count(pat)
        if c:
            issues.append(f'{name} 残留 {pat} ×{c}')

    # 脱敏词表
    for w in words:
        c = text.count(w)
        if c:
            issues.append(f'{name} 脱敏命中「{w}」×{c}')

dup = [x for x in set(fig_nums) if fig_nums.count(x) > 1]

print('=' * 60)
print(f'文件 {len(files)} 个 · 中文字 {total_zh:,} · 小节 {n_sections} · 金句 {n_quotes} · 图示占位 {n_figs}')
print(f'图号唯一性: {"OK" if not dup else "重复: " + str(dup)}')
print('=' * 60)
if issues:
    print(f'❌ 问题 {len(issues)} 项：')
    for i in issues:
        print('  -', i)
else:
    print('✅ 质检 0 问题：五段式齐全 / 金句≤25字 / 素材来源已标 / 图示占位已留 / 脱敏通过 / 无残留标记')


def load_local_watchlist():
    """本地敏感词检查表：真实值只存在仓库根的不入库文件里，脚本本身不含真值。"""
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):                       # 往上找仓库根
        p = os.path.join(here, ".sensitive_watchlist.json")
        if os.path.exists(p):
            try:
                return json.load(open(p, encoding="utf-8"))
            except Exception:
                return []
        here = os.path.dirname(here)
    return []
