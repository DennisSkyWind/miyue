#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示生成器（极简 SVG DSL）

用途：把《AI原生企业应用架构与体系建设》的 85 张图示，按"图示索引.json"里的
图题与图元清单，用统一的版式与配色绘制成 HTML/SVG，落到 tools/figures/<编号>.html。

约定：
- 画布宽 700，高度由每张图自定；
- 配色与正文出版版一致（--accent/--gold/--ink/--rule 等）；
- 只使用正文已有的概念与口径，不新增数字与案例；
- build_book.py 检测到 tools/figures/<编号>.html 存在时，直接把 SVG 嵌入出版版。

用法：python3 tools/make_figures.py [编号 ...]
"""
import os

# ---- 配色（与 tools/build_book.py 的 CSS 变量一致）----
ACCENT = "#8c3a2e"      # 主色：朱红
ACCENT_SOFT = "#f5e7e1"
GOLD = "#a8791c"        # 次色：金
GOLD_SOFT = "#fdf6e6"
INK = "#1c1a17"
INK_SOFT = "#4a453d"
MUTE = "#8a8177"
RULE = "#d9d1c0"
PAPER = "#fffdf8"
PAPER2 = "#f8f4ec"
TEAL = "#2f6f63"
TEAL_SOFT = "#eaf1ef"

FONT = '"Source Han Sans SC","Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif'


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class Fig:
    """一张图。"""

    def __init__(self, num, title, w=700, h=400):
        self.num = num
        self.title = title
        self.w = w
        self.h = h
        self.parts = []

    # -- 基础元素 --
    def t(self, x, y, s, size=13, color=INK, weight=None, anchor="start", extra=""):
        w = ' font-weight="%s"' % weight if weight else ""
        self.parts.append(
            '<text x="%s" y="%s" text-anchor="%s" font-size="%s"%s fill="%s"%s>%s</text>'
            % (x, y, anchor, size, w, color, (" " + extra) if extra else "", esc(s)))

    def rect(self, x, y, w, h, fill=PAPER, stroke=RULE, sw=1.2, rx=4, dash=None, op=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        o = ' opacity="%s"' % op if op else ""
        self.parts.append(
            '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" '
            'stroke-width="%s"%s%s/>' % (x, y, w, h, rx, fill, stroke, sw, d, o))

    def line(self, x1, y1, x2, y2, color=RULE, sw=1.2, dash=None, arrow=False):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        mk = ' marker-end="url(#%s-ar)"' % self.num if arrow else ""
        self.parts.append(
            '<path d="M%s %s L%s %s" stroke="%s" stroke-width="%s" fill="none"%s%s/>'
            % (x1, y1, x2, y2, color, sw, d, mk))

    def path(self, d, color=ACCENT, sw=1.5, dash=None, arrow=True):
        ds = ' stroke-dasharray="%s"' % dash if dash else ""
        mk = ' marker-end="url(#%s-ar)"' % self.num if arrow else ""
        self.parts.append(
            '<path d="%s" stroke="%s" stroke-width="%s" fill="none" stroke-linejoin="round"%s%s/>'
            % (d, color, sw, ds, mk))

    def marker(self, color=ACCENT, size=9):
        self.parts.append(
            '<marker id="%s-ar" markerWidth="%s" markerHeight="%s" refX="%s" refY="%s" orient="auto">'
            '<path d="M0,0 L%s,%s L0,%s z" fill="%s"/></marker>'
            % (self.num, size, size, size - 1, size / 2, size, size / 2, size, color))

    # -- 组合元素 --
    def band(self, x, y, w, h, label, sub=None, fill=PAPER2, stroke=ACCENT,
             dash=None, label_color=None, fs=15, sub_color=MUTE):
        """一条横向层带：标题 + 副说明。"""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=1.4, rx=5, dash=dash)
        self.t(x + w / 2, y + 26, label, size=fs, weight=700,
               color=label_color or INK, anchor="middle")
        if sub:
            self.t(x + w / 2, y + 46, sub, size=12.5, color=sub_color, anchor="middle")

    def card(self, x, y, w, h, title, sub=None, fill=PAPER, stroke=RULE, sw=1.2,
             tcolor=INK, tfs=13.5, sfs=11.5, scolor=MUTE, sgap=18, tweight=None):
        """一张卡片：标题（可多行，列表）+ 副说明。"""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=4)
        lines = title if isinstance(title, (list, tuple)) else [title]
        cy = y + (h - (len(lines) - 1) * (tfs + 4)) / 2 + tfs * 0.35 if not sub \
            else y + 20
        for i, ln in enumerate(lines):
            self.t(x + w / 2, cy + i * (tfs + 4), ln, size=tfs,
                   color=tcolor, anchor="middle", weight=tweight)
        if sub:
            self.t(x + w / 2, cy + len(lines) * (tfs + 4) - 2 + sgap, sub, size=sfs,
                   color=scolor, anchor="middle")

    def note(self, x, y, w, h, text, color=GOLD, fill=GOLD_SOFT, size=12.5, dash="5 3"):
        """虚线提示条。"""
        self.rect(x, y, w, h, fill=fill, stroke=color, sw=1.1, rx=4, dash=dash)
        self.t(x + w / 2, y + h / 2 + size * 0.36, text, size=size, color=color,
               anchor="middle")

    def chip(self, x, y, w, h, text, fill=PAPER, stroke=RULE, color=INK, size=12,
             sw=1.1, weight=None):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=3)
        self.t(x + w / 2, y + h / 2 + size * 0.36, text, size=size, color=color,
               anchor="middle", weight=weight)

    def arrow_h(self, x1, x2, y, color=ACCENT, sw=1.5, dash=None):
        self.line(x1, y, x2, y, color=color, sw=sw, dash=dash, arrow=True)

    def arrow_v(self, x, y1, y2, color=ACCENT, sw=1.5, dash=None):
        self.line(x, y1, x, y2, color=color, sw=sw, dash=dash, arrow=True)

    def elbow(self, x1, y1, x2, y2, color=ACCENT, sw=1.5, dash=None, mid=None):
        """直角连线：竖-横-竖。"""
        m = mid if mid is not None else (y1 + y2) / 2
        self.path("M%s %s L%s %s L%s %s L%s %s" % (x1, y1, x1, m, x2, m, x2, y2),
                  color=color, sw=sw, dash=dash)

    # -- 输出 --
    def render(self):
        self.marker(ACCENT)
        self.marker(GOLD, 8)
        body = "\n  ".join(self.parts)
        return (
            '<div class="fig-draw"><style>.fig-draw text{font-family:%s}</style>\n'
            '<svg viewBox="0 0 %s %s" xmlns="http://www.w3.org/2000/svg" role="img" '
            'aria-label="%s">\n  %s\n</svg></div>\n'
            % (FONT, self.w, self.h, esc(self.title), body))


def save(fig, outdir):
    p = os.path.join(outdir, "%s.html" % fig.num)
    with open(p, "w", encoding="utf-8") as f:
        f.write(fig.render())
    return p
