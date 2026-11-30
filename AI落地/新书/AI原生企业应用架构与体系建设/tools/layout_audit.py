#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出版版 HTML 程序化排版检测（Playwright 实测计算样式与溢出）

检测项：
1. 横向溢出（元素 scrollWidth > clientWidth）
2. 表格超宽 / 列宽挤压
3. 文字裁切（overflow hidden 且内容高度超出）
4. 元素重叠（同级块盒相交）
5. 行高异常（行盒高度远大于字号，疑似行距塌陷或撑开）
6. 空块（渲染高度 < 2px）
7. 图片/外链依赖（应为 0）
"""
import os, sys, json
from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                       else "AI原生企业应用架构与体系建设_出版版.html")
OUT = sys.argv[2] if len(sys.argv) > 2 else "build/layout_audit.json"

JS = r"""
() => {
  const out = {overflow:[], table:[], clip:[], overlap:[], empty:[], img:[], ext:[], tall:[], stats:{}};
  const book = document.querySelector('.book');
  const bRect = book.getBoundingClientRect();
  const BOOKW = bRect.width;

  // 统计
  out.stats.h1 = document.querySelectorAll('h1.ch').length;
  out.stats.chpart = document.querySelectorAll('.ch-part').length;
  out.stats.h2 = document.querySelectorAll('h2').length;
  out.stats.h3 = document.querySelectorAll('h3').length;
  out.stats.table = document.querySelectorAll('table').length;
  out.stats.fig = document.querySelectorAll('figure.fig').length;
  out.stats.quote = document.querySelectorAll('.quote-line').length;
  out.stats.blockquote = document.querySelectorAll('blockquote.quote').length;
  out.stats.p = document.querySelectorAll('p').length;
  out.stats.img = document.querySelectorAll('img').length;
  out.stats.external = document.querySelectorAll('a[href^="http"]').length;

  const label = el => {
    let s = el.tagName.toLowerCase();
    if (el.className && typeof el.className === 'string') s += '.' + el.className.trim().split(/\s+/).join('.');
    const t = (el.textContent||'').trim().slice(0, 34);
    return s + ' | ' + t;
  };

  // 1 横向溢出
  document.querySelectorAll('.book *').forEach(el => {
    if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0) {
      const cs = getComputedStyle(el);
      if (cs.overflowX === 'auto' || cs.overflowX === 'scroll') return; // 可横向滚动的容器是设计意图
      out.overflow.push({el: label(el), sw: el.scrollWidth, cw: el.clientWidth, over: el.scrollWidth-el.clientWidth});
    }
  });

  // 2 表格
  document.querySelectorAll('table').forEach((t, i) => {
    const r = t.getBoundingClientRect();
    const wrap = t.closest('.tbl-wrap');
    const info = {i, w: Math.round(r.width), cols: t.querySelectorAll('thead th').length,
                  bookW: Math.round(BOOKW), overBook: Math.round(r.width - BOOKW)};
    if (wrap) {
      info.wrapW = Math.round(wrap.getBoundingClientRect().width);
      info.scrollable = wrap.scrollWidth > wrap.clientWidth + 2;
    }
    // 列宽挤压：某列内容宽远大于其列宽
    const rows = t.querySelectorAll('tbody tr');
    if (rows.length) {
      const cols = rows[0].children.length;
      info.minColW = Math.min(...Array.from(rows[0].children).map(c => Math.round(c.getBoundingClientRect().width)));
      info.maxColW = Math.max(...Array.from(rows[0].children).map(c => Math.round(c.getBoundingClientRect().width)));
    }
    if (info.overBook > 4) out.table.push(info);
  });

  // 3 文字裁切
  document.querySelectorAll('.book p, .book li, .book td, .book th, .book h1, .book h2, .book h3, .book h4, .book .quote-line, .book .fig-name, .book .fig-detail, .book .fig-els li, .book figcaption').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.overflow === 'hidden' || cs.overflowY === 'hidden') {
      if (el.scrollHeight > el.clientHeight + 3) out.clip.push({el: label(el), sh: el.scrollHeight, ch: el.clientHeight});
    }
    if (el.scrollWidth > el.clientWidth + 2) out.clip.push({el: label(el), sw: el.scrollWidth, cw: el.clientWidth});
  });

  // 4 同级块重叠
  const groups = ['.book > h1.ch', '.book > h2', '.book > p', '.book > table', '.book > figure.fig',
                  '.book > blockquote.quote', '.book > .quote-line', '.book > ul.lst', '.book > ol.lst'];
  const all = [];
  groups.forEach(g => document.querySelectorAll(g).forEach(e => all.push(e)));
  all.sort((a,b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
  for (let i=0;i<all.length-1;i++){
    const a = all[i].getBoundingClientRect(), b = all[i+1].getBoundingClientRect();
    if (b.top < a.bottom - 3 && a.height > 0 && b.height > 0) {
      out.overlap.push({a: label(all[i]), b: label(all[i+1]), aBottom: Math.round(a.bottom), bTop: Math.round(b.top)});
    }
  }

  // 5 空块
  document.querySelectorAll('.book p, .book li, .book td, .book .fig-els li').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.height < 2 && (el.textContent||'').trim().length) out.empty.push(label(el));
  });

  // 6 图片/外链
  document.querySelectorAll('img').forEach(el => out.img.push(el.getAttribute('src')));
  document.querySelectorAll('a[href^="http"]').forEach(el => out.ext.push(el.getAttribute('href')));

  // 7 行高异常（正文行盒 > 2.6em 视为异常撑开）
  document.querySelectorAll('.book p, .book li').forEach(el => {
    const cs = getComputedStyle(el);
    const lh = parseFloat(cs.lineHeight);
    const fs = parseFloat(cs.fontSize);
    if (!isNaN(lh) && !isNaN(fs) && lh > fs * 2.6) out.tall.push({el: label(el), lh: Math.round(lh), fs: fs});
  });

  return out;
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 900, "height": 1400})
    pg.goto("file://" + HTML)
    pg.wait_for_timeout(1200)
    r = pg.evaluate(JS)
    # A5 宽度下再跑一次（更窄，检查挤压）
    # A5 实际打印布局：148mm - 14mm×2 = 120mm ≈ 453px @96dpi，且 @media print 下 .book padding 归零
    pg2 = b.new_page(viewport={"width": 453, "height": 1400})
    pg2.emulate_media(media="print")
    pg2.goto("file://" + HTML)
    pg2.wait_for_timeout(1000)
    r2 = pg2.evaluate(JS)
    b.close()

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
json.dump({"wide": r, "narrow": r2}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for tag, d in (("宽屏 900px", r), ("A5打印布局 453px", r2)):
    print("\n=== %s ===" % tag)
    print("  统计:", d["stats"])
    for k in ("overflow", "table", "clip", "overlap", "empty", "img", "ext", "tall"):
        v = d[k]
        if v:
            print("  ★ %s: %d" % (k, len(v)))
            for x in v[:12]:
                print("     ", x)
print("\n报告:", OUT)
