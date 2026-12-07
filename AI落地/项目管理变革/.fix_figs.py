#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正 SVG 布局越界：timeline 首尾对齐、flow 固定每行 4 个"""
p = "miyue/AI落地/项目管理变革/.gen_figs_v3.py"
s = open(p, encoding="utf-8").read()

old_tl = """        n = len(items)
        step = (W - 160) / max(n - 1, 1)
        for i, it in enumerate(items):
            x = 80 + i * step
            svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#ffffff" stroke="{C["main"]}" stroke-width="2.5"/>')
            lines = wrap(it, 8)
            ty = y - 34 if i % 2 == 0 else y + 26
            svg.append(f'<text x="{x}" y="{ty}" font-size="13" fill="{C["text"]}" text-anchor="middle">{esc(lines[0])}</text>')
            for j, ln in enumerate(lines[1:3]):
                svg.append(f'<text x="{x}" y="{ty + (j+1)*16}" font-size="13" fill="{C["text"]}" text-anchor="middle">{esc(ln)}</text>')"""

new_tl = """        n = len(items)
        step = (W - 200) / max(n - 1, 1)
        for i, it in enumerate(items):
            x = 100 + i * step
            svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#ffffff" stroke="{C["main"]}" stroke-width="2.5"/>')
            lines = wrap(it, 8)
            ty = y - 34 if i % 2 == 0 else y + 26
            if x < 150:
                anchor, tx = "start", x - 8
            elif x > W - 150:
                anchor, tx = "end", x + 8
            else:
                anchor, tx = "middle", x
            svg.append(f'<text x="{tx}" y="{ty}" font-size="13" fill="{C["text"]}" text-anchor="{anchor}">{esc(lines[0])}</text>')
            for j, ln in enumerate(lines[1:3]):
                svg.append(f'<text x="{tx}" y="{ty + (j+1)*16}" font-size="13" fill="{C["text"]}" text-anchor="{anchor}">{esc(ln)}</text>')"""

old_fl = """        per = max(1, (len(items) + 3) // 4)
        x, y = 60, 120
        for i, it in enumerate(items):
            lines = wrap(it, 10)
            w = 170
            box(svg, x, y, w, 30 + (len(lines) - 1) * 16, lines[:3], C["main_bg"], C["main_bd"], C["main_tx"], 13)
            if i < len(items) - 1 and (i + 1) % per == 0:
                arrow(svg, x + w + 6, y + 25, x + w + 26, y + 25)
                x += w + 34
                y += 96
                if y > H - 90:
                    y = 120
            else:
                arrow(svg, x + w + 6, y + 25, x + w + 26, y + 25)
                x += w + 34
                if x > W - 200:
                    x = 60; y += 96"""

new_fl = """        per = 4
        x, y = 56, 110
        for i, it in enumerate(items):
            lines = wrap(it, 10)
            w = 176
            box(svg, x, y, w, 30 + (len(lines) - 1) * 16, lines[:3], C["main_bg"], C["main_bd"], C["main_tx"], 13)
            if i < len(items) - 1:
                arrow(svg, x + w + 4, y + 25, x + w + 22, y + 25)
            x += w + 26
            if (i + 1) % per == 0 and i < len(items) - 1:
                x = 56
                y += 100
                if y > H - 90:
                    y = 110"""

assert old_tl in s and old_fl in s
s = s.replace(old_tl, new_tl).replace(old_fl, new_fl)
open(p, "w", encoding="utf-8").write(s)
print("patched")
