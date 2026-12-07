#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示渲染（HTML + CSS 结构，不生成 SVG 文件）

一张图 = 一段带语义 class 的 HTML 结构 + 一份 CSS。
好处：
  - HTML / EPUB / PDF 三端同一套代码，EPUB 虽不执行 JS 也能正确显示；
  - 文字由浏览器排版，不会出现 SVG 里手工定位导致的裁切/重叠；
  - 图的结构（层、列、节点、箭头、注释）用 class 表达，可被审阅与微调。

版式：
  flow     流程：节点 + 箭头
  layer    分层：多层带
  compare  对照：左右两栏
  matrix   矩阵：网格
  stage    阶段：横向时序
  band     层级带：上下两条
  card     兜底：卡片网格
"""
import html as H


def esc(s):
    return H.escape(s, quote=True)


def _nodes_html(items, cls='fg-node'):
    return ''.join('<div class="%s">%s</div>' % (cls, esc(i)) for i in items)


def _render_flow(spec):
    nodes = spec['nodes']
    out = []
    per = 4 if len(nodes) > 4 else len(nodes)
    for i in range(0, len(nodes), per):
        row = nodes[i:i + per]
        cells = []
        for j, nd in enumerate(row):
            if j:
                cells.append('<span class="fg-arrow" aria-hidden="true">→</span>')
            cells.append('<div class="fg-node">%s</div>' % esc(nd))
        out.append('<div class="fg-row">%s</div>' % ''.join(cells))
    return '<div class="fg-canvas fg-flow">%s</div>' % ''.join(out)


def _render_layer(spec):
    nodes = spec['nodes']
    rows, cur = [], []
    short = [nd for nd in nodes if len(nd) <= 12]
    # ★ 恰好 4 个短实体时排成 2x2：能表达"两组各两个"的并列结构
    #   （如"两大区 / 两级发布通路"），且不影响其他任何图
    if len(nodes) == 4 and len(short) == 4:
        rows.append(nodes[:2])
        rows.append(nodes[2:])
    else:
        for nd in nodes:
            if len(nd) <= 12 and cur and len(cur) >= 4:
                rows.append(cur)
                cur = []
            cur.append(nd)
        if cur:
            rows.append(cur)
    rows = rows[:5]
    out = []
    for i, row in enumerate(rows):
        out.append('<div class="fg-layer"><span class="fg-layer-tag">L%d</span>'
                   '<div class="fg-layer-items">%s</div></div>'
                   % (len(rows) - i, _nodes_html(row, 'fg-chip')))
    return '<div class="fg-canvas fg-layered">%s</div>' % ''.join(out)


def _render_compare(spec):
    """对照图：左右两栏成对排列。

    节点数为奇数时，最后多出的那个**单独占一整行**（横跨两栏），
    不留下空格子 —— 空格子会被读者误读为"这一项是空的"。
    """
    nodes = spec['nodes']
    half = (len(nodes) + 1) // 2
    left, right = nodes[:half], nodes[half:]
    rows = []
    for i in range(max(len(left), len(right))):
        a = left[i] if i < len(left) else None
        b = right[i] if i < len(right) else None
        if a and b:
            rows.append('<div class="fg-cmp-row">'
                        '<div class="fg-cmp-cell">%s</div>'
                        '<div class="fg-cmp-cell">%s</div></div>' % (esc(a), esc(b)))
        elif a:
            rows.append('<div class="fg-cmp-row fg-cmp-full">'
                        '<div class="fg-cmp-cell">%s</div></div>' % esc(a))
        elif b:
            rows.append('<div class="fg-cmp-row fg-cmp-full">'
                        '<div class="fg-cmp-cell">%s</div></div>' % esc(b))
    return '<div class="fg-canvas fg-compare">%s</div>' % ''.join(rows)


def _render_matrix(spec):
    nodes = spec['nodes']
    cols = min(4, max(2, (len(nodes) + 1) // 2))
    rows = max(1, (len(nodes) + cols - 1) // cols)
    cells = []
    for i, nd in enumerate(nodes):
        cells.append('<div class="fg-cell fg-cell-alt">%s</div>' % esc(nd))
    # 补齐到整数格，避免半行空
    while len(cells) % cols:
        cells.append('<div class="fg-cell fg-cell-empty"></div>')
    body = ''.join(cells)
    return ('<div class="fg-canvas fg-matrix">'
            '<div class="fg-axis-y">纵轴</div>'
            '<div class="fg-grid" style="--fg-cols:%d">%s</div>'
            '<div class="fg-axis-x">横轴</div></div>') % (cols, body)


def _render_stage(spec):
    nodes = spec['nodes'][:6]
    cells = []
    for i, nd in enumerate(nodes):
        if i:
            cells.append('<span class="fg-arrow" aria-hidden="true">→</span>')
        cells.append('<div class="fg-stage-cell"><span class="fg-stage-tag">阶段 %d</span>'
                     '<div class="fg-node">%s</div></div>' % (i + 1, esc(nd)))
    return '<div class="fg-canvas fg-stage">%s</div>' % ''.join(cells)


def _render_band(spec):
    nodes = spec['nodes']
    half = max(1, len(nodes) // 2)
    groups = [nodes[:half], nodes[half:]]
    out = []
    for i, g in enumerate(groups):
        if not g:
            continue
        out.append('<div class="fg-band fg-band-%s">'
                   '<span class="fg-band-tag">%s</span>'
                   '<div class="fg-band-items">%s</div></div>'
                   % ('up' if i == 0 else 'down', '上' if i == 0 else '下',
                      _nodes_html(g, 'fg-chip')))
    return '<div class="fg-canvas fg-banded">%s</div>' % ''.join(out)


def _render_card(spec):
    nodes = spec['nodes']
    return ('<div class="fg-canvas fg-cards">%s</div>'
            % ''.join('<div class="fg-card">%s</div>' % esc(n) for n in nodes))


RENDER = {
    'flow': _render_flow,
    'layer': _render_layer,
    'compare': _render_compare,
    'matrix': _render_matrix,
    'stage': _render_stage,
    'band': _render_band,
    'card': _render_card,
}


def render_figure(spec):
    """返回图示的 HTML 结构（不含 <figure> 外壳与标题）。"""
    if not spec.get('ok'):
        return ''
    fn = RENDER.get(spec['layout'], _render_card)
    parts = [fn(spec)]
    if spec['notes']:
        parts.append('<div class="fg-notes">%s</div>'
                     % ''.join('<div class="fg-note">%s</div>' % esc(n)
                               for n in spec['notes']))
    if spec['caption']:
        parts.append('<div class="fg-caption">%s</div>' % esc(spec['caption']))
    return ''.join(parts)


# ---------------------------------------------------------------- CSS
FIG_CSS = r"""
/* ---------- 图示（HTML+CSS 结构，无外部图片） ---------- */
figure.fig{margin:1.5em 0 1.7em;page-break-inside:avoid;break-inside:avoid}
.fig-stage{background:#fbfaf6;border:1.5px dashed var(--rule);border-radius:4px;
  padding:20px 24px 18px;position:relative;text-align:left}
.fig-no{font-family:var(--sans);font-size:12px;letter-spacing:.16em;color:var(--accent);
  margin-bottom:6px;font-weight:600}
.fig-name{font-family:var(--sans);font-size:15.5px;font-weight:700;color:var(--ink);
  line-height:1.6;margin-bottom:4px}
.fig-detail{font-size:13.5px;color:var(--ink-soft);line-height:1.8;margin-bottom:12px;
  overflow-wrap:anywhere;word-break:break-all;line-break:strict}
.fig-pending{display:inline-block;font-family:var(--sans);font-size:11.5px;color:var(--ink-mute);
  border:1px solid var(--rule);border-radius:2px;padding:2px 9px;letter-spacing:.08em;margin-bottom:12px}
.fig-stage-drawn{background:#fff;border:1.2px solid var(--rule);border-style:solid;
  padding:14px 16px 12px}
.fig-stage-drawn .fig-name{margin-bottom:10px}
.fig-els{margin:0;padding-left:1.5em;font-family:var(--sans);font-size:13px;line-height:1.85;color:var(--ink-soft)}
.fig-els li{margin:.18em 0}
.fig-els li::marker{color:var(--accent);font-weight:700}
figcaption{font-family:var(--sans);font-size:12.5px;color:var(--ink-mute);text-align:center;
  margin-top:9px;letter-spacing:.02em}

/* 图示画布 */
.fg-canvas{font-family:var(--sans);margin:2px 0 4px}
.fg-node,.fg-card,.fg-chip,.fg-cell,.fg-stage-cell{
  border:1px solid var(--rule);background:#fff;border-radius:4px;
  font-size:12.8px;line-height:1.55;color:var(--ink);
  padding:8px 10px;text-align:center;word-break:break-word;overflow-wrap:anywhere}
.fg-node{flex:1 1 0;min-width:0}
.fg-arrow{flex:0 0 auto;color:var(--accent);font-weight:700;font-size:15px;
  align-self:center;padding:0 2px;line-height:1}
.fg-row{display:flex;align-items:stretch;gap:6px;margin-bottom:10px;flex-wrap:nowrap}
.fg-row:last-child{margin-bottom:0}
.fg-canvas.fg-flow .fg-row{flex-wrap:wrap}
.fg-canvas.fg-flow .fg-row .fg-node{flex:1 1 150px}

/* 分层 */
.fg-layer{display:flex;align-items:center;gap:10px;border:1px solid var(--rule);
  background:#fbfaf6;border-radius:4px;padding:8px 10px;margin-bottom:8px}
.fg-layer:last-child{margin-bottom:0}
.fg-layer-tag{flex:0 0 auto;font-size:11.5px;font-weight:700;color:var(--accent);
  letter-spacing:.06em}
.fg-layer-items{display:flex;gap:8px;flex:1 1 auto;flex-wrap:wrap}
.fg-layer-items .fg-chip{flex:0 1 auto;padding:6px 10px;font-size:12.3px}

/* 对照 */
.fg-cmp-row{display:flex;gap:12px;margin-bottom:8px}
.fg-cmp-row:last-child{margin-bottom:0}
.fg-cmp-cell{flex:1 1 0;min-width:0;border:1px solid var(--rule);background:#fff;
  border-radius:4px;padding:8px 10px;font-size:12.8px;line-height:1.55;text-align:center;
  word-break:break-word;overflow-wrap:anywhere;min-height:2.4em}
.fg-cmp-cell:empty{background:transparent;border-style:dashed}
.fg-cmp-row.fg-cmp-full .fg-cmp-cell{flex:1 1 100%}

/* 矩阵 */
.fg-matrix{display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto 1fr auto;
  gap:6px;align-items:stretch}
.fg-axis-y{grid-column:1;grid-row:2;display:flex;align-items:center;justify-content:center;
  font-size:11px;color:var(--ink-mute);letter-spacing:.06em;white-space:nowrap}
.fg-axis-x{grid-column:2;grid-row:3;text-align:center;font-size:11px;color:var(--ink-mute);
  letter-spacing:.06em;padding-top:2px}
.fg-grid{grid-column:2;grid-row:2;display:grid;grid-template-columns:repeat(var(--fg-cols,3),1fr);
  gap:6px;border:1px solid var(--rule);border-radius:4px;padding:6px;background:#fbfaf6}
.fg-cell{font-size:12.2px;padding:7px 8px}
.fg-cell-alt{background:var(--accent-soft);border-color:#e4d3cc}
.fg-cell-empty{background:transparent;border-style:dashed}

/* 阶段 */
.fg-stage{display:flex;align-items:stretch;gap:6px;flex-wrap:wrap}
.fg-stage-cell{flex:1 1 130px;display:flex;flex-direction:column;gap:6px;align-items:center;
  padding:8px}
.fg-stage-tag{font-size:11.5px;font-weight:700;color:var(--accent);letter-spacing:.06em}
.fg-stage-cell .fg-node{border:none;padding:0;background:transparent;width:100%}

/* 层级带 */
.fg-band{display:flex;align-items:center;gap:10px;border:1px solid var(--rule);
  border-radius:4px;padding:8px 10px;margin-bottom:8px}
.fg-band:last-child{margin-bottom:0}
.fg-band-up{background:var(--accent-soft)}
.fg-band-down{background:#fbfaf6}
.fg-band-tag{flex:0 0 auto;font-size:11.5px;font-weight:700;color:var(--accent);letter-spacing:.06em}
.fg-band-items{display:flex;gap:8px;flex:1 1 auto;flex-wrap:wrap}
.fg-band-items .fg-chip{flex:0 1 auto;padding:6px 10px;font-size:12.3px}

/* 卡片网格 */
.fg-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}
.fg-card{padding:9px 10px}

/* 注释条与 caption */
.fg-notes{margin-top:8px}
.fg-note{border:1px dashed var(--gold);background:var(--gold-soft);border-radius:3px;
  padding:5px 9px;font-size:11.5px;line-height:1.6;color:#6b4c10;margin-bottom:5px}
.fg-note:last-child{margin-bottom:0}
.fg-caption{margin-top:7px;font-size:11.8px;line-height:1.7;color:var(--ink-mute);text-align:center}


/* ---------- 表格型图示（Markdown 表格 -> CSS 结构图） ---------- */
/* ★ 表格型图示：Markdown 表格 -> CSS 结构图（出版产物零 table 标签） */
.fg-tcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:8px}
.fg-tcards--2{grid-template-columns:repeat(2,minmax(0,1fr))}
.fg-tcard{border:1px solid var(--rule);border-radius:4px;background:#fff;padding:9px 11px;
  position:relative}
.fg-tcard-h{font-weight:700;font-size:13.2px;color:var(--accent);margin-bottom:6px;line-height:1.55}
.fg-tfield{margin-bottom:5px}
.fg-tfield:last-child{margin-bottom:0}
.fg-tfield-k,.fg-tfield-h{font-size:11.4px;color:var(--ink-mute);letter-spacing:.05em;margin-bottom:2px}
.fg-tfield-h{font-weight:700}
.fg-tval{font-size:12.4px;line-height:1.72;color:var(--ink)}
.fg-tlist .fg-tcard{padding:7px 11px}
.fg-tcmp{border:1px solid var(--rule);border-radius:4px;background:#fff;padding:9px 11px}
.fg-tcmp-head{display:flex;gap:12px;margin-bottom:8px;border-bottom:1px solid var(--rule);padding-bottom:6px}
.fg-tcmp-head .fg-tfield-h{flex:1 1 0;border-left:2px solid var(--accent-soft);
  padding-left:9px}
.fg-tcmp-row{display:flex;gap:12px;margin-bottom:8px}
.fg-tcmp-row:last-child{margin-bottom:0}
.fg-tcmp-cell{flex:1 1 0;min-width:0;border-left:2px solid var(--accent-soft);padding-left:9px}
.fg-tmatrix{display:grid;grid-template-columns:var(--fg-tm-cols-css,
  repeat(var(--fg-tm-cols,3),minmax(0,1fr)));gap:5px}
.fg-tm-row,.fg-tm-h{display:contents}
.fg-tm-cell{border:1px solid var(--rule);background:#fff;padding:6px 8px;font-size:12px;line-height:1.65}
.fg-tm-top{background:var(--accent-soft);border-color:#e4d3cc;font-weight:700;font-size:11.8px}
.fg-tm-rowh{background:#f7f5f1;font-weight:700}

.fg-tflow-band{display:flex;align-items:stretch;gap:10px;border:1px solid var(--rule);
  border-radius:4px;background:#fff;padding:8px 11px;margin-bottom:8px}
.fg-tflow-band:last-child{margin-bottom:0}
.fg-tflow-tag{flex:0 0 auto;font-size:12px;font-weight:700;color:var(--accent);
  letter-spacing:.06em;padding-top:2px;min-width:2.6em}
.fg-tflow-items{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));
  gap:16px;flex:1 1 auto}
.fg-tflow-items .fg-tcard{background:#fbfaf6}

.fig-drawn{background:#fbfaf6}

/* ---------- 顺序表达：步号 · 连接件 · 分流骨架 ---------- */
/* 卡之间的顺序连接件：把"标题说的五步"变成"画面看得见的五步" */
.fg-tflow-items .fg-tcard + .fg-tcard::before{content:"\2192";position:absolute;
  left:-15px;top:50%;transform:translateY(-50%);color:var(--accent);font-size:13px;
  font-weight:700;line-height:1}
/* 带与带之间的流转箭头 */
.fg-tflow-arrow{text-align:center;color:var(--accent);font-size:14px;line-height:1;
  margin:1px 0 7px;letter-spacing:.1em}
/* 分流带：一条主干线分出两条路径 */
.fg-tflow-band--split .fg-tflow-items{position:relative}
.fg-tflow-band--split .fg-tflow-items::before{content:"";position:absolute;left:-9px;top:-8px;
  bottom:50%;width:2px;background:var(--accent-soft)}
.fg-tflow-band--split .fg-tflow-items::after{content:"";position:absolute;left:-9px;top:50%;
  width:16px;height:2px;background:var(--accent-soft)}
/* 单字段卡：标题与说明同行，消除大片空白 */
.fg-tcard--inline{display:flex;align-items:baseline;gap:10px}
.fg-tcard--inline .fg-tcard-h{flex:0 0 auto;margin-bottom:0}
.fg-tcard--inline .fg-tfield{flex:1 1 auto;margin-bottom:0;display:flex;align-items:baseline;gap:6px}
.fg-tcard--inline .fg-tfield-k{flex:0 0 auto;margin-bottom:0}
/* 步号 */
.fg-tstep{font-weight:700;color:var(--accent);margin-right:3px}


/* ---------- 顺序的第三条表达：竖轴（spine） ----------
   同行的 → 连接件在换行时失效，所以给顺序带加一条竖轴，
   步号挂在轴上、卡片挂在轴右——无论网格怎么换行，顺序都读得出来。 */
.fg-tflow-band--seq{position:relative;padding-left:26px}
.fg-tflow-band--seq::before{content:"";position:absolute;left:11px;top:12px;bottom:12px;
  width:2px;background:var(--accent-soft)}
.fg-tflow-band--seq .fg-tcard .fg-tstep{position:absolute;left:-24px;top:9px;
  width:22px;height:22px;line-height:20px;text-align:center;border-radius:50%;
  background:#fff;border:2px solid var(--accent);font-size:12px}
.fg-tflow-band--seq .fg-tflow-items{grid-template-columns:repeat(auto-fit,minmax(145px,1fr))}
.fg-tflow-band--seq .fg-tcard{min-width:0}
.fg-tflow-band--seq .fg-tval{overflow-wrap:anywhere}

"""
