#!/usr/bin/env bash
# 《AI原生企业应用架构与体系建设》出版形态构建脚本（可复现）
# 用法：bash tools/build_publish.sh
# 产出：AI原生企业应用架构与体系建设_出版版.html
#       AI原生企业应用架构与体系建设_出版版.epub
#       AI原生企业应用架构与体系建设_出版版_A5.pdf
set -euo pipefail
cd "$(dirname "$0")/.."

BASE="AI原生企业应用架构与体系建设_出版版"

echo "▶ 1/6 分章正文 → 完整版 Markdown（作者审阅稿）"
python3 tools/build_markdown.py

echo "▶ 2/6 Markdown → HTML"
python3 tools/build_book.py

echo "▶ 2.6/6 生成图示样式单源（tools/fig_style.css ← fightml.FIG_CSS）"
python3 - << 'GENEOF'
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), 'tools'))
import fightml
open('tools/fig_style.css', 'w', encoding='utf-8').write(fightml.FIG_CSS)
print('  fig_style.css %d 字节' % len(fightml.FIG_CSS))
GENEOF

echo "▶ 3/6 HTML → EPUB3"
pandoc "${BASE}.html" \
  --from=html --to=epub3 \
  --split-level=2 \
  --toc --toc-depth=3 \
  --css=tools/epub_style.css \
  --css=tools/fig_style.css \
  --lua-filter=tools/flatten_div.lua \
  --metadata title="AI原生企业应用架构与体系建设" \
  --metadata author="AI 落地实践者" \
  --metadata lang="zh-CN" \
  --metadata description="不是改造存量系统，而是建立一套全新的公司级 AI Native 应用架构" \
  -o "${BASE}.epub"

echo "▶ 4/6 HTML → PDF (A5)"
chromium-browser --headless=new --no-sandbox --disable-gpu \
  --disable-dev-shm-usage --hide-scrollbars \
  --no-pdf-header-footer \
  --print-to-pdf-no-header \
  --virtual-time-budget=20000 \
  --print-to-pdf="${BASE}_A5.pdf" \
  "file://$(pwd)/${BASE}.html" 2>/dev/null

echo "▶ 5/6 核验"
python3 - << 'PYEOF'
import re, zipfile, os, json

BASE = "AI原生企业应用架构与体系建设_出版版"
h = open(BASE + '.html', encoding='utf-8').read()
t = re.sub(r'<[^>]+>', '', re.sub(r'<style.*?</style>', '', h, flags=re.S))

print(f"  HTML  {os.path.getsize(BASE+'.html')//1024}KB  外链{len(re.findall(r'https?://', h))}  img{h.count('<img')}  中文字{len(re.findall(r'[一-鿿]', t))}")
# 脱敏词表放在本地不提交的文件里（tools/.desensitize_words.local.txt），仓库内不保留真实词
words = []
wl = 'tools/.desensitize_words.local.txt'
if os.path.exists(wl):
    words = [w.strip() for w in open(wl, encoding='utf-8') if w.strip() and not w.startswith('#')]
hits = {w: len(re.findall(re.escape(w), t)) for w in words}
hits = {k: v for k, v in hits.items() if v}
print(f"  ★脱敏扫描: 通用词{len(re.findall(r'【待核实', t))}  本地词表命中{hits if hits else '0'}")
print(f"  ★图示: <figure>块{h.count('<figure')}  图号{len(set(re.findall(r'图\s*([0-9A-Z]+-[0-9]+)', h)))}  待绘{h.count('fig-pending')}  已绘{h.count('fig-stage-drawn')}")
# ★ 精确统计真实 table 元素（排除 CSS 注释里的字面量）
n_table = len(re.findall(r'<table[\s>]', h))
print(f"  ★表格标签: {n_table}（正文表格已全部转为 CSS 信息图）")

z = zipfile.ZipFile(BASE + '.epub')
chs = [n for n in z.namelist() if re.match(r'EPUB/text/ch\d+\.xhtml$', n)]
et = ''.join(re.sub(r'<[^>]+>', '', z.read(n).decode('utf-8', 'replace')) for n in chs)
nav = z.read('EPUB/nav.xhtml').decode('utf-8', 'replace')
print(f"  EPUB  {os.path.getsize(BASE+'.epub')//1024}KB  {len(chs)}章  目录{len(re.findall('<li', nav))}条  {len(et)}字")

d = open(BASE + '_A5.pdf', 'rb').read()
m = re.search(rb'/MediaBox\s*\[([^\]]+)\]', d)
v = [float(x) for x in m.group(1).split()]
print(f"  PDF   {os.path.getsize(BASE+'_A5.pdf')//1024}KB  {len(re.findall(rb'/Type\s*/Page[^s]', d))}页  {(v[2]-v[0])/72*25.4:.0f}x{(v[3]-v[1])/72*25.4:.0f}mm")
PYEOF
echo "✅ 完成"
