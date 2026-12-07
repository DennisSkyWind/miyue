import re
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""表格型图示（HTML + CSS 结构图，正文与出版产物都不再出现 <table>）

背景：全书正文里还有 145 个 Markdown 表格、5 个 ASCII 层级树。
作者要求「所有 md 格式表格或层级图都改为 CSS / HTML 绘制的图」——
出版产物里不能再有规整的线框表格，要变成真正可视化的信息图。

本模块只做**版式选择与 HTML 生成**，不碰 Markdown 解析（那在 build_book.py）。

四种版式（按表格形状自动选择）：
  list     单列                → 条目卡片流
  compare  两列                → 左右对照栏（保持行对齐）
  cards    三列以上、行数不多  → 卡片矩阵：每行一张卡片，首列做卡片标题
  matrix   三列以上、行数很多  → 网格矩阵：首列做行标题，首行做列标题
  flow     首列有重复值（分段）  → 分组流程：首列做阶段标签，同段归入一条带

约定：传入的单元格内容**已由调用方完成 Markdown 行内渲染**，本模块只负责排版。
"""

LIST, COMPARE, CARDS, MATRIX, FLOW = 'list', 'compare', 'cards', 'matrix', 'flow'


def pick_layout(ncol, nrow):
    """按表格形状自动选版式（只看维度）。"""
    if ncol <= 1:
        return LIST
    if ncol == 2:
        return COMPARE
    return CARDS if nrow <= 8 else MATRIX


def pick_layout_for(cols, rows):
    """按表格形状 + 首列分组信号选版式。

    首列出现重复值（如"段=产生/评审/构建…"）说明这是**分段流程**而非矩阵，
    按 flow 渲染比矩阵可读得多。
    """
    ncol = len(cols) if cols else (max(len(r) for r in rows) if rows else 0)
    nrow = len(rows)
    if ncol <= 1:
        return LIST
    if ncol == 2:
        return COMPARE
    if ncol >= 3 and rows:
        keys = [(r[0] if r else '') for r in rows]
        uniq = []
        for k in keys:
            if k not in uniq:
                uniq.append(k)
        if len(uniq) < len(keys) and len(uniq) <= 8:
            return FLOW
    return CARDS if nrow <= 8 else MATRIX


def _esc(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def render_table_fig(cols, rows, kind=None):
    """cols: [列标题 html...]；rows: [[单元格 html...], ...]

    返回 .fg-canvas 内的 HTML（不含 figure 外壳）。
    """
    ncol = len(cols) if cols else (max(len(r) for r in rows) if rows else 0)
    nrow = len(rows)
    if kind is None:
        kind = pick_layout_for(cols, rows)

    if kind == LIST:
        parts = []
        for r in rows:
            v = r[0] if r else ''
            parts.append('<div class="fg-tcard"><div class="fg-tval">%s</div></div>' % v)
        return '<div class="fg-canvas fg-tcards fg-tlist">%s</div>' % ''.join(parts)

    if kind == COMPARE:
        # 两列 = "项目 → 取值" 的对照：列头只出现一次，行内不再重复列名
        body = []
        for r in rows:
            cells = []
            for ci in range(ncol):
                v = r[ci] if ci < len(r) else ''
                cls = 'fg-tval fg-tcmp-k' if ci == 0 else 'fg-tval'
                cells.append('<div class="fg-tcmp-cell"><div class="%s">%s</div></div>'
                             % (cls, v))
            body.append('<div class="fg-tcmp-row">%s</div>' % ''.join(cells))
        head = ''
        if cols:
            head = ('<div class="fg-tcmp-head">%s</div>'
                    % ''.join('<div class="fg-tfield-h">%s</div>' % c for c in cols))
        return '<div class="fg-canvas fg-tcmp">%s%s</div>' % (head, ''.join(body))

    if kind == CARDS:
        cards = []
        for r in rows:
            title = r[0] if r else ''
            fields = []
            for ci in range(1, ncol):
                v = r[ci] if ci < len(r) else ''
                k = cols[ci] if ci < len(cols) else ''
                fields.append('<div class="fg-tfield">'
                              '<div class="fg-tfield-k">%s</div>'
                              '<div class="fg-tval">%s</div></div>' % (k, v))
            cards.append('<div class="fg-tcard">'
                         '<div class="fg-tcard-h">%s</div>%s</div>'
                         % (title, ''.join(fields)))
        # ★ 4 张卡时用 2×2：3 列会排成 3+1，第 4 张成孤儿卡
        extra = ' fg-tcards--2' if len(cards) == 4 else ''
        return '<div class="fg-canvas fg-tcards%s">%s</div>' % (extra, ''.join(cards))

    if kind == FLOW:
        order, groups = [], []
        for r in rows:
            k = r[0] if r else ''
            if k not in order:
                order.append(k)
                groups.append((k, []))
            groups[order.index(k)][1].append(r)
        bands = []
        step = 0
        CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
        for k, rs in groups:
            items = []
            for r in rs:
                step += 1
                head = r[1] if len(r) > 1 else ''
                fields = []
                for ci in range(2, ncol):
                    v = r[ci] if ci < len(r) else ''
                    fk = cols[ci] if ci < len(cols) else ''
                    fields.append('<div class="fg-tfield">'
                                  '<div class="fg-tfield-k">%s</div>'
                                  '<div class="fg-tval">%s</div></div>' % (fk, v))
                # ★ 单字段卡（只有一行说明）→ 标题与说明同行，消除大片空白
                inline = ' fg-tcard--inline' if len(fields) == 1 else ''
                mark = ('<span class="fg-tstep">%s</span>'
                        % CIRC[step - 1]) if step <= len(CIRC) else ''
                items.append('<div class="fg-tcard%s">'
                             '<div class="fg-tcard-h">%s%s</div>%s</div>'
                             % (inline, mark, head, ''.join(fields)))
            # ★ 带内多于一张卡：加竖轴（顺序可读）+ 分流骨架
            split = ' fg-tflow-band--split' if len(items) > 1 else ''
            # ★ 所有带都挂轴，步号位置统一（单卡带也保持一致）
            seq = ' fg-tflow-band--seq'
            bands.append('<div class="fg-tflow-band%s%s">'
                         '<span class="fg-tflow-tag">%s</span>'
                         '<div class="fg-tflow-items">%s</div></div>'
                         % (split, seq, k, ''.join(items)))
        # ★ 带与带之间加流转箭头，把并列关系改成流转关系
        out = []
        for i, b in enumerate(bands):
            if i:
                out.append('<div class="fg-tflow-arrow">\u2193</div>')
            out.append(b)
        return '<div class="fg-canvas fg-tflow">%s</div>' % ''.join(out)

    # MATRIX
    grid = []
    if cols:
        grid.append('<div class="fg-tm-h">%s</div>' % ''.join(
            '<div class="fg-tm-cell fg-tm-top">%s</div>' % c for c in cols))
    for r in rows:
        cells = []
        for ci in range(ncol):
            v = r[ci] if ci < len(r) else ''
            cls = 'fg-tm-cell fg-tm-rowh' if ci == 0 else 'fg-tm-cell'
            cells.append('<div class="%s">%s</div>' % (cls, v))
        grid.append('<div class="fg-tm-row">%s</div>' % ''.join(cells))
    # ★ 注意：自定义属性的值里含空格，属性值必须整体包在一对引号内。
    #   早先写成 'style="--fg-tm-cols:%d"' 再拼接，会让引号提前闭合，
    #   后半段变成无效属性 → 列宽模板整条失效。
    cols_css = '--fg-tm-cols:%d' % ncol
    # ★ 列宽按内容长度分配：等分会讓"序号列"空 90%、长说明列反而最窄
    weights = []
    for ci in range(ncol):
        vals = [re.sub(r'<[^>]+>', '', rows[r][ci])
                for r in range(len(rows)) if ci < len(rows[r])]
        avg = (sum(len(v) for v in vals) / len(vals)) if vals else 1.0
        weights.append(max(avg, 4.0))
    if ncol >= 2 and weights[0] <= 5.0:
        rest = weights[1:]
        tot = sum(rest) or 1.0
        parts = ['52px'] + ['minmax(110px,%.2ffr)' % (w / tot * 3.0) for w in rest]
    else:
        tot = sum(weights) or 1.0
        parts = ['minmax(80px,%.2ffr)' % (w / tot * 3.0) for w in weights]
    cols_css += ';--fg-tm-cols-css:%s' % ' '.join(parts)
    return ('<div class="fg-canvas fg-tmatrix" style="%s">%s</div>'
            % (cols_css, ''.join(grid)))
