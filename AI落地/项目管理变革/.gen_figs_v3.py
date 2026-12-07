#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全书 61 张图示 SVG 生成器（按 图版_视觉规范_v1.0.md）
版式：时间轴 / 分层 / 对照 / 流程 / 矩阵 / 闭环
节点文字全部来自正文图题，不新增事实。输出：
  图版/fig_XX-XX.svg        单张矢量图
  图版_全书示意图_v3.html    图版浏览页（内嵌 SVG，按章分组）
"""
import re, os, glob, html, json

BASE = "miyue/AI落地/项目管理变革/"
BODY = BASE + "正文/"
OUT = BASE + "图版/"
os.makedirs(OUT, exist_ok=True)

W, H = 900, 520
C = {
    "main": "#667eea", "main_bg": "#eef1fd", "main_bd": "#c7d0f5", "main_tx": "#3a4a9a",
    "red": "#f44336", "red_bg": "#ffebee", "red_bd": "#ef9a9a", "red_tx": "#c62828",
    "green": "#4caf50", "green_bg": "#e8f5e9", "green_bd": "#a5d6a7", "green_tx": "#2e7d32",
    "orange": "#ff9800", "orange_bg": "#fff3e0", "orange_bd": "#ffcc80", "orange_tx": "#bd3f00",
    "gray": "#9e9e9e", "gray_bg": "#f5f5f5", "gray_bd": "#e0e0e0", "gray_tx": "#6d6d6d",
    "text": "#333333", "sub": "#666666", "line": "#d0d5dd",
}
POS = ["上层", "中层", "下层", "上轨", "下轨", "基建轨", "需求轨", "左侧", "右侧", "左端", "右端",
       "上方", "下方", "中间", "底部", "顶部", "左栏", "右栏", "上面", "下面", "横向", "纵向",
       "第一行", "第二行", "前段", "中段", "后段"]
# 修复：原 POS1 会把"下层系统""上层智能体"里的"下/上"误当方位分隔符，
# 导致节点首字被吞（16-4 丢"下"字）。加负向断言：方位词后若紧接其他文字则不视为分隔符。
POS1 = re.compile(r"(?<![一-鿿A-Za-z0-9])([上下左右])(?=[层轨侧方部栏端行块])(?![一-鿿A-Za-z0-9])")
FIGRE = re.compile(r"图\s*([0-9]+)-([0-9]+)：(.+?)(?:（后续统一用 HTML/CSS 绘制）)?\s*$")


def esc(s):
    return html.escape(s, quote=False)


# 禁则：这些字符前面不允许断行（否则中文词被从中间切开，如"是否属/于运营"）
# 双字词表：词首字不允许出现在行首（避免"平台能/力清单""字段""前缀"被拆）
_NOUN_WORDS = (
    "能力 项目 人力 系统 字段 前缀 汇总 平台 清单 资源 人员 规则 指标 数据 说明 说明书 培训 评估 结论 阶段 "
    "责任 权限 需求 场景 价值 成本 周期 进度 问题 风险 类型 级别 结果 方式 条件 位置 渠道 机制 路径 要素 "
    "冲突 检测 沉淀 复用 演进 部署 配置 链条 闭环 迭代 之间 三条 两条 日期 完成率 上线数 门槛型 增益型 "
    "不 适用 定义 发布 检查 验收 计划 实际 预期 角色 任务 时间 数量 质量 效率 收益 智能体 助手 规则库 "
    "知识库 数据库 汇总层 项目组 业务方 技术侧 管理层 使用者 开发者 建设层 操作层 应用层 两条 "
    "中间层 得住 报告 记住 之外 其中 之后 之前 以后 以上 以下 以内 以外 一个 一些 不能 不要 需要 可以 应该 "
    "归纳 汇总 沉淀 复用 迭代 收敛 展开 关联 对齐 校准 复现 归因 追溯 拆分 组合 抽取 替换 过滤 "
    "痕迹 执行 技术 回写 断点 出现 载体 流程 环节 层次 边界 口径 状态 顺序 内容 对象 单位 数量 比例 "
    "触发 反馈 循环 闭环 开放 收敛 起点 终点 关键 核心 通用 专用 整体 局部 主次 先后 左右 上下 内置 外挂 "
    "来源 去向 归属 责任 角色 岗位 层级 分类 编码 版本 期限 频率 阈值 区间 误差 精度 效果 效率 收益 成本 "
).split()
PRE_NOBREAK = set(w[0] for w in _NOUN_WORDS)
WORD_SET = set(_NOUN_WORDS)   # 双字词全集：用于"跨断点成词"判定
WORD_TAILS = set(w[-1] for w in _NOUN_WORDS)   # 词尾字：下行首字是词尾时也回退（如"智能|体"）
# 行首禁则：标点不能出现在行首
NO_LINE_START = set("，。、；：？！）】》」』%,.;:?!)]}\"\u201c\u201d\u300c\u300d")


def _w(ch):
    return 1 if ord(ch) > 0x2E80 else 0.55


def wrap(text, width=16):
    """按显示宽度换行（CJK 算 1，ASCII 算 0.55）
    修复合并逻辑：
      · 连续 ASCII（数字/英文/连字符，如 10-11、PMO、vibe coding）视为整体，不拆断
      · 中文优先在词边界断（用 PRE_NOBREAK 前置禁则回退）
      · 标点不落行首
    """
    text = (text or "").strip()
    if not text:
        return [""]
    # token 化：ASCII 串（含内部 . - _ / +）为一个 token，CJK 逐字，空白单独
    tokens = re.findall(r"[A-Za-z0-9]+(?:[.\-_/+][A-Za-z0-9]+)*|\s+|.", text)
    lines, cur, w = [], "", 0
    for tok in tokens:
        if tok.isspace():
            if cur:
                cur += " "; w += 0.55
            continue
        tw = sum(_w(c) for c in tok)
        if cur and w + tw > width:
            lines.append(cur.rstrip()); cur, w = tok, tw
        else:
            cur += tok; w += tw
    if cur.strip():
        lines.append(cur.rstrip())
    if not lines:
        return [""]
    # 禁则回退：下一行首字属于"不可断"集合 → 拉回上一行
    # 判据合并为一个反复循环：词首字不得落行首 / 跨断点不得成词 / 下行首字不得是词尾
    # （合并后每拉回一个字都会重新判定，避免"人力|资源"这类二次断点）
    for i in range(len(lines) - 1):
        moved = True
        while moved and lines[i + 1] and lines[i]:
            moved = False
            head = lines[i + 1][0]
            if (head in PRE_NOBREAK
                    or (lines[i][-1] + head) in WORD_SET
                    or head in WORD_TAILS) and sum(_w(c) for c in lines[i]) < width + 1.5:
                lines[i] += head
                lines[i + 1] = lines[i + 1][1:]
                moved = True
                if not lines[i + 1]:
                    break
    # 标点不落行首
    for i in range(len(lines) - 1):
        while lines[i + 1] and lines[i + 1][0] in NO_LINE_START:
            lines[i] += lines[i + 1][0]
            lines[i + 1] = lines[i + 1][1:]
            if not lines[i + 1]:
                break
    return [l for l in lines if l != ""] or [""]


def text_width(text, size):
    return sum((size if ord(c) > 0x2E80 else size * 0.55) for c in text)


def box(svg, x, y, w, h, lines, fill, bd, tx, size=13, r=6, bold=False):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{bd}" stroke-width="1"/>')
    n = len(lines)
    lh = size + 4
    y0 = y + h / 2 - (n - 1) * lh / 2 + size * 0.35
    for i, ln in enumerate(lines):
        wgt = ' font-weight="700"' if bold else ''
        svg.append(f'<text x="{x + w / 2}" y="{y0 + i * lh}" font-size="{size}" fill="{tx}" text-anchor="middle"{wgt} '
                   f'font-family="PingFang SC,Microsoft YaHei,sans-serif">{esc(ln)}</text>')


def arrow(svg, x1, y1, x2, y2, color=C["main"]):
    svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6" marker-end="url(#ah)"/>')


def extract(caption):
    m = re.search(r"[（(](.+)[）)]\s*$", caption)
    if m:
        return m.group(1)
    parts = re.findall(r"[（(]([^）)]*)[）)]", caption)
    if parts:
        return "；".join(parts)
    return caption


def split_by_pos(text):
    hits = []
    for p in POS:
        for m in re.finditer(re.escape(p), text):
            hits.append((m.start(), p))
    for m in POS1.finditer(text):
        hits.append((m.start(), m.group(1)))
    hits.sort()
    cleaned = []
    for s, p in hits:
        if cleaned and s < cleaned[-1][0] + len(cleaned[-1][1]):
            continue
        cleaned.append((s, p))
    if not cleaned:
        return [(None, text)]
    out = []
    if cleaned[0][0] > 0:
        out.append((None, text[: cleaned[0][0]]))
    for i, (s, p) in enumerate(cleaned):
        e = cleaned[i + 1][0] if i + 1 < len(cleaned) else len(text)
        out.append((p, text[s + len(p): e]))
    return out


def nodes_of(content):
    content = content.strip(" ：:，,、；;。")
    # 引号/括号内的分隔符不切分（修复引号被吞、枚举被炸开）
    prot = []

    def _prot(m):
        prot.append(m.group(0))
        return "\uE000%d\uE001" % (len(prot) - 1)

    content = re.sub(r"[\"\u201c\u201d\u300c\u300d\u300e\u300f]([^\"\u201c\u201d\u300c\u300d\u300e\u300f]*)"
                      r"[\"\u201c\u201d\u300c\u300d\u300e\u300f]", _prot, content)
    raw = re.split(r"[；;]|[/／]|→|->", content)
    # P0-3：先提取括号注释再 strip（修复右括号被吃）
    # P0-4："A：B" 就地拆成两个节点（原实现 append 到末尾导致顺序错乱）
    expanded = []
    for r in raw:
        r = r.strip()
        if not r:
            continue
        note = ""
        mm = re.search(r"[（(](.+?)[）)]\s*$", r)
        if mm:
            note = mm.group(1).strip()
            r = r[: mm.start()].strip()
        if "：" in r and r.index("：") < 12:
            head, r2 = r.split("：", 1)
            head = head.strip(" ：:，,、；;。")
            r2 = r2.strip(" ：:，,、；;。")
            if head:
                expanded.append((head, note))
            if r2:
                expanded.append((r2, note))
        else:
            r = r.strip(" ：:，,、；;。")
            if r:
                expanded.append((r, note))
    nodes = []
    for r, note in expanded:
        parts = [p.strip(" ：:，,、；;。") for p in
                 re.split(r"[·・]|(?<=[一-鿿A-Za-z0-9])、", r)]
        parts = [p for p in parts if p]
        if len(parts) > 1:
            for p in parts:
                nodes.append((p, note))
        else:
            nodes.append((r, note))
    out = [(n, note) for n, note in nodes if n]
    res = []

    def _un(m):
        return prot[int(m.group(1))]

    for n, note in out:
        n = re.sub("\uE000(\\d+)\uE001", _un, n)
        note = re.sub("\uE000(\\d+)\uE001", _un, note)
        res.append((n, note))
    return res


def classify(caption, rows):
    c = caption
    if re.search(r"20\d\d", c) or any(k in c for k in ["时间轴", "时间线", "时间重叠", "条带", "条重叠", "迁移路径", "演进"]):
        return "timeline"
    if any(k in c for k in ["矩阵", "映射"]):
        return "matrix"
    if any(k in c for k in ["闭环", "循环", "回路", "环：", "螺旋"]):
        return "cycle"
    if any(k in c for k in ["对照", "对比", "两类失败", "结果对照", "两种失败", "错位", "两种范式"]):
        return "compare"
    if any(k in c for k in ["分层", "层级", "三层", "四层", "双层", "双轨", "阶梯", "交叠", "要素域", "分布"]):
        return "layer"
    if any(k in c for k in ["形态", "双轨", "并列", "三问"]):
        return "flow"
    return "flow"


def build_rows(caption):
    body = extract(caption)
    rows = []
    for pos, content in split_by_pos(body):
        ns = nodes_of(content)
        if ns:
            rows.append((pos, ns))
    return rows


def svg_header():
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="PingFang SC,Microsoft YaHei,sans-serif">',
            '<defs><marker id="ah" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">'
            f'<path d="M0,0 L9,4.5 L0,9 z" fill="{C["main"]}"/></marker>'
            f'<marker id="ahr" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">'
            f'<path d="M0,0 L9,4.5 L0,9 z" fill="{C["red"]}"/></marker></defs>',
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>']


def render(caption, kind, rows, num=None):
    svg = svg_header()
    # 图题（15px 粗体，居中）与图注（≤30字，底部）—— 规范要求，原渲染器缺失
    title = re.sub(r"[（(].*$", "", caption).strip()
    svg.append(f'<text x="{W/2}" y="26" font-size="15" font-weight="700" fill="{C["main_tx"]}" text-anchor="middle">{esc(title)}</text>')
    note_m = re.search(r"[（(](.+)[）)]\s*$", caption)   # 取最外层括号
    if note_m:
        note = note_m.group(1).strip()
    else:
        # 无括号说明时（P1-9）：标题取前 22 字，其余作图注
        note = caption.strip()
        if len(note) > 22:
            note = note[22:].strip(" ：:，,、；;。")
        else:
            note = ""
    if note:
        cap = (f"图 {num}　" if num else "") + note
        nlines = wrap(cap, 44)[:2]        # P0-2：不再硬截 30 字，改为自动换行最多 2 行
        y0 = H - 30 + (2 - len(nlines)) * 12
        for j, ln in enumerate(nlines):
            svg.append(f'<text x="{W/2}" y="{y0 + j*15}" font-size="11.5" fill="{C["sub"]}" text-anchor="middle">{esc(ln)}</text>')
    if not rows:
        svg.append(f'<text x="{W/2}" y="{H/2}" font-size="16" fill="{C["sub"]}" text-anchor="middle">（图题未给出结构，待作者补充）</text>')
        svg.append("</svg>")
        return "\n".join(svg)

    if kind == "timeline":
        band = None
        if "条带" in caption:
            band = True
        y = H / 2
        svg.append(f'<line x1="70" y1="{y}" x2="{W-70}" y2="{y}" stroke="{C["main"]}" stroke-width="2.5"/>')
        if band and len(rows) >= 2:
            # 条带段（最后一段）不作为时间点，单独画成底部横贯条带
            items = [n for _, ns in rows[:-1] for n, _ in ns]
        else:
            items = [n for _, ns in rows for n, _ in ns]
        items = items or [r[0] or "" for r in rows]
        n = len(items)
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
                svg.append(f'<text x="{tx}" y="{ty + (j+1)*16}" font-size="13" fill="{C["text"]}" text-anchor="{anchor}">{esc(ln)}</text>')
        if band:
            # 底部横贯的治理条带（图题含"条带"时）
            # 条带文本 = 图题中最后一个冒号之后的内容
            btxt = ""
            mm = re.search(r"[（(](.+)[）)]\s*$", caption)
            if mm:
                btxt = mm.group(1)
            if "：" in btxt:
                btxt = btxt.split("：")[-1]
            btxt = btxt.strip(" ）)】；;。 ") or "治理条带"
            bx, by, bw, bh = 90, H - 96, W - 180, 52
            svg.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{C["orange_bg"]}" stroke="{C["orange_bd"]}" stroke-width="1.5"/>')
            bl = wrap(btxt, 30)[:3]
            y0 = by + bh/2 - (len(bl)-1)*9 + 5
            for j, ln in enumerate(bl):
                svg.append(f'<text x="{bx+bw/2}" y="{y0 + j*18}" font-size="13" fill="{C["orange_tx"]}" text-anchor="middle">{esc(ln)}</text>')
    elif kind == "compare":
        left = [n for p, ns in rows if p in ("左侧", "左", "左栏", "上", None) for n, _ in ns]
        right = [n for p, ns in rows if p in ("右侧", "右", "右栏", "下", "中间") for n, _ in ns]
        if not left or not right:
            alln = [n for _, ns in rows for n, _ in ns]
            if not right and len(alln) >= 2:
                # 图题未写"左/右" → 按数量对半分，避免右栏空白导致语义反色
                k = (len(alln) + 1) // 2
                left, right = alln[:k], alln[k:]
            else:
                left = alln
                right = []
        for ci, (col, items, tone) in enumerate([(left, left, "red"), (right, right, "green")]):
            pass
        # 左=旧/错（红），右=新/对（绿）
        if ("左" in caption and "右" in caption):
            pairs = [(left, "red", "旧 / 错"), (right, "green", "新 / 对")]
        else:
            # 图题未标明左右 → 不擅自判定新旧，改用中性配色（蓝/灰），避免误导
            pairs = [(left, "main", "对照 ①"), (right, "gray", "对照 ②")]
        colw = (W - 120) / 2
        for ci, (items, tone, title) in enumerate(pairs):
            x0 = 50 + ci * (colw + 20)
            svg.append(f'<text x="{x0 + colw/2}" y="46" font-size="14" font-weight="700" fill="{C[tone+"_tx"]}" text-anchor="middle">{title}</text>')
            y = 70
            for it in items:
                lines = wrap(it, 14)
                h = 22 + (len(lines) - 1) * 16
                box(svg, x0, y, colw, h, lines[:3], C[tone + "_bg"], C[tone + "_bd"], C[tone + "_tx"], 13)
                y += h + 12
                if y > H - 40:
                    break
    elif kind == "layer":
        y = 40
        prev_span = None   # 上一层的框范围 (x0, x1, bottom)
        for i, (pos, ns) in enumerate(rows):
            label = pos or ""
            if label:
                svg.append(f'<text x="52" y="{y + 26}" font-size="13" font-weight="700" fill="{C["main_tx"]}">{esc(label)}</text>')
            x = 130 if label else 60
            x0, x1, maxh = x, x, 34
            for n, _ in ns:
                lines = wrap(n, 13)
                w = min(max(text_width(n, 13) + 24, 80), 200)
                hh = 44 if len(lines) > 1 else 34
                box(svg, x, y, w, hh, lines[:2], C["main_bg"], C["main_bd"], C["main_tx"], 13)
                x += w + 14
                x1 = x - 14
                maxh = max(maxh, hh)
                if x > W - 120:
                    break
            if prev_span is not None:
                # 层间箭头：从上行第一个框的底边中点连到本行第一个框的顶边中点
                px0, px1, pbot = prev_span
                cx = px0 + 40
                arrow(svg, cx, pbot + 4, cx, y - 4, C["main"])
            prev_span = (x0, x1, y + maxh)
            y += 74
            if y > H - 40:
                break
    elif kind == "matrix":
        cells = [[n for n, _ in ns] for _, ns in rows]
        cols = max(len(c) for c in cells)
        cw = (W - 160) / cols
        rh = min(56, (H - 110) / max(len(cells), 1))
        # 列过多（格宽 < 120）时矩阵已不可读 → 退化为 flow（避免文字溢出邻格）
        if cw < 120:
            items = [n for _, ns in rows for n, _ in ns]
            x, y = 56, 110
            per = 3
            for i, it in enumerate(items):
                lines = wrap(it, 11)
                w = 220
                hh = 30 + (len(lines) - 1) * 16
                box(svg, x, y, w, hh, lines[:3], C["main_bg"], C["main_bd"], C["main_tx"], 12.5)
                if i < len(items) - 1 and (i + 1) % per != 0:
                    arrow(svg, x + w + 2, y + 25, x + w + 20, y + 25)
                x += w + 26
                if (i + 1) % per == 0 and i < len(items) - 1:
                    x = 56; y += 100
        else:
            for ri, row in enumerate(cells):
                y = 70 + ri * rh
                svg.append(f'<text x="70" y="{y + rh/2 + 5}" font-size="13" font-weight="700" fill="{C["main_tx"]}" text-anchor="end">{esc(rows[ri][0] or "")}</text>')
                for ci in range(cols):
                    x = 80 + ci * cw
                    val = row[ci] if ci < len(row) else ""
                    lines = wrap(val, 8) if val else []
                    fs = 12 if len(lines) <= 2 else (10 if len(lines) <= 4 else 9)
                    box(svg, x, y + 4, cw - 8, rh - 8, lines[:4], C["main_bg"], C["main_bd"], C["main_tx"], fs)
    elif kind == "cycle":
        cx, cy, r = W / 2, H / 2 + 10, 150
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["main_bd"]}" stroke-width="2" stroke-dasharray="6 5"/>')
        items = [n for _, ns in rows for n, _ in ns]
        n = len(items)
        import math
        for i, it in enumerate(items):
            ang = -math.pi / 2 + i * 2 * math.pi / max(n, 1)
            x = cx + r * math.cos(ang); y = cy + r * math.sin(ang)
            lines = wrap(it, 8)
            svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="8" fill="{C["main"]}"/>')
            svg.append(f'<text x="{x:.0f}" y="{y + (22 if math.cos(ang) > 0 else -14):.0f}" font-size="12.5" fill="{C["text"]}" text-anchor="middle">{esc(lines[0])}</text>')
            for j, ln in enumerate(lines[1:3]):
                svg.append(f'<text x="{x:.0f}" y="{y + (22 if math.cos(ang) > 0 else -14) + (j+1)*15:.0f}" font-size="12.5" fill="{C["text"]}" text-anchor="middle">{esc(ln)}</text>')
        svg.append(f'<text x="{cx}" y="{cy + 4}" font-size="13" fill="{C["sub"]}" text-anchor="middle">闭环</text>')
    else:  # flow
        items = [n for _, ns in rows for n, _ in ns]
        if not items:
            items = [r[0] or "" for r in rows]
        per = 4
        x, y = 56, 110
        row_last = None   # 当前行最后一个框的 (x, y, w, h)
        for i, it in enumerate(items):
            lines = wrap(it, 11)
            w = 176
            h = 30 + (len(lines) - 1) * 16
            box(svg, x, y, w, h, lines[:3], C["main_bg"], C["main_bd"], C["main_tx"], 12.5)
            row_last = (x, y, w, h)
            x += w + 26
            row_end = ((i + 1) % per == 0) or (i == len(items) - 1)
            if i < len(items) - 1 and not row_end:
                # 箭头画在"本框右边缘 → 下一框左边缘前 4px"（原坐标伸进下一框内部被盖住）
                arrow(svg, x - 26, y + 25, x - 4, y + 25)   # 起点=本框右缘，终点=下框左缘前4px
            if row_end and i < len(items) - 1:
                # 行尾 → 折线向下再向右，指向下一行行首（消除悬空箭头与孤立节点）
                lx, ly, lw, lh = row_last
                right = lx + lw
                bot = ly + lh
                nx, ny = 56, ly + 100
                svg.append(f'<path d="M {right} {bot-10} L {right} {bot+18} L {nx+8} {bot+18} L {nx+8} {ny+2}" '
                           f'fill="none" stroke="{C["main"]}" stroke-width="1.6" marker-end="url(#ah)"/>')
                x = 56
                y = ny
                if y > H - 90:
                    y = 110
    svg.append("</svg>")
    return "\n".join(svg)


def main():
    figs = []
    for f in sorted(glob.glob(BODY + "*.md")):
        fn = os.path.basename(f)
        if "_空壳旧文件" in fn:
            continue
        ch = fn.split("_")[0]
        for line in open(f, encoding="utf-8"):
            m = FIGRE.search(line.strip())
            if m:
                chn, no, cap = m.group(1), m.group(2), m.group(3)
                figs.append((f"{int(chn)}-{int(no)}", cap, ch))
    seen, uniq = set(), []
    for num, cap, ch in figs:
        if num in seen:
            continue
        seen.add(num); uniq.append((num, cap, ch))
    uniq.sort(key=lambda x: (int(x[0].split("-")[0]), int(x[0].split("-")[1])))

    cards = []
    for num, cap, ch in uniq:
        rows = build_rows(cap)
        kind = classify(cap, rows)
        svg = render(cap, kind, rows, num)
        path = OUT + f"fig_{num}.svg"
        open(path, "w", encoding="utf-8").write(svg)
        cards.append({"num": num, "cap": cap, "ch": ch, "kind": kind, "file": os.path.basename(path)})

    json.dump(cards, open(OUT + "_index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # HTML 图版
    css = """body{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f6f7f9;color:#222;margin:0;padding:28px}
h1{font-size:24px;margin:0 0 6px}.note{background:#fff8e1;border-left:4px solid #f0a500;padding:10px 14px;border-radius:6px;margin:14px 0 22px;font-size:14px;line-height:1.7}
h2{font-size:18px;margin:26px 0 10px;color:#333;border-left:4px solid #667eea;padding-left:9px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:18px}
.fig{background:#fff;border:1px solid #e3e6ea;border-radius:10px;padding:12px 14px;box-shadow:0 1px 3px rgba(0,0,0,.04)}
.fignum{font-size:13px;color:#667eea;font-weight:700}.figtitle{font-size:14px;font-weight:600;line-height:1.5;margin:4px 0 8px}
.figmeta{font-size:12px;color:#888;margin-top:6px;border-top:1px dashed #eee;padding-top:6px}
svg{width:100%;height:auto;display:block}"""
    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>全书图版 v3（正式制图稿）</title>',
           f"<style>{css}</style></head><body>",
           "<h1>《大模型时代的项目管理变革》全书图版 v3</h1>",
           f'<div class="note">共 <b>{len(cards)}</b> 张，按《图版_视觉规范_v1.0.md》统一色值与版式绘制。'
           '<b>节点文字全部来自正文图题，未新增任何事实</b>。配色约定：红＝旧/错，绿＝新/对，蓝＝结构，橙＝缺口。</div>']
    cur = None
    for c in cards:
        if c["ch"] != cur:
            cur = c["ch"]
            out.append(f"<h2>{esc(cur)}</h2><div class='grid'>")
        svg = open(OUT + c["file"], encoding="utf-8").read()
        out.append(f'<div class="fig"><div class="fignum">图 {c["num"]}</div>'
                   f'<div class="figtitle">{esc(c["cap"])}</div>{svg}'
                   f'<div class="figmeta">版式：{c["kind"]}　｜　SVG：图版/{c["file"]}</div></div>')
    out.append("</div></body></html>")
    open(BASE + "图版_全书示意图_v3.html", "w", encoding="utf-8").write("\n".join(out))
    print(f"生成 {len(cards)} 张 SVG + 图版_全书示意图_v3.html")


if __name__ == "__main__":
    main()
