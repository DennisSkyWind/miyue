#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示批量生成器（v2 · 指令剥离版）

问题背景：图示索引.json 的 desc/els 字段里，"右侧画出…""并标注…""横轴七个评估维度"
这类**作图指令**与真正的实体内容混在一起。v1 把两者都当节点渲染，结果图里全是
"怎么画"的说明，读者拿不到任何信息 —— mn21 视觉审阅判为"不可用"。

v2 的三条硬规则：
  规则 1（指令剥离）：节点只保留实体内容。以位置词/动作词开头的从句，剥掉前缀
        留下实体短语；整句都是指令的，丢弃。
  规则 2（诚实降级）：剥离后实体不足以构成结构的图（节点 < 2），**不生成实图**，
        保留占位块，并把"这张图缺什么数据"写进 build/fig_manual_todo.json。
        宁可留占位块，也不产出误导性的假图。
  规则 3（caption 不重复）：caption 取 desc 中相对节点有增量的部分；无增量则不显示。
        caption 不限行数，按内容自动增高（v1 硬截两行导致多处半句截断）。

输出：tools/figures/<编号>.html；build/fig_manual_todo.json（需人工绘制的图）。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figgen import (Fig, save, ACCENT, ACCENT_SOFT, GOLD, GOLD_SOFT, INK,
                    INK_SOFT, MUTE, RULE, PAPER, PAPER2, TEAL, TEAL_SOFT)

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
IDX = os.path.join(BASE, "图示索引.json")
OUT = os.path.join(HERE, "figures")
TODO = os.path.join(BASE, "build", "fig_manual_todo.json")

W = 700
PAD = 30
INNER = W - 2 * PAD
CHARW = 1.03

# 位置词 / 动作词前缀（剥离用）
POS = r'(右侧|左侧|上方|下方|顶部|底部|中间|右支|左支|横轴|纵轴|内层|外层|上层|下层|前段|后段|上半|下半|左列|右列|左栏|右栏)'
ACT = r'(画出|画出并|列出|列出并|标出|标注|注明|注明并|单列|单画|放置|放上|写上|填入|加一条|画一条|画一个|画两|画三|画四|画五|并画|并标|并列出|并注明|标出并|注明并标出)'
PRE = re.compile(r'^(?:并|同时|再|另|然后|接着|以及|与|和|且|则|就|还|也)*')
HEAD = re.compile(r'^%s(?:%s)?' % (POS, ACT))
TAIL = re.compile(r'^(?:并|同时|再|另|然后|接着)*%s(?:%s)?' % (POS, ACT))


OPEN = '\u300c\u201c\u2018\"'
CLOSE = '\u300d\u201d\u2019\"'


def split_units(s):
    """按标点切成分句，但**引号内部不切**。

    v2 的教训：按「、」硬切会把 `右支单画"**部门主动下线的执行顺序：备份、移除、
    标记已废弃**"` 这类引号内的清单切碎，导致节点变成碎片、且残留 ** 标记。
    """
    out = []
    buf = ''
    depth = 0
    for ch in s:
        if ch in OPEN:
            depth += 1
        elif ch in CLOSE:
            depth = max(0, depth - 1)
        if depth == 0 and ch in '\u3001\uff0c;\uff1b:\uff1a':
            if buf.strip():
                out.append(buf.strip())
            buf = ''
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return out


def clean_markup(s):
    """去掉 Markdown 粗体/斜体标记与残留星号。"""
    s = re.sub(r'\*\*+', '', s)
    s = re.sub(r'(?<![\w])\*([^*\n]{1,40})\*', r'\1', s)
    return s.strip()


POSWORDS = (r'(?:右侧|左侧|上方|下方|顶部|底部|中间|右支|左支|横轴|纵轴|内层|外层|'
            r'上层|下层|前段|后段|上半|下半|左列|右列|左栏|右栏|灰色带|上方轴|下方轴|'
            r'上轴|下轴|两轴|框内|框外|每条|每行|每列|每个)')
ACTWORDS = (r'(?:画出|列出|标出|标注|注明|单列|单画|放置|写上|填入|加一条|画一条|'
            r'画一个|画两|画三|画四|画五|并画|并标|并列出|并注明|标出并|注明并标出|'
            r'用对比框展示|展示|插入|插一张|插一条|旁注|标注并|画出并|'
            r'标|画|列|注|指|记)')

POS_RE = re.compile(POSWORDS)
# 单独出现即无意义的关系/序位词（作为独立节点时剔除）
JUNK = re.compile(r'^(?:指|指向|连到|连下|对应|并|与|和|旁|旁注|记|标记|备注|说明|'
                   r'其中|等|如|即|即|至|及|以|由|从|到|对|在|的|了|是)$')
ACT_RE = re.compile(ACTWORDS)


def strip_directive(s):
    """把一个分句里的作图指令剥掉，返回剩余实体短语（可能为空）。

    v2 的教训：只剥"前缀位置词"不够 —— 动作词常在句中（如"灰色带标出\"指标重写窗口\""），
    引号还需整体剥掉。此版：
      1) 去 Markdown 粗体；
      2) 剥引号内容（保留引号内实体作为独立短语）；
      3) 删位置词与动作词（ Anywhere ），再清前后缀；
      4) 剥掉"xxx为yyy"的前半。
    """
    s = clean_markup(s.strip())
    if not s:
        return ''

    # 引号内的内容单独抽出来（它是实体，不是指令）
    inner = []
    def _grab(m):
        inner.append(m.group(1))
        return ' '
    s2 = re.sub(r'[\u300c\u201c\u2018\"]([^\u300d\u201d\u2019\"]{2,})[\u300d\u201d\u2019\"]',
                _grab, s)

    # 抽完引号后，剩下的裸文本剥指令
    t = s2
    t = POS_RE.sub(' ', t)
    t = ACT_RE.sub(' ', t)
    t = re.sub(r'[（(][^）)]{0,40}[）)]', ' ', t)
    t = re.sub(r'[\u300d\u201d\u2019\"]', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' \uff0c\u3001.\u3002\uff1b\uff1a')

    # "xxx为yyy" → yyy
    m = re.match(r'^.{0,14}?(?:为|是)(.{3,})$', t)
    if m:
        t = m.group(1)

    outs = []
    for piece in [t] + inner:
        piece = POS_RE.sub(' ', piece)
        piece = ACT_RE.sub(' ', piece)
        piece = re.sub(r'\s+', ' ', piece).strip(' \uff0c\u3001.\u3002\uff1b\uff1a\uff08\uff09')
        if not piece or len(piece) < 2:
            continue
        # 纯符号/纯序号剔除
        if re.match(r'^[\W\d_]+$', piece):
            continue
        outs.append(piece)
    if not outs:
        return ''
    return ' / '.join(outs)


def split_units_keep_phrase(s):
    """分句但保留 'A指向B' 这类关系短语。"""
    return split_units(s)


def norm_node(s):
    """节点归一化：统一空白、去多余空格、去掉关系分隔符两侧空白。"""
    s = re.sub(r'\s+', ' ', s.strip())
    s = re.sub(r'\s*(==|→|/|×|\+)\s*', r' \1 ', s)
    s = re.sub(r'\s+', ' ', s).strip(' 、，。；;')
    return s


def add_node(nodes, x):
    """加入节点并做子串级去重（保留更长的表述）。"""
    x = norm_node(x)
    if not x or len(x) < 2:
        return
    for k, y in enumerate(nodes):
        if x == y:
            return
        if x in y and len(x) < len(y):
            return
        if y in x and len(x) > len(y):
            nodes[k] = x
            return
    nodes.append(x)


def entities(els, detail):
    """从图元清单与详情中提取实体节点与位置注释。

    节点优先级：清单条目里剥出的实体 > 引号内实体 > 详情里的实体。
    """
    nodes = []
    notes = []
    for e in els:
        e = clean_markup(e)
        for unit in split_units(e):
            raw = unit
            # 先把引号内实体抓出来（它们往往就是节点本体）
            inner = re.findall(r'[\u300c\u201c\u2018\"]([^\u300d\u201d\u2019\"]{2,})[\u300d\u201d\u2019\"]',
                               raw)
            for ie in inner:
                ie = clean_markup(ie)
                ie = POS_RE.sub(' ', ie)
                ie = re.sub(r'\s+', ' ', ie).strip()
                ie = re.sub(r'^(?:旁注|旁|标注|注明)\s*', '', ie).strip()
                if ie and len(ie) >= 2 and not JUNK.match(ie):
                    add_node(nodes, ie)
            clean = strip_directive(raw)
            if not clean:
                continue
            if len(clean) > 30:
                notes.append(clean)
                continue
            # 去掉纯关系/序位词，以及以关系词开头的碎片
            pieces = [p for p in re.split(r'\s*/\s*', clean) if p.strip()]
            pieces = [p for p in pieces if not JUNK.match(p.strip())]
            pieces = [re.sub(r'^(?:指|连到|连下|对应|并|与|和)\s*', '', p).strip()
                      for p in pieces]
            pieces = [p for p in pieces if p and not JUNK.match(p)]
            for p in pieces:
                if p:
                    add_node(nodes, p)
    return nodes, notes


def caption_of(desc, nodes):
    """caption 取 desc 中相对节点有增量的部分；无增量返回空。"""
    d = desc or ''
    if not d:
        return ''
    units = []
    for u in split_units_keep_phrase(d):
        c = strip_directive(u)
        if c and len(c) >= 4:
            units.append(c)
    keep = []
    for u in units:
        # 与任一节点高度重叠则视为无增量
        if any(u[:6] and u[:6] in n for n in nodes):
            continue
        if any(n and n[:6] in u for n in nodes):
            continue
        keep.append(u)
    return '；'.join(keep)


def pick_layout(num, detail, els):
    t = (detail or '') + ' ' + ' '.join(els)
    if '横轴' in t or '纵轴' in t or '矩阵' in t or '分布图' in t:
        return 'matrix'
    if '对比' in t or ('左' in t and '右' in t) or ' vs ' in t.lower():
        return 'compare'
    if '→' in t or re.search(r'\b步\s*\d', t) or '流水线' in t or '链路' in t:
        return 'flow'
    if re.search(r'第[一二三四五六七八九十]', t) and ('阶段' in t or '期' in t):
        return 'stage'
    if '层' in t or '区' in t:
        return 'layer'
    if '上' in t and '下' in t:
        return 'band'
    return 'card'


def width_of(s, size):
    w = 0.0
    for ch in s:
        w += (size * CHARW) if ord(ch) > 0x2E80 else (size * 0.55)
    return w


def wrap_by_px(s, maxpx, size):
    lines, cur, w = [], '', 0.0
    for ch in s:
        cw = size * CHARW if ord(ch) > 0x2E80 else size * 0.55
        if w + cw > maxpx and cur:
            lines.append(cur)
            cur, w = ch, cw
        else:
            cur += ch
            w += cw
    if cur:
        lines.append(cur)
    return lines or ['']


def draw_notes(fig, notes, y):
    if not notes:
        return y
    for nt in notes:
        ls = wrap_by_px(nt, INNER - 24, 11)
        box_h = len(ls) * 15 + 12
        fig.rect(PAD, y, INNER, box_h, fill=GOLD_SOFT, stroke=GOLD, sw=1.0, rx=4,
                 dash="5 3")
        for k, ln in enumerate(ls):
            fig.t(PAD + 12, y + 16 + k * 15, ln, size=11, color=GOLD)
        y += box_h + 8
    return y


def draw_caption(fig, cap, y):
    """caption：无硬上限，按内容自动增高。"""
    if not cap:
        return y
    ls = wrap_by_px(cap, INNER, 11.5)
    for k, ln in enumerate(ls):
        fig.t(W / 2, y + k * 16, ln, size=11.5, color=MUTE, anchor="middle")
    return y + len(ls) * 16 + 6


def title_block(fig, title):
    tsize = 13.5
    ls = wrap_by_px(title, INNER - 90, tsize)
    n = len(ls)
    bar_h = 14 + n * (tsize + 4) + 8
    fig.rect(0, 0, W, bar_h, fill=PAPER2, stroke="none", sw=0)
    for i, ln in enumerate(ls):
        fig.t(PAD, 22 + i * (tsize + 4), ln, size=tsize, color=INK, weight=700)
    fig.t(W - PAD, 22, "图 %s" % fig.num, size=11.5, color=MUTE, anchor="end")
    return bar_h + 10


def draw_flow(fig, nodes, notes, cap, y0):
    n = len(nodes)
    per_row = 4 if n > 4 else n
    rows = (n + per_row - 1) // per_row
    gapx, gapy = 26, 50
    cw = min(150, (INNER - (per_row - 1) * gapx) / per_row)
    ch = 76
    for r in range(rows):
        row = nodes[r * per_row:(r + 1) * per_row]
        cnt = len(row)
        total = cnt * cw + (cnt - 1) * gapx
        x = PAD + max(0, (INNER - total) / 2)
        y = y0 + r * (ch + gapy)
        for i, nd in enumerate(row):
            bx = x + i * (cw + gapx)
            fig.rect(bx, y, cw, ch, fill=PAPER, stroke=RULE, sw=1.2, rx=5)
            ls = wrap_by_px(nd, cw - 16, 12.5)
            start = y + ch / 2 - (len(ls) - 1) * 8 + 4
            for k, ln in enumerate(ls):
                fig.t(bx + cw / 2, start + k * 16, ln, size=12.5, color=INK,
                      anchor="middle")
            if i < cnt - 1:
                fig.arrow_h(bx + cw + 4, bx + cw + gapx - 4, y + ch / 2, color=ACCENT)
        if r < rows - 1:
            nx = PAD + max(0, (INNER - (per_row * cw + (per_row - 1) * gapx)) / 2)
            fig.arrow_v(nx + cw / 2, y + ch + 4, y + ch + gapy - 4, color=ACCENT)
    bottom = y0 + rows * (ch + gapy) - gapy + 16
    bottom = draw_notes(fig, notes, bottom)
    bottom = draw_caption(fig, cap, bottom)
    fig.h = int(bottom + 12)


def draw_layer(fig, nodes, notes, cap, y0):
    rows, cur = [], []
    for nd in nodes:
        if len(nd) <= 12 and cur and len(cur) >= 4:
            rows.append(cur)
            cur = []
        cur.append(nd)
    if cur:
        rows.append(cur)
    rows = rows[:5]
    rh, gap = 62, 18
    y = y0
    for i, row in enumerate(rows):
        fig.rect(PAD, y, INNER, rh, fill=PAPER2 if i % 2 == 0 else PAPER,
                 stroke=RULE, sw=1.2, rx=5)
        fig.t(PAD + 16, y + rh / 2 + 4, "L%d" % (len(rows) - i), size=12,
              color=ACCENT, anchor="middle", weight=700)
        x = PAD + 38
        avail = INNER - 38 - 10
        cw = min(190, (avail - len(row) * 8) / max(1, len(row)))
        for nd in row:
            ls = wrap_by_px(nd, cw - 8, 12)
            start = y + rh / 2 - (len(ls) - 1) * 8 + 4
            for k, ln in enumerate(ls):
                fig.t(x + cw / 2, start + k * 15, ln, size=12, color=INK,
                      anchor="middle")
            x += cw + 8
        y += rh + gap
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 12)


def draw_compare(fig, nodes, notes, cap, y0):
    half = (len(nodes) + 1) // 2
    left, right = nodes[:half], nodes[half:]
    y = y0
    ch = 62
    colw = (INNER - 26) / 2
    for a, b in zip(left + [None] * len(right), right + [None] * len(left)):
        fig.rect(PAD, y, colw, ch - 14, fill=PAPER, stroke=RULE, sw=1.2, rx=5)
        fig.rect(PAD + colw + 26, y, colw, ch - 14, fill=PAPER, stroke=RULE, sw=1.2, rx=5)
        for cx, txt in ((PAD + colw / 2, a), (PAD + colw + 26 + colw / 2, b)):
            if not txt:
                continue
            ls = wrap_by_px(txt, colw - 16, 12.5)
            start = y + (ch - 14) / 2 - (len(ls) - 1) * 7 + 4
            for k, ln in enumerate(ls):
                fig.t(cx, start + k * 14, ln, size=12.5, color=INK, anchor="middle")
        y += ch
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 12)


def draw_matrix(fig, nodes, notes, cap, y0):
    x0, y0m = 108, y0 + 4
    w, h = INNER - 78, 236
    fig.rect(x0, y0m, w, h, fill=PAPER, stroke=RULE, sw=1.2, rx=5)
    cols = min(4, max(2, (len(nodes) + 1) // 2))
    rows = max(1, (len(nodes) + cols - 1) // cols)
    cw, chh = w / cols, h / rows
    for r in range(rows):
        cnt_here = len(nodes[r * cols:(r + 1) * cols])
        for c in range(cnt_here):
            i = r * cols + c
            fill = ACCENT_SOFT if (r + c) % 2 == 0 else GOLD_SOFT
            fig.rect(x0 + c * cw + 3, y0m + r * chh + 3, cw - 6, chh - 6,
                     fill=fill, stroke=RULE, sw=0.9, rx=3)
            ls = wrap_by_px(nodes[i], cw - 14, 11.5)
            start = y0m + r * chh + chh / 2 - (len(ls) - 1) * 7 + 4
            for k, ln in enumerate(ls):
                fig.t(x0 + c * cw + cw / 2, start + k * 13, ln, size=11.5,
                      color=INK, anchor="middle")
    fig.t(x0 - 12, y0m + h / 2, "纵轴", size=11.5, color=MUTE, anchor="middle")
    fig.t(x0 + w / 2, y0m + h + 20, "横轴", size=11.5, color=MUTE, anchor="middle")
    y = y0m + h + 34
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 14)


def draw_stage(fig, nodes, notes, cap, y0):
    cnt = min(6, len(nodes))
    cw = min(150, (INNER - (cnt - 1) * 14) / cnt)
    x = PAD
    y = y0 + 8
    for i in range(cnt):
        fig.rect(x, y, cw, 84, fill=PAPER2 if i % 2 == 0 else PAPER,
                 stroke=RULE, sw=1.2, rx=5)
        fig.t(x + cw / 2, y + 24, "阶段 %d" % (i + 1), size=11.5, color=ACCENT,
              anchor="middle", weight=700)
        ls = wrap_by_px(nodes[i], cw - 14, 12)
        start = y + 46 - (len(ls) - 1) * 7 + 4
        for k, ln in enumerate(ls):
            fig.t(x + cw / 2, start + k * 14, ln, size=12, color=INK, anchor="middle")
        if i < cnt - 1:
            fig.arrow_h(x + cw + 2, x + cw + 12, y + 42, color=ACCENT)
        x += cw + 14
    y += 104
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 14)


def draw_band(fig, nodes, notes, cap, y0):
    half = max(1, len(nodes) // 2)
    groups = [nodes[:half], nodes[half:]]
    y = y0
    for i, g in enumerate(groups):
        if not g:
            continue
        fig.rect(PAD, y, INNER, 76, fill=PAPER2 if i == 0 else PAPER, stroke=RULE,
                 sw=1.2, rx=5)
        fig.t(PAD + 16, y + 38 + 4, "上" if i == 0 else "下", size=12.5,
              color=ACCENT, anchor="middle", weight=700)
        x = PAD + 40
        avail = INNER - 40 - 10
        cw = min(180, (avail - len(g) * 8) / max(1, len(g)))
        for nd in g:
            ls = wrap_by_px(nd, cw - 8, 12)
            start = y + 38 - (len(ls) - 1) * 7 + 4
            for k, ln in enumerate(ls):
                fig.t(x + cw / 2, start + k * 14, ln, size=12, color=INK,
                      anchor="middle")
            x += cw + 8
        y += 76 + 24
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 14)


def draw_card(fig, nodes, notes, cap, y0):
    cols = 3 if len(nodes) >= 3 else len(nodes)
    need = 0
    for nd in nodes:
        ls = wrap_by_px(nd, 170, 12.5)
        need = max(need, max(width_of(l, 12.5) for l in ls))
    cw = max(120, min(200, need + 22))
    if cw * cols + (cols - 1) * 14 > INNER:
        cw = (INNER - (cols - 1) * 14) / cols
    ch = 74
    y = y0
    for i in range(0, len(nodes), cols):
        row = nodes[i:i + cols]
        for j, nd in enumerate(row):
            x = PAD + j * (cw + 14)
            fig.rect(x, y, cw, ch, fill=PAPER, stroke=RULE, sw=1.2, rx=5)
            ls = wrap_by_px(nd, cw - 14, 12.5)
            start = y + ch / 2 - (len(ls) - 1) * 8 + 4
            for k, ln in enumerate(ls):
                fig.t(x + cw / 2, start + k * 15, ln, size=12.5, color=INK,
                      anchor="middle")
        y += ch + 14
    y = draw_notes(fig, notes, y)
    y = draw_caption(fig, cap, y)
    fig.h = int(y + 12)


DRAW = {
    'flow': draw_flow, 'layer': draw_layer, 'compare': draw_compare,
    'matrix': draw_matrix, 'stage': draw_stage, 'band': draw_band, 'card': draw_card,
}


def main():
    idx = json.load(open(IDX, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.dirname(TODO), exist_ok=True)
    only = set(sys.argv[1:])
    stats = {}
    made = []
    manual = []
    for item in idx:
        num, title = item[0], item[1]
        detail = item[2] if len(item) > 2 else ""
        els = item[3] if len(item) > 3 else []
        if only and num not in only:
            continue
        nodes, notes = entities(els, detail)
        if len(nodes) < 2:
            # 规则 2：诚实降级 —— 没有实体数据支撑的图不生成实图
            p = os.path.join(OUT, num + ".html")
            if os.path.exists(p):
                os.remove(p)
            manual.append({
                "num": num, "title": title,
                "why": "图元清单里只有作图指令，没有可画的实体（剥离后节点 %d 个）" % len(nodes),
                "need": "需人工绘制：补足该图的实际数据/结构后再出图",
                "raw_els": els,
            })
            continue
        cap = caption_of(detail, nodes)
        layout = pick_layout(num, detail, els)
        fig = Fig(num, title, w=W, h=400)
        top = title_block(fig, title)
        DRAW[layout](fig, nodes, notes, cap, top)
        save(fig, OUT)
        stats[layout] = stats.get(layout, 0) + 1
        made.append(num)
    json.dump({"manual": manual, "count": len(manual)}, open(TODO, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("已生成实图 %d 张；需人工绘制 %d 张（清单见 %s）" % (len(made), len(manual), TODO))
    print("版式分布:", stats)
    if manual:
        print("需人工:", " ".join(m["num"] for m in manual))


if __name__ == '__main__':
    main()
