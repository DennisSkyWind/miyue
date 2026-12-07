#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《AI原生企业应用架构与体系建设》Markdown → 出版级 HTML 转换器

设计原则（对齐写作规范）：
- 所有图示以 HTML+CSS 绘制，零外部图片依赖；
- 图示内容只依据正文图题生成，不虚构图中元素；
- 图示占位渲染为"图块"：编号 + 图题 + 从图题解析出的图元清单 + 待绘标记；
- 出版排版：中英文间距、直角引号、表格、页眉页脚样式。
"""
import re, html, os, glob, json, sys
import figcontent, fightml, figtables

ROOT = "/home/ubuntu/miyue/AI落地/新书/AI原生企业应用架构与体系建设"
SRC_DIR = os.path.join(ROOT, "正文")
OUT = os.path.join(ROOT, "AI原生企业应用架构与体系建设_出版版.html")

PUBLISH_MODE = True   # 出版版：隐藏作者工作稿痕迹（素材来源行等）

CJK_ALL = '\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff'


def esc(s):
    return html.escape(s, quote=False)


def cjk_spacing(s):
    s = re.sub(r'([' + CJK_ALL + r'])([A-Za-z0-9])', r'\1 \2', s)
    s = re.sub(r'([A-Za-z0-9])([' + CJK_ALL + r'])', r'\1 \2', s)
    return s


def normalize_quotes(s):
    out = []
    open_q = True
    for ch in s:
        if ch == '"':
            out.append('「' if open_q else '」')
            open_q = not open_q
        else:
            out.append(ch)
    s = ''.join(out)
    s = re.sub(r'\s*[\U0001F300-\U0001FAFF\u2B00-\u2BFF]\s*', ' ', s)
    return s


def post_space(t):
    parts = re.split(r'(<[^>]*>)', t)
    out = []
    for p in parts:
        if p.startswith('<'):
            out.append(p)
            continue
        if out and out[-1].startswith('</'):
            j = len(out) - 2
            if j >= 0 and re.search(r'[A-Za-z0-9]\s*$', out[j]):
                p = ' ' + p
        out.append(cjk_spacing(p))
    return ''.join(out)


def strip_provenance(s):
    """出版版：去掉行内溯源括注（访谈 R3-Q11 / 素材库 53 等）"""
    if not PUBLISH_MODE:
        return s
    s = re.sub(r'[（(]\s*(访谈|素材库)[^）)]*[）)]', '', s)
    s = re.sub(r'[（(]\s*(访谈|素材库)[^）)]*[，,、]\s*', '', s)
    s = re.sub(r'[（(]\s*(访谈|素材库)[^）)]*$', '', s)
    # 括号内含访谈编号 / 素材库号 / 灵感池号 / 访谈轮次号 → 整条去掉
    s = re.sub(r'[（(][^）)]*(?:R\d+-?Q\d+|素材库\s*\d+|灵感池\s*P-?\d+|作者访谈\s*A\d+)[^）)]*[）)]', '', s)
    # 括号内只有访谈编号
    s = re.sub(r'[（(]\s*R\d+-?Q\d+[^）)]*[）)]', '', s)
    # 裸编号（不带括号的）
    s = re.sub(r'作者访谈\s*A\d+(?:\s*/\s*A\d+)*', '作者访谈', s)
    # 句中裸编号 → 中性表述（保留语义，去掉内部编号）
    s = re.sub(r'素材库\s*\d+\s*号?', '这份材料', s)
    s = re.sub(r'R\d+-?Q\d+', '这段访谈', s)
    s = re.sub(r'灵感池\s*P-?\d+', '这条灵感', s)
    s = re.sub(r'访谈\s*A\d+(?:\s*/\s*A\d+)*', '访谈', s)
    s = re.sub(r'（作者访谈，\s*2026-\d\d-\d\d）', '（作者访谈）', s)
    s = re.sub(r'（\s*）', '', s)
    s = s.replace('（作者口述 2026-11-24）', '（作者口述）')
    s = s.replace('（作者口述 2026-11-24，', '（作者口述，')
    return s


def inline(s):
    s = normalize_quotes(s)
    s = strip_provenance(s)
    s = esc(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
    return post_space(s)


# ---------------- 图示 ----------------
FIG_RE = re.compile(r'^>\s*📊\s*图\s*([0-9A-Za-z\-]+)[：:]\s*(.+?)\s*$')

# 从图题解析图元：按 —— / → / / 拆分出并列结构
def parse_fig(title):
    """返回 (主标题, 结构说明, [图元...])——图元只从图题本身抽取，不虚构"""
    title = re.sub(r'（后续统一用\s*HTML/CSS\s*绘制）', '', title).strip()
    parts = re.split(r'\s*——\s*', title, maxsplit=1)
    main = parts[0].strip()
    detail = parts[1].strip() if len(parts) > 1 else ''

    els = []

    def add(x):
        x = x.strip(' ，,。.、 ')
        if not x:
            return
        if not (2 <= len(x) <= 30):
            return
        if re.match(r'^[\d\.、\s]+$', x):
            return
        if x not in els:
            els.append(x)

    # 1) 主标题括号内的并列项，如「（模型／知识／工具／运行时）」
    for m in re.finditer(r'（([^）]*)）', main):
        inner = m.group(1)
        if '／' in inner or '/' in inner:
            for piece in re.split(r'／|/', inner):
                add(piece)

    # 2) 结构说明：按 ，、 → / 切分
    #    ★ 括注内容必须保留 —— 括注正是实体明细的存放处
    #      （例：「五项状态检查（容器运行 / 同步一致 / 域名可达 / …）」）
    #      v2 曾在这一步把括注整段删掉，导致全库 72% 的图丢失明细。
    if detail:
        # 先把引号内的分隔符换成中点，避免引号内的逗号/顿号把词切断
        flat = re.sub(r'「([^」]*)」',
                      lambda m: '「' + m.group(1).replace('，', '·').replace('、', '·') + '」',
                      detail)
        flat = re.sub(r'"([^"]*)"',
                      lambda m: '「' + m.group(1).replace('，', '·').replace('、', '·') + '」',
                      flat)
        for c in re.split(r'[；;]', flat):
            c = c.strip()
            if not c:
                continue
            for piece in re.split(r'\s*→\s*|\s*/\s*|，|、|·', c):
                add(piece)

        # 2b) 括注内的实体明细单独收集（它们通常正是"图里该画的东西"）
        for m in re.finditer(r'[（(]([^）)]{2,})[）)]', detail):
            inner = m.group(1)
            for sub in re.split(r'\s*→\s*|\s*/\s*|，|、|·', inner):
                add(sub)

    return main, detail, els[:40]


FIG_COUNTER = {'n': 0}
FIG_INDEX = []


FIG_MANUAL = []          # 缺少实体数据、需人工补画的图


def render_fig(num, title):
    """图示渲染：用 HTML+CSS 结构（不依赖外部图片、不依赖 JS）。

    实体不足 2 个的图不画 —— 保留占位块并登记待办（诚实降级）。
    """
    main, detail, els = parse_fig(title)
    FIG_COUNTER['n'] += 1
    FIG_INDEX.append((num, main, detail, els))
    spec = figcontent.figure_spec(num, main, detail, els)
    body = fightml.render_figure(spec) if spec['ok'] else ''
    if body:
        return ('<figure class="fig fig-drawn">'
                '<div class="fig-stage fig-stage-drawn">'
                '<div class="fig-no">图 %s</div>'
                '<div class="fig-name">%s</div>'
                '%s'
                '</div>'
                '<figcaption>图 %s　%s</figcaption>'
                '</figure>') % (inline(num), inline(main), body, inline(num), inline(main))
    # 缺少实体数据：保留占位块 + 登记待办
    FIG_MANUAL.append({'num': num, 'title': main, 'why': spec.get('why', ''),
                       'raw_els': els})
    li = ''.join('<li>%s</li>' % inline(e) for e in els)
    els_html = ('<ol class="fig-els">%s</ol>' % li) if li else ''
    return ('<figure class="fig">'
            '<div class="fig-stage">'
            '<div class="fig-no">图 %s</div>'
            '<div class="fig-name">%s</div>'
            '<div class="fig-detail">%s</div>'
            '<div class="fig-pending">图示待绘 · 依据本页图元清单绘制</div>'
            '%s'
            '</div>'
            '<figcaption>图 %s　%s</figcaption>'
            '</figure>') % (inline(num), inline(main),
                            (inline(detail).replace(' / ', ' /<wbr>')) if detail else '',
                            els_html, inline(num), inline(main))


def _parse_md_table_block(text):
    """从一段文本里解析 Markdown 表格 -> (cols_html, rows_html)。

    单元格已完成行内 Markdown 渲染。返回 None 表示不是表格。
    """
    raw = []
    for ln in text.split('\n'):
        s = ln.strip()
        if s.startswith('|') and s.endswith('|') and len(s) > 2:
            raw.append(s)
    if len(raw) < 2:
        return None
    cells = [[c.strip() for c in r.strip('|').split('|')] for r in raw]
    cells = [c for c in cells
             if not all(re.match(r'^:?-{2,}:?$', x) for x in c)]
    if len(cells) < 2:
        return None
    head = [inline(c) for c in cells[0]]
    body = [[inline(c) for c in r] for r in cells[1:]]
    return head, body


def render_table_fig(num, title, tbl, numbered=True):
    """表格型图示：Markdown 表格 -> CSS 结构图（产物里不再出现 <table>）。"""
    cols, rows = tbl
    kind = figtables.pick_layout_for(cols, rows)
    body = figtables.render_table_fig(cols, rows, kind)
    if numbered:
        FIG_COUNTER['n'] += 1
        FIG_INDEX.append((num, title, '', []))
        head = ('<div class="fig-no">图 %s</div>'
                '<div class="fig-name">%s</div>' % (inline(num), inline(title)))
        cap = '<figcaption>图 %s　%s</figcaption>' % (inline(num), inline(title))
    else:
        head = '<div class="fig-name">%s</div>' % inline(title)
        cap = ''
    return ('<figure class="fig fig-drawn">'
            '<div class="fig-stage fig-stage-drawn">%s%s</div>'
            '%s</figure>' % (head, body, cap))


# ---------------- 块级解析 ----------------
def parse_md(md):
    """把 markdown 转成 html 片段"""
    lines = md.split('\n')
    out = []
    i = 0
    in_table = False
    while i < len(lines):
        l = lines[i]
        stripped = l.strip()

        # 图示（★ 占位后紧跟表格时，整块渲染成 CSS 表格图）
        m = FIG_RE.match(stripped)
        if m:
            j = i + 1
            tbl_lines = []
            while j < len(lines):
                s = lines[j].strip()
                if not s.startswith('>'):
                    break
                inner = s.lstrip('>').strip()
                if not inner:
                    j += 1
                    continue
                if inner.startswith('|'):
                    tbl_lines.append(inner)
                    j += 1
                    continue
                break
            if len(tbl_lines) >= 2:
                tbl = _parse_md_table_block('\n'.join(tbl_lines))
                if tbl:
                    out.append(render_table_fig(m.group(1), m.group(2), tbl))
                    i = j
                    continue
            out.append(render_fig(m.group(1), m.group(2)))
            i += 1
            continue

        # 表格
        if stripped.startswith('|') and stripped.endswith('|') and len(stripped) > 2:
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip())
                i += 1
            # 分隔行
            cells = [[c.strip() for c in r.strip('|').split('|')] for r in rows]
            cells = [c for c in cells if not all(re.match(r'^:?-{2,}:?$', x) for x in c)]
            if not cells:
                continue
            ncol = max(len(c) for c in cells)
            head = cells[0]
            body = cells[1:]
            th = ''.join('<th>%s</th>' % inline(c) for c in head)
            trs = []
            for r in body:
                tds = ''.join('<td>%s</td>' % inline(c if i < len(r) else '')
                               for i, c in enumerate(r))
                trs.append('<tr>%s</tr>' % tds)
            # ★ 不再输出 <table>：改渲染成 CSS 表格图（无编号兜底）
            out.append(render_table_fig('', '', ([inline(c) for c in head],
                                                 [[inline(c) for c in r] for r in body]),
                                         numbered=False))
            in_table = False
            continue

        # 分隔线
        if stripped == '---':
            out.append('<hr class="sep">')
            i += 1
            continue

        # 编行标记 <!--PART:第一编　范式-->
        mp = re.match(r'^<!--PART:(.+?)-->$', stripped)
        if mp:
            out.append('<div class="ch-part">%s</div>' % inline(mp.group(1)))
            i += 1
            continue

        # 围栏代码块（ASCII 图）
        if stripped.startswith('```'):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith('```'):
                buf.append(lines[i].rstrip())
                i += 1
            i += 1  # 跳过结束围栏
            out.append('<pre class="ascii">%s</pre>' % esc('\n'.join(buf)))
            continue

        # 标题
        if stripped.startswith('#'):
            lvl = len(stripped) - len(stripped.lstrip('#'))
            txt = stripped.lstrip('#').strip()
            if txt == '':
                i += 1
                continue
            if lvl == 1:
                out.append('<h1 class="ch">%s</h1>' % inline(txt))
            elif lvl == 2:
                out.append('<h2>%s</h2>' % inline(txt))
            elif lvl == 3:
                out.append('<h3>%s</h3>' % inline(txt))
            else:
                out.append('<h4>%s</h4>' % inline(txt))
            i += 1
            continue

        # 引用块
        if stripped.startswith('>'):
            buf = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                buf.append(re.sub(r'^\s*>\s?', '', lines[i]))
                i += 1
            body = '\n'.join(buf).strip()
            # 引用块内含图示
            mm = FIG_RE.match(body)
            if mm:
                out.append(render_fig(mm.group(1), mm.group(2)))
                continue
            # 整块就是金句
            km = re.match(r'^\*\*金句\*\*[：:]\s*(.+)$', body.strip(), re.S)
            if km:
                out.append('<div class="quote-line">%s</div>' % inline(km.group(1).strip()))
                continue
            paras = [p for p in body.split('\n\n') if p.strip()]
            inner = []
            for p in paras:
                pl = [x for x in p.split('\n') if x.strip()]
                if pl and all(re.match(r'^\s*[-*]\s+', x) for x in pl):
                    lis = ''.join('<li>%s</li>' % inline(re.sub(r'^\s*[-*]\s+', '', x)) for x in pl)
                    inner.append('<ul class="q-list">%s</ul>' % lis)
                else:
                    jtxt = ' '.join(pl)
                    km2 = re.match(r'^\*\*金句\*\*[：:]\s*(.+)$', jtxt.strip(), re.S)
                    if km2:
                        inner.append('<div class="quote-line">%s</div>' % inline(km2.group(1).strip()))
                    else:
                        inner.append('<p>%s</p>' % inline(jtxt))
            out.append('<blockquote class="quote">%s</blockquote>' % ''.join(inner))
            continue

        # 列表
        if re.match(r'^\s*[-*]\s+', l) or re.match(r'^\s*\d+\.\s+', l):
            ordered = bool(re.match(r'^\s*\d+\.\s+', l))
            items = []
            while i < len(lines):
                cur = lines[i]
                if ordered:
                    mm = re.match(r'^\s*\d+\.\s+(.*)$', cur)
                else:
                    mm = re.match(r'^\s*[-*]\s+(.*)$', cur)
                if not mm:
                    break
                items.append([mm.group(1).strip()])
                i += 1
                # 续行（缩进）
                while i < len(lines) and lines[i].strip() and not re.match(r'^\s*([-*]\s+|\d+\.\s+|#|\||>)', lines[i]):
                    items[-1].append(lines[i].strip())
                    i += 1
            tag = 'ol' if ordered else 'ul'
            lis = []
            for it in items:
                txt = ' '.join(it)
                sub = ''
                if re.search(r'\n\s{2,}[-*]\s+', txt):
                    pass
                lis.append('<li>%s</li>' % inline(txt))
            out.append('<%s class="lst">%s</%s>' % (tag, ''.join(lis), tag))
            continue

        # 空行
        if not stripped:
            i += 1
            continue

        # 段落
        buf = [l]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
                r'^\s*([-*]\s+|\d+\.\s+|#|\||>|---$)', lines[i]):
            buf.append(lines[i].strip())
            i += 1
        para = ' '.join(x.strip() for x in buf)
        # 出版版：隐藏素材来源等作者工作稿痕迹
        if PUBLISH_MODE and re.match(r'^\*\*(素材来源|素材出处|写作提示|内部备注)\*\*', para):
            continue
        # 金句
        if para.startswith('**金句**'):
            rest = para[len('**金句**'):].lstrip('：: ')
            out.append('<div class="quote-line">%s</div>' % inline(rest))
            continue
        out.append('<p>%s</p>' % inline(para))

    return '\n'.join(out)


# ---------------- 章节顺序 ----------------
ORDER = [
    ("引言_企业要建的不是一堆AI应用.md", "引言", None),
    ("第01章_起点_AI应用雨后春笋怎么管.md", "第 01 章", "第一编　起点"),
    ("第02章_框架_公司级AI原生应用架构长什么样.md", "第 02 章", "第二编　框架"),
    ("第03章_接入_存量系统怎么接进公司级框架.md", "第 03 章", "第二编　框架"),
    ("第04章_自建_业务部门自建AI原生应用.md", "第 04 章", "第二编　框架"),
    ("第05章_应用_注册发现与复用.md", "第 05 章", "第二编　框架"),
    ("第06章_身份_统一身份权限与上下文穿透.md", "第 06 章", "第二编　框架"),
    ("第07章_统一能力底座.md", "第 07 章", "第二编　框架"),
    ("第08章_数据与知识底座.md", "第 08 章", "第二编　框架"),
    ("第09章_评测_可观测与回滚.md", "第 09 章", "第二编　框架"),
    ("第10章_治理_管理体系.md", "第 10 章", "第三编　体系"),
    ("第11章_分工_人机分工与责任交接面.md", "第 11 章", "第三编　体系"),
    ("第12章_需求_需求体系.md", "第 12 章", "第三编　体系"),
    ("第13章_算账_度量与算账.md", "第 13 章", "第三编　体系"),
    ("第14章_演进_演进路线.md", "第 14 章", "第三编　体系"),
    ("附录_参考架构与准入模板与自检清单.md", "附录", None),
]


def read_chapter(fn):
    p = os.path.join(SRC_DIR, fn)
    s = open(p, encoding='utf-8').read()
    # 去掉 YAML front matter
    if s.startswith('---'):
        parts = s.split('---', 2)
        s = parts[2] if len(parts) > 2 else s
    return s.strip()


CSS = r"""
:root{
  --ink:#1c1a17; --ink-soft:#4a453d; --ink-mute:#8a8177;
  --paper:#fffdf8; --paper-2:#f8f4ec; --rule:#d9d1c0; --rule-soft:#ebe4d6;
  --accent:#8c3a2e; --accent-soft:#f5e7e1; --gold:#a8791c; --gold-soft:#fdf6e6;
  --blue:#2f5d7c; --blue-soft:#eaf1f5;
  --serif:"Source Han Serif SC","Noto Serif CJK SC","Songti SC","SimSun",serif;
  --sans:"Source Han Sans SC","Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:#e7e1d4;color:var(--ink);
  font-family:var(--serif);font-size:17px;line-height:1.95;
  text-align:justify;text-justify:inter-ideograph;
  overflow-wrap:break-word;word-break:normal;line-break:strict}
.book{max-width:840px;margin:0 auto;background:var(--paper);
  padding:64px 76px 96px;box-shadow:0 1px 3px rgba(0,0,0,.08),0 12px 40px rgba(0,0,0,.10);
  min-height:100vh}
.cover{min-height:74vh;display:flex;flex-direction:column;justify-content:center;text-align:center;
  border-bottom:1px solid var(--rule);margin-bottom:10px;page-break-after:always;break-after:page}
.cover .tag{font-family:var(--sans);font-size:12px;letter-spacing:.34em;color:var(--accent);margin-bottom:38px}
.cover h1{font-size:38px;line-height:1.55;margin:0 0 20px;font-weight:700;letter-spacing:.04em;
  border:0;padding:0;max-width:16em;margin-left:auto;margin-right:auto}
.cover h1 .l2{display:block;margin-top:.2em;font-size:.8em;color:var(--ink-soft);letter-spacing:.06em}
.cover .orn{margin:36px auto 30px;width:72px;height:1px;background:var(--accent);position:relative}
.cover .orn::after{content:"";position:absolute;left:50%;top:-3px;width:7px;height:7px;margin-left:-3.5px;
  background:var(--accent);transform:rotate(45deg)}
.cover .sub{font-size:14.5px;color:var(--ink-soft);line-height:2.1;margin:0 auto 40px;max-width:34em;
  font-family:var(--sans)}
.cover .author{font-family:var(--sans);font-size:16px;letter-spacing:.3em;color:var(--ink);
  padding-top:24px;border-top:1px solid var(--rule-soft);display:inline-block}
.cover .pub{margin-top:12px;font-family:var(--sans);font-size:12.5px;color:var(--ink-mute);letter-spacing:.1em}
.copyright{page-break-after:always;break-after:page;break-inside:avoid;background:var(--paper-2);
  border:1px solid var(--rule-soft);border-radius:3px;padding:30px 34px;margin:38px 0 50px;
  font-family:var(--sans);font-size:13.5px;line-height:2;color:var(--ink-soft)}
.copyright h2{font-size:15px;margin:0 0 14px;color:var(--accent);letter-spacing:.14em;font-weight:700;
  border:0;padding:0;page-break-before:auto}
.copyright p{margin:0 0 9px;text-align:left;text-indent:0}
.toc{page-break-after:always;break-after:page;margin:0 0 30px}
.toc h2{font-size:25px;margin:0 0 28px;text-align:center;letter-spacing:.3em;border:0;padding:0}
.toc ol{list-style:none;padding:0;margin:0;columns:2;column-gap:44px;font-size:14px;line-height:2.1}
.toc li{margin:0 0 3px;break-inside:avoid;text-align:left}
.toc li .n{color:var(--ink-mute);display:inline-block;min-width:3.2em;font-family:var(--sans);font-size:12.5px}
.toc li .t{color:var(--ink-soft)}
.toc li.lvl2{padding-left:1.6em;font-size:13px;color:var(--ink-mute)}
.toc li.lvl2 .t{color:var(--ink-mute)}
.ch-part{font-family:var(--sans);font-size:12.5px;letter-spacing:.26em;color:var(--gold);
  text-align:center;margin:2.4em 0 -.5em;page-break-before:always;break-before:page;
  page-break-after:avoid;break-after:avoid}
h1.ch{font-size:27px;margin:.6em 0 1.1em;padding-bottom:.5em;border-bottom:2px solid var(--accent);
  letter-spacing:.03em;font-weight:700}
h2{font-size:19.5px;margin:2em 0 .85em;padding-left:.62em;border-left:4px solid var(--accent);
  line-height:1.5;font-weight:700;letter-spacing:.02em}
h3{font-size:16.5px;margin:1.6em 0 .6em;color:var(--blue);font-weight:700}
h4{font-size:15px;margin:1.3em 0 .5em;color:var(--ink-soft);font-weight:700}
p{margin:0 0 1.05em;overflow-wrap:break-word;word-break:normal;line-break:strict}
strong{font-weight:700;color:#111}
em{font-style:normal;border-bottom:1px dotted var(--accent);padding-bottom:1px}
pre.ascii{font-family:"SFMono-Regular",Consolas,"Liberation Mono",Menlo,monospace;
  font-size:.78em;line-height:1.5;background:var(--paper-2);border:1px solid var(--rule-soft);
  border-radius:3px;padding:.9em 1em;margin:1.1em 0;overflow-x:auto;white-space:pre;
  text-align:left;letter-spacing:0;word-spacing:normal}
blockquote.quote .quote-line{background:var(--gold-soft);border-left:4px solid var(--gold);
  margin:.2em 0;padding:.7em 1em;border-radius:0 3px 3px 0;font-size:15.5px;font-weight:700;
  color:#6b4c10}
code{font-family:"SFMono-Regular",Consolas,"Liberation Mono",Menlo,monospace;font-size:.86em;
  background:var(--paper-2);padding:.08em .38em;border-radius:3px;border:1px solid var(--rule-soft)}
ul.lst,ol.lst{margin:.4em 0 1.15em;padding-left:1.7em}
ul.lst li,ol.lst li{margin:.32em 0}
ul.lst li::marker{color:var(--accent)}
blockquote.quote{margin:1.1em 0;padding:.85em 1.15em;background:var(--paper-2);
  border-left:3px solid var(--rule);border-radius:0 3px 3px 0;color:var(--ink-soft);font-size:15.5px}
blockquote.quote p{margin:0 0 .55em}
blockquote.quote p:last-child{margin:0}
.q-list{margin:.4em 0 0;padding-left:1.5em}
.tbl-wrap{margin:1.15em 0 1.4em;overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-family:var(--sans);font-size:13.8px;line-height:1.75}
thead th{background:var(--accent);color:#fff;font-weight:600;text-align:left;padding:9px 11px;
  border:1px solid var(--accent);letter-spacing:.02em}
tbody td{padding:8px 11px;border:1px solid var(--rule);vertical-align:top;text-align:left}
tbody tr:nth-child(even){background:#fdfaf3}
.quote-line{margin:1.25em 0;padding:.85em 1.2em;background:var(--gold-soft);
  border-left:4px solid var(--gold);border-radius:0 3px 3px 0;font-size:16px;font-weight:700;
  color:#6b4c10;letter-spacing:.02em;page-break-inside:avoid;break-inside:avoid}
  position:relative;text-align:left}
  margin-bottom:6px;font-weight:600}
  overflow-wrap:anywhere;word-break:break-all;line-break:strict}
  border:1px solid var(--rule);border-radius:2px;padding:2px 9px;letter-spacing:.08em;margin-bottom:12px}
  margin-top:9px;letter-spacing:.02em}
hr.sep{border:0;border-top:1px solid var(--rule-soft);margin:2.2em 0}
.backtop{font-family:var(--sans);font-size:12px;color:var(--ink-mute);text-align:center;
  margin-top:3em;padding-top:1.2em;border-top:1px solid var(--rule-soft)}
@media print{
  body{background:#fff}
  .book{box-shadow:none;max-width:none;padding:0}
}
@page{size:A5;margin:16mm 14mm}
"""


def build():
    toc = []
    body = []
    for fn, chap_title, part in ORDER:
        p = os.path.join(SRC_DIR, fn)
        if not os.path.exists(p):
            print("缺失:", fn)
            continue
        md = read_chapter(fn)
        # 目录收集
        for m in re.finditer(r'^##\s+(.+)$', md, re.M):
            toc.append(('lvl2', m.group(1).strip()))
        toc.append(('lvl1', chap_title))
        if part:
            md = '<!--PART:%s-->\n' % part + md
        body.append(parse_md(md))

    toc_html = []
    for lvl, t in toc:
        if lvl == 'lvl1':
            toc_html.append('<li><span class="n">◆</span><span class="t">%s</span></li>' % inline(t))
        else:
            toc_html.append('<li class="lvl2"><span class="t">%s</span></li>' % inline(t))

    doc = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI原生企业应用架构与体系建设</title>
<style>%s</style>
</head>
<body>
<div class="book">
<section class="cover">
  <div class="tag">企业 AI 落地方法论</div>
  <h1>AI原生企业应用架构<span class="l2">与体系建设</span></h1>
  <div class="orn"></div>
  <div class="sub">不是改造存量系统，而是建立一套全新的公司级 AI Native 应用架构</div>
  <div class="author">AI 落地实践者</div>
  <div class="pub">出版形态构建稿 · 2026-12-04</div>
</section>

<section class="copyright">
  <h2>版权与说明</h2>
  <p>本书正文依据作者访谈原话、写作档案、场景盘点数据卡、参考制度与既有素材整理写成，不含任何真实企业名称、部门名称、人员姓名、项目代号与系统产品名。</p>
  <p>书中出现的制度条款引用自一份参考用管理办法，已做泛化处理；其目标值为试行版本，读者应作为衡量尺而非绝对真理使用。</p>
  <p>正文中标注为「本书归纳」「通用做法」「方案设计」的内容，是作者依素材提炼的方法论，不代表任何一家企业的既有实践。</p>
  <p>图示部分以图块形式给出图号、图题与图元清单，依据正文图题生成，供绘制与审阅时使用。</p>
  <div class="row"><span>书名</span><span>AI原生企业应用架构与体系建设</span></div>
  <div class="row"><span>体量</span><span>84 个写作单元 · 79 小节 · 约 22.4 万字 · 84 张图示</span></div>
  <div class="row"><span>版本</span><span>成书版 v1.0（待作者审阅）</span></div>
  <div class="row"><span>日期</span><span>2026-12-04</span></div>
</section>

<section class="toc">
  <h2>目　录</h2>
  <ol>%s</ol>
</section>

%s

<div class="backtop">—— 全书完 ——</div>
</div>
</body>
</html>
""" % (CSS + fightml.FIG_CSS, ''.join(toc_html), '\n'.join(body))

    open(OUT, 'w', encoding='utf-8').write(doc)
    print("HTML 输出:", OUT, os.path.getsize(OUT) // 1024, "KB")
    print("图示块:", FIG_COUNTER['n'])
    # 输出图示索引供审阅
    json.dump(FIG_INDEX, open(os.path.join(ROOT, "图示索引.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # 需人工补画的图（实体数据不足，程序不出假图）
    todo = {"manual": FIG_MANUAL, "count": len(FIG_MANUAL)}
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    json.dump(todo, open(os.path.join(ROOT, "build", "fig_manual_todo.json"), "w",
                         encoding="utf-8"), ensure_ascii=False, indent=2)
    print("图示: CSS 渲染 %d 张 / 需人工 %d 张"
          % (FIG_COUNTER['n'] - len(FIG_MANUAL), len(FIG_MANUAL)))
    return FIG_INDEX


if __name__ == '__main__':
    build()
