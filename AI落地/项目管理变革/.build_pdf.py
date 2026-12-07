#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正图片相对路径 + 生成 PDF"""
import re, os
BASE = "miyue/AI落地/项目管理变革/"
p = BASE + ".build_final.py"
s = open(p, encoding="utf-8").read()
s = s.replace('f\'<div class="figwrap"><img src="fig_{num}.svg"', 'f\'<div class="figwrap"><img src="../图版/fig_{num}.svg"')
s = s.replace('src="cover_一张图看懂本书.png"', 'src="../图版/cover_一张图看懂本书.png"')
s = s.replace('src="cover_三快两轨.png"', 'src="../图版/cover_三快两轨.png"')
open(p, "w", encoding="utf-8").write(s)
print("paths patched")

# PDF
import asyncio
from playwright.async_api import async_playwright

async def main():
    src = "file://" + BASE + "构建产物/全书_v1.0.html"
    out = BASE + "构建产物/全书_v1.0.pdf"
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        pg = await b.new_page()
        await pg.goto(src, wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        await pg.emulate_media(media="print")
        await pg.pdf(path=out, format="A4", print_background=True,
                     margin={"top": "18mm", "bottom": "16mm", "left": "16mm", "right": "16mm"},
                     display_header_footer=True,
                     header_template='<div style="font-size:8px;color:#999;width:100%;padding:0 16mm">AI 项目管理的变革 · v1.0</div>',
                     footer_template='<div style="font-size:8px;color:#999;width:100%;text-align:right;padding:0 16mm"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        await b.close()
    print("PDF:", out, os.path.getsize(out) / 1024 / 1024, "MB")

asyncio.run(main())
