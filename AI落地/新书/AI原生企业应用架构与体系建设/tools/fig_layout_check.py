#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示版式结构断言：抓「样式没生效导致塌陷」这一类静默故障。

为什么需要它：
  溢出 / 截断 / 裁切 三类检查，在内容塌成单列时**全部会报 0**——
  因为不溢出的前提正是「已经塌了」。所以「无溢出」不能证明版式生效。
  本脚本改查**结构**：承担布局的容器是否真的是 grid/flex，
  且其子项是否**存在同一行的横向并列**（并列没了 = 塌成单列了）。

★ 注意：断言对象是「真正承担布局的元素」，不是外层 wrapper。
  例：.fg-tcmp（外层）是 block 属正常，真正的 flex 在 .fg-tcmp-row。

用法：
  python3 tools/fig_layout_check.py [出版版.html]
退出码 0 = 全部通过；1 = 有塌陷。
"""

import asyncio
import os
import sys

BOOK = '/home/ubuntu/miyue/AI落地/新书/AI原生企业应用架构与体系建设/'
DEFAULT_HTML = os.path.join(BOOK, 'AI原生企业应用架构与体系建设_出版版.html')

# 版式 -> 承担布局的容器选择器
LAYOUT = [
    ('cards',  '.fg-tcards'),
    ('cmp',    '.fg-tcmp-row'),
    ('flow',   '.fg-tflow-band'),
    ('matrix', '.fg-tmatrix'),
]
SAMPLE = 3


async def check(html):
    from playwright.async_api import async_playwright
    problems = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': 900, 'height': 1000})
        await pg.goto('file://' + html)
        await pg.wait_for_timeout(1500)
        nfig = await pg.locator('figure').count()
        if nfig < 50:
            print('★ 页面未正确加载（figure 块仅 %d 个）' % nfig)
            await b.close()
            return None

        for name, sel in LAYOUT:
            n = await pg.locator(sel).count()
            if n == 0:
                problems.append('%s: 选择器 %s 一处都没有' % (name, sel))
                continue
            idxs = list(range(min(SAMPLE, n)))
            res = await pg.evaluate(
                """(args) => {
                  const out = [];
                  const els = document.querySelectorAll(args.sel);
                  args.idxs.forEach(i => {
                    const el = els[i];
                    const cs = getComputedStyle(el);
                    const kids = Array.from(el.children).filter(k => {
                      const r = k.getBoundingClientRect();
                      return r.width > 0 && r.height > 0;
                    });
                    const rows = {};
                    kids.forEach(k => {
                      const r = k.getBoundingClientRect();
                      const key = Math.round(r.top / 4);   // 同一行容差 4px
                      rows[key] = (rows[key] || 0) + 1;
                    });
                    const counts = Object.values(rows);
                    out.push({
                      display: cs.display,
                      gridCols: cs.gridTemplateColumns,
                      kids: kids.length,
                      maxPerRow: counts.length ? Math.max.apply(null, counts) : 0
                    });
                  });
                  return out;
                }""",
                {'sel': sel, 'idxs': idxs})
            for i, r in enumerate(res):
                tag = '%s[%d] %s' % (name, i, sel)
                if r['display'] not in ('grid', 'flex'):
                    problems.append('%s display=%s（期望 grid/flex）→ 样式未生效'
                                    % (tag, r['display']))
                elif r['kids'] >= 2 and r['maxPerRow'] < 2:
                    problems.append('%s %d 个子项全部各占一行 → 塌陷成单列'
                                    % (tag, r['kids']))
                if r['display'] == 'grid' and r['gridCols']:
                    ncol = len([c for c in r['gridCols'].split() if c != 'none'])
                    if r['kids'] >= 4 and ncol <= 1:
                        problems.append('%s grid 仅 1 列 → 塌陷' % tag)
        await b.close()
    return problems


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_HTML
    if not os.path.exists(html):
        print('★ HTML 不存在:', html)
        return 1
    probs = asyncio.run(check(html))
    if probs is None:
        return 1
    if probs:
        print('★ 版式结构异常 %d 处：' % len(probs))
        for x in probs[:20]:
            print('   ', x)
        return 1
    print('✅ 版式结构断言通过：cards/compare/flow/matrix 布局容器均为 grid/flex '
          '且存在横向并列，未塌陷')
    return 0


if __name__ == '__main__':
    sys.exit(main())
