#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示内容处理（唯一真源）

从图示索引.json 的 desc / els 字段里提取"真正该画出来的实体"。

背景：这些字段里，"右侧画出…""并标注…""横轴七个评估维度"这类**作图指令**
与真正的实体内容混在一起。第一版直接按标点切分当节点渲染，结果图里装的全是
"怎么画"的说明 —— mn21 人工视觉审阅 12 张中 8 张判"不可用"。
本模块负责把两者分开：

  规则 1 指令剥离：位置词（右侧/上方/底部/横轴…）与动作词（画出/列出/标注/展示…）
        先剥离；引号内的实体优先成为节点；Markdown 粗体标记清掉。
  规则 2 诚实降级：剥离后实体不足 2 个 → 判定为"缺少实体数据"，不出图，
        交由 build_book 渲染占位块并登记待办 —— 宁可留白，也不产出误导性的假图。
  规则 3 caption 不重复：caption 只取相对节点有增量的内容，且不限行数。
"""
import re
import unicodedata

OPEN = '「“‘"'
CLOSE = '」”’"'

POSWORDS = (r'(?:右侧|左侧|上方|下方|顶部|底部|中间|右支|左支|横轴|纵轴|内层|外层|'
            r'上层|下层|前段|后段|上半|下半|左列|右列|左栏|右栏|灰色带|上方轴|下方轴|'
            r'上轴|下轴|两轴|框内|框外|每条|每行|每列|每个|'
            r'中层|中央|纵向|横向|回路|上带|下带|上段|下段|左半|右半|'
            r'上层带|下层带|首行|末行|两栏|三栏)')
ACTWORDS = (r'(?:画出|列出|标出|标注|注明|单列|单画|放置|写上|填入|加一条|画一条|'
            r'画一个|画两|画三|画四|画五|并画|并标|并列出|并注明|标出并|注明并标出|'
            r'用对比框展示|展示|插入|插一张|插一条|旁注|标注并|画出并|'
            r'标出|画出|列出|注明|插入|画出并标注)')

POS_RE = re.compile(POSWORDS)
ACT_RE = re.compile(ACTWORDS)
JUNK = re.compile(r'^(?:指|指向|连到|连下|对应|并|与|和|旁|旁注|记|标记|备注|说明|'
                   r'其中|等|如|即|至|及|以|由|从|到|对|在|的|了|是)$')


def clean_markup(s):
    """去掉 Markdown 粗体/斜体标记与残留星号。"""
    s = re.sub(r'\*\*+', '', s)
    s = re.sub(r'(?<![\w])\*([^*\n]{1,40})\*', r'\1', s)
    return s.strip()


def split_units(s):
    """按标点切成分句，但**引号内部不切**。

    否则 "右支单画\\"**部门主动下线的执行顺序：备份、移除、标记已废弃**\\""
    会被切成碎片并残留 ** 标记。
    """
    out = []
    buf = ''
    depth = 0
    for ch in s:
        if ch in OPEN:
            depth += 1
        elif ch in CLOSE:
            depth = max(0, depth - 1)
        if ch in '（(':
            depth += 1
        elif ch in '）)':
            depth = max(0, depth - 1)
        if depth == 0 and ch in '、，;；:：':
            if buf.strip():
                out.append(buf.strip())
            buf = ''
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return out


def strip_directive(s):
    """把一个分句里的作图指令剥掉，返回剩余实体短语（可能为空）。"""
    s = clean_markup(s.strip())
    if not s:
        return ''

    inner = []

    def _grab(m):
        inner.append(m.group(1))
        return ' '

    s2 = re.sub(r'[「“‘"]([^」”’"]{2,})[」”’"]', _grab, s)

    t = s2
    t = POS_RE.sub(' ', t)
    t = ACT_RE.sub(' ', t)
    t = re.sub(r'[（(][^）)]{0,40}[）)]', ' ', t)
    t = re.sub(r'[」”’"]', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' ，、。.；;：:')

    m = re.match(r'^.{0,14}?(?:为|是)(.{3,})$', t)
    if m:
        t = m.group(1)

    outs = []
    for piece in [t] + inner:
        piece = POS_RE.sub(' ', piece)
        piece = ACT_RE.sub(' ', piece)
        piece = re.sub(r'\s+', ' ', piece).strip(' ，、。.；;：:（）()')
        if not piece or len(piece) < 2:
            continue
        if re.match(r'^[\W\d_]+$', piece):
            continue
        outs.append(piece)
    if not outs:
        return ''
    return ' / '.join(outs)


def norm_node(s):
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


def entities(els, detail=''):
    """从图元清单与详情中提取实体节点与位置注释。

    返回 (nodes, notes)。nodes 是该画的实体；notes 是位置说明型条目
    （如"底部横条为…"），单独渲染成注释条。
    """
    nodes = []
    notes = []
    for e in els:
        e = clean_markup(e)
        for unit in split_units(e):
            inner = re.findall(r'[「“‘"]([^」”’"]{2,})[」”’"]', unit)
            for ie in inner:
                ie = clean_markup(ie)
                ie = re.sub(r'^(?:旁注|旁|标注|注明)\s*', '', ie).strip()
                if ie and len(ie) >= 2 and not JUNK.match(ie):
                    add_node(nodes, ie)
            clean = strip_directive(unit)
            if not clean:
                continue
            if len(clean) > 30:
                notes.append(clean)
                continue
            pieces = [p for p in re.split(r'\s*/\s*', clean) if p.strip()]
            pieces = [p for p in pieces if not JUNK.match(p.strip())]
            pieces = [re.sub(r'^(?:指|连到|连下|对应|并|与|和)\s*', '', p).strip()
                      for p in pieces]
            pieces = [p for p in pieces if p and not JUNK.match(p)]
            for p in pieces:
                add_node(nodes, p)
    return nodes, notes


def caption_of(desc, nodes):
    """caption 取 desc 中相对节点有增量的部分；无增量返回空。"""
    if not desc:
        return ''
    units = []
    for u in split_units(desc):
        c = strip_directive(u)
        if c and len(c) >= 4:
            units.append(c)
    keep = []
    for u in units:
        if any(u[:6] and u[:6] in n for n in nodes):
            continue
        if any(n and n[:6] in u for n in nodes):
            continue
        keep.append(u)
    return '；'.join(keep)


def pick_layout(detail, els):
    """按文本特征自动选择版式。

    顺序很关键：**分层语义优先于流程语义**。
    v3 里 "上半…下半…" 的两档结构被 '→' 判成 flow，拍平成一条直线链，
    两档之间的并列关系丢失 —— 这比版式选错更严重。
    """
    t = (detail or '') + ' ' + ' '.join(els)
    # 分层/分档语义（并列的层，不是先后步骤）
    if re.search(r'(上半|下半|上带|下带|两档|分档|各档|三层|四层|五层|分层)', t):
        return 'layer'
    if '横轴' in t or '纵轴' in t or '矩阵' in t or '分布图' in t:
        return 'matrix'
    if '对比' in t or ('左' in t and '右' in t) or ' vs ' in t.lower():
        return 'compare'
    if re.search(r'第[一二三四五六七八九十]', t) and ('阶段' in t or '期' in t):
        return 'stage'
    if '→' in t or re.search(r'\b步\s*\d', t) or '流水线' in t or '链路' in t:
        return 'flow'
    if '层' in t or '区' in t:
        return 'layer'
    if '上' in t and '下' in t:
        return 'band'
    return 'card'


def figure_spec(num, title, detail, els):
    """图示规格：返回 dict，build_book 据此渲染 HTML+CSS。

    ok=False 表示缺少实体数据（规则 2 诚实降级），调用方应渲染占位块。
    """
    nodes, notes = entities(els, detail)
    spec = {
        'num': num,
        'title': title,
        'layout': pick_layout(detail, els),
        'nodes': nodes,
        'notes': notes,
        'caption': caption_of(detail, nodes),
        'ok': len(nodes) >= 2,
    }
    if not spec['ok']:
        spec['why'] = '图元清单里只有作图指令，没有可画的实体（剥离后节点 %d 个）' % len(nodes)
    return spec
