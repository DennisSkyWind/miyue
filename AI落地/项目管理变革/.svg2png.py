#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 chromium 把 61 张 SVG 批量渲染为 PNG（2x）"""
import asyncio, glob, os
from playwright.async_api import async_playwright

BASE = "miyue/AI落地/项目管理变革/"
OUT = BASE + "图版/"


async def main():
    files = sorted(glob.glob(OUT + "fig_*.svg"))
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 900, "height": 520}, device_scale_factor=2)
        for i, f in enumerate(files, 1):
            svg = open(f, encoding="utf-8").read()
            html = ("<html><head><style>body{margin:0;background:#fff}"
                    "svg{display:block}</style></head><body>" + svg + "</body></html>")
            await page.set_content(html)
            await page.wait_for_timeout(60)
            png = f.replace(".svg", ".png")
            await page.screenshot(path=png, clip={"x": 0, "y": 0, "width": 900, "height": 520})
            if i % 15 == 0:
                print(f"  {i}/{len(files)}")
        await browser.close()
    print(f"完成 {len(files)} 张 PNG")


asyncio.run(main())
