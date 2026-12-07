#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图示结构化解析器（v4 · 结构优先）

前几轮的教训：把图题文本当普通句子切词，必然破坏语义。
正文图题其实有**明确的结构语法**，例如：

  图 6-5：交付契约的三层边界——上层「规则层：规则包（人人一份、无真实值、带版本号）」，
          中层「应用层：交付包（一对一、含真实值、发一次）」，下层「平台层：专家工具包（…）」
  图 9-7：八条硬约束的分档与兜底机制——上半「物理约束四条（端口固定 / 镜像平台与非 root / …）」
          指向「提交前自检脚本（14 项，任一失败即阻断）」；下半「责任约束四条（…）」指向「流水线门禁与审计规则」
  图 11-11：上线验收六项判据——左列「五项状态检查」（容器运行 / 同步一致 / …），
          右列「一项行为检查」（写读删）；下方用对比框展示第 4 项的判据升级：旧「…」→ 新「…」
  图 15-2：长周期 ROI 的两条曲线——上轴「投入」（阶梯状，…）；下轴「产出」（分四条并行的线：…）

本模块按这些语法解析出**结构**，而不是切词：

  group   「标题（明细1 / 明细2 / …）」  → 一个分组：标题 + 明细列表
  layer   上层/中层/下层/上半/下半/L1…   → 层（可带"指向某物"的关系）
  compare 左列/右列/左侧/右侧            → 两栏
  band    上轴/下轴/上带/下带              → 两条带
  flow    A → B → C                       → 流程
  contrast 旧「…」→ 新「…」               → 对比框

解析不出来的，**不硬画**（返回 ok=False，交人工）。
"""
import re

# ---------------------------------------------------------------- 基础

QUOTE_PAIRS = [('「', '」'), ('“', '”'), ('"', '"'), ('『', '』')]


def _find_quoted(text):
    """找出所有引号内容及其在原文中的位置。返回 [(start, end, content)]。"""
    out = []
    for o, c in QUOTE_PAIRS:
        if o == c:
            i = 0
            while True:
                a = text.find(o, i)
                if a < 0:
                    break
                b = text.find(c, a + 1)
                if b < 0:
                    break
                out.append((a, b + 1, text[a + 1:b]))
                i = b + 1
        else:
            for m in re.finditer(re.escape(o) + r'([^' + re.escape(c) + r']*)' + re.escape(c),
                                 text):
                out.append((m.start(), m.end(), m.group(1)))
    out.sort()
    # 去重叠（同一段被两对引号命中）
    res = []
    last = -1
    for a, b, t in out:
        if a >= last:
            res.append((a, b, t))
            last = b
    return res


def split_items(s):
    """切明细列表：/ 、 ， ； 等分隔。"""
    s = re.sub(r'\s+', ' ', s.strip())
    parts = [p.strip(' 　（(）)') for p in re.split(r'\s*[/、，,;；]\s*', s) if p.strip()]
    return [p for p in parts if p and len(p) >= 1]


def clean(s):
    s = re.sub(r'\*\*+', '', s)
    s = re.sub(r'\s+', ' ', s.strip())
    return s.strip(' 　。，,；;：:')


def parse_group(content):
    """「标题（明细1 / 明细2）」 → (标题, [明细])。

    无括号时 → (标题, [])。
    """
    content = clean(content)
    m = re.match(r'^(.*?)[（(]([^）)]*)[）)]$', content)
    if m:
        title = clean(m.group(1))
        items = split_items(m.group(2))
        return title, items
    # 冒号式："应用层：交付包（一对一、含真实值、发一次）"
    m = re.match(r'^(.*?)[：:](.*)$', content)
    if m and len(m.group(1)) <= 24:
        head, tail = clean(m.group(1)), clean(m.group(2))
        sub = re.match(r'^(.*?)[（(]([^）)]*)[）)]$', tail)
        if sub:
            return head + '：' + clean(sub.group(1)), split_items(sub.group(2))
        return head, [tail]
    return content, []


# ---------------------------------------------------------------- 结构识别

LAYER_HEAD = r'(上层|中层|下层|上半|下半|上带|下带|上轴|下轴|第一层|第二层|第三层|第四层|第五层|上层带|下层带|L[1-9])'
CMP_HEAD = r'(左列|右列|左侧|右侧|左边|右边|左栏|右栏)'
FLOW_HEAD = r'(第[一二三四五六七八九十]步|步骤\s*\d)'


def _segments(detail):
    """按顶层分隔符切段（；为主，逗号为辅，但不在引号/括号内切）。"""
    segs = []
    buf = ''
    depth = 0
    for ch in detail:
        if ch in '（「『“"（':
            depth += 1
        elif ch in '）」』”"）':
            depth = max(0, depth - 1)
        if depth == 0 and ch in '；;':
            if buf.strip():
                segs.append(buf.strip())
            buf = ''
        else:
            buf += ch
    if buf.strip():
        segs.append(buf.strip())
    return segs


def _seg_head(seg):
    m = re.match(r'^\s*' + LAYER_HEAD + r'\s*', seg)
    if m:
        return 'layer', m.group(1), seg[m.end():].strip()
    m = re.match(r'^\s*' + CMP_HEAD + r'\s*', seg)
    if m:
        return 'cmp', m.group(1), seg[m.end():].strip()
    m = re.match(r'^\s*' + FLOW_HEAD + r'\s*', seg)
    if m:
        return 'step', m.group(1), seg[m.end():].strip()
    return None, '', seg


def _relation(seg):
    """抽取"指向/对应/→"后面的目标。"""
    m = re.search(r'(指向|对应|连到|指向于|送入|进入)\s*「([^」]*)」', seg)
    if m:
        return m.group(2).strip()
    m = re.search(r'(指向|对应|连到)\s*"([^"]*)"', seg)
    if m:
        return m.group(2).strip()
    return ''


def _groups_in(seg):
    """抽出一段里的所有「…」分组。"""
    return [parse_group(c) for _, _, c in _find_quoted(seg)]


def _plain_items(seg):
    """抽出一段里未被引号包裹的实体（短句）。"""
    out = []
    for a, b, t in _find_quoted(seg):
        seg = seg[:a] + ' ' + seg[b:]
    for piece in re.split(r'[、，,；;：:]', seg):
        piece = clean(piece)
        piece = re.sub(r'^(?:上半|下半|上层|中层|下层|左列|右列|左侧|右侧|上方|下方|'
                        r'右侧|左侧|中部|下方用对比框展示|上方用对比框展示)\s*', '', piece)
        piece = re.sub(r'(?:用对比框展示|画成|画为|标出|画出|注明)\s*', '', piece)
        piece = re.sub(r'^旧\s*|^新\s*', '', piece)
        if len(piece) >= 2 and len(piece) <= 30:
            if not re.match(r'^(?:旧|新|第[一二三四五六七八九十]项判据升级)', piece):
                out.append(piece)
    return out


def parse(detail):
    """解析成结构化图示规格。返回 dict。"""
    detail = clean(detail or '')
    if not detail:
        return {'ok': False, 'why': '图题无结构说明'}

    segs = _segments(detail)
    heads = [_seg_head(s)[0] for s in segs]
    kinds = [h for h in heads if h]

    # ---- 对比框：旧「…」→ 新「…」 ----
    contrast = []
    for a, b, t in _find_quoted(detail):
        pass
    cm = re.search(r'旧\s*「([^」]*)」\s*(?:→|->|——|至)\s*新\s*「([^」]*)」', detail)
    if cm:
        contrast = [('旧：' + clean(cm.group(1)), '新：' + clean(cm.group(2)))]

    # ---- 层 / 对照 / 带 ----
    layers = []
    cmps = []
    bands = []
    steps = []
    loose = []

    for seg in segs:
        kind, head, rest = _seg_head(seg)
        groups = _groups_in(rest)
        plain = _plain_items(rest)
        rel = _relation(rest)

        if kind == 'layer':
            if groups:
                title, items = groups[0]
                layers.append({'tag': head, 'title': title, 'items': items,
                               'rel': rel})
            else:
                layers.append({'tag': head, 'title': '', 'items': plain, 'rel': rel})
        elif kind == 'cmp':
            if groups:
                title, items = groups[0]
                cmps.append({'tag': head, 'title': title, 'items': items})
            else:
                cmps.append({'tag': head, 'title': '', 'items': plain})
        elif kind == 'step':
            steps.append({'tag': head, 'items': plain or [g[0] for g in groups]})
        else:
            loose.extend(plain)
            for t, its in groups:
                loose.extend([t] + its)

    # ---- 兜底：没有任何结构标记 ----
    if not layers and not cmps and not bands and not steps:
        # 纯流程：A → B → C
        arrow_parts = [clean(p) for p in re.split(r'\s*→\s*', detail) if clean(p)]
        if len(arrow_parts) >= 3:
            return {'ok': True, 'layout': 'flow', 'nodes': arrow_parts[:8],
                    'groups': [], 'contrast': contrast, 'notes': [], 'caption': ''}
        # 纯分组列表
        gs = _groups_in(detail)
        if gs:
            items = []
            for t, its in gs:
                items.append(t)
                items.extend(its)
            if len(items) >= 2:
                return {'ok': True, 'layout': 'card', 'nodes': items[:12],
                        'groups': [], 'contrast': contrast, 'notes': [], 'caption': ''}
        return {'ok': False, 'why': '图题结构无法解析：' + detail[:60]}

    # ---- 组装版式 ----
    layout = 'layer' if layers else ('compare' if cmps else ('stage' if steps else 'card'))
    groups = []
    if layers:
        for L in layers:
            nodes = ([L['title']] if L['title'] else []) + L['items']
            if L['rel']:
                nodes += [L['rel']]
            groups.append({'tag': L['tag'], 'nodes': nodes})
    elif cmps:
        for C in cmps:
            nodes = ([C['title']] if C['title'] else []) + C['items']
            groups.append({'tag': C['tag'], 'nodes': nodes})
    elif steps:
        for S in steps:
            groups.append({'tag': S['tag'], 'nodes': S['items']})
    else:
        groups = [{'tag': '', 'nodes': loose[:12]}]

    total = sum(len(g['nodes']) for g in groups)
    if total < 2:
        return {'ok': False, 'why': '结构解析后实体不足 2 个'}

    return {'ok': True, 'layout': layout, 'groups': groups,
            'contrast': contrast, 'nodes': [], 'notes': [], 'caption': ''}
