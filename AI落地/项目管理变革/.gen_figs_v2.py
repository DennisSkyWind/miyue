#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图版 v2：把 60 条图题解析成结构化示意图（分层/时间轴/对照/流程/矩阵）
规则：
  1) 取图题括号内的结构描述；
  2) 按方位词切分：上层/上层/中层/下层/上轨/下轨/左侧/右侧/左/右/上/下/中间/右端/下方/底部；
  3) 每格内部再按 → / · / / / ； 拆成节点（保留括号说明为注释）；
  4) 输出一页 HTML 图版（每图一卡），并标注"骨架稿·待确认"。
不新增任何事实：节点文字全部来自图题。
"""
import re, os, html, glob

BASE = "miyue/AI落地/项目管理变革"
BODY = os.path.join(BASE, "正文")

POS = ["上层", "中层", "下层", "上轨", "下轨", "基建轨", "需求轨", "左侧", "右侧", "左端", "右端",
       "上方", "下方", "中间", "底部", "顶部", "左栏", "右栏", "上面", "下面", "横向", "纵向",
       "第一行", "第二行", "前段", "中段", "后段"]
# 单字方位词只在"上/下/左/右 + 层/轨/侧/方/部/栏/端/行/块"时才算方位（避免把"上线"切坏）
POS1 = re.compile(r"(?<![一-鿿A-Za-z0-9])([上下左右])(?=[层轨侧方部栏端行块])")

FIGRE = re.compile(r"图\s*([0-9]+)-([0-9]+)：(.+?)(?:（后续统一用 HTML/CSS 绘制）)?\s*$")


def extract(caption):
    """取图题里的括号内容（取最外层的一对括号）"""
    m = re.search(r"[（(](.+)[）)]\s*$", caption)
    if m:
        return m.group(1)
    # 多个括号：取第一个之后到结尾的合并
    parts = re.findall(r"[（(]([^）)]*)[）)]", caption)
    if parts:
        return "；".join(parts)
    return caption


def split_by_pos(text):
    """按方位词切成 (方位, 内容) 序列"""
    # 找到方位词出现位置
    hits = []
    for p in POS:
        for m in re.finditer(re.escape(p), text):
            hits.append((m.start(), p))
    for m in POS1.finditer(text):
        hits.append((m.start(), m.group(1)))
    hits.sort()
    # 去掉重叠（短词被长词包含）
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
    """把一段内容拆成节点"""
    content = content.strip(" ：:，,、；;。")
    # 先按分号 / 斜杠 / 箭头 分
    raw = re.split(r"[；;]|[/／]|→|→|->|→", content)
    nodes = []
    for r in raw:
        r = r.strip(" ：:，,、；;。()（）\"'“”")
        if not r:
            continue
        if "：" in r and r.index("：") < 12:
            head, r2 = r.split("：", 1)
            r = head.strip()
            r2 = r2.strip(" ：:，,、；;。")
            if r2:
                raw.append(r2)
                globals().setdefault("_", None)
        # 括号注释剥离
        note = ""
        mm = re.search(r"[（(](.+?)[）)]\s*$", r)
        if mm:
            note = mm.group(1).strip()
            r = r[: mm.start()].strip(" ：:，,、")
        # 再按 · 与 、
        parts = [p.strip(" ：:，,、；;。") for p in re.split(r"[·・]|(?<=[一-鿿A-Za-z0-9])、", r)]
        parts = [p for p in parts if p]
        if len(parts) > 1:
            for p in parts:
                nodes.append((p, ""))
        else:
            nodes.append((r, note))
    return [(n, note) for n, note in nodes if n]


def classify(caption):
    """判断图形类型"""
    c = caption
    if any(k in c for k in ["时间轴", "时间线", "时间重叠", "条带", "条重叠"]) or re.search(r"20\d\d", c):
        return "timeline"
    if any(k in c for k in ["对照", "对比", "两类失败", "结果对照", "两种失败"]):
        return "compare"
    if any(k in c for k in ["矩阵", "映射"]):
        return "matrix"
    if any(k in c for k in ["闭环", "循环", "回路", "流水线"]):
        return "cycle"
    if any(k in c for k in ["分层", "层级", "三层", "阶梯", "资产", "交叠"]):
        return "layer"
    return "flow"


def build_card(num, caption, src):
    kind = classify(caption)
    body = extract(caption)
    segs = split_by_pos(body)
    rows = []
    for pos, content in segs:
        ns = nodes_of(content)
        if not ns:
            continue
        rows.append((pos, ns))
    # 分组：compare 类型两栏
    if kind == "compare":
        left = [r for r in rows if r[0] in ("左侧", "左", "左栏", "上", None)]
        right = [r for r in rows if r[0] in ("右侧", "右", "右栏", "下", "中间")]
        if len(left) >= 1 and len(right) >= 1:
            lnodes = [n for _, ns in left for n, _ in ns]
            rnodes = [n for _, ns in right for n, _ in ns]
            inner = (f'<div class="cmp"><div class="col"><div class="coltitle">左</div>'
                     + "".join(f'<div class="box">{html.escape(n)}</div>' for n in lnodes)
                     + '</div><div class="col"><div class="coltitle">右</div>'
                     + "".join(f'<div class="box r">{html.escape(n)}</div>' for n in rnodes)
                     + '</div></div>')
            return num, caption, kind, inner, src
    if kind in ("layer", "timeline"):
        inner = ""
        for pos, ns in rows:
            label = pos or ""
            inner += (f'<div class="rowblock"><div class="rlabel">{html.escape(label)}</div><div class="row">'
                      + "".join(f'<div class="box">{html.escape(n)}</div>' for n, _ in ns)
                      + "</div></div>")
        return num, caption, kind, inner or '<div class="box">（待补节点）</div>', src
    inner = ""
    for pos, ns in rows:
        label = pos or ""
        inner += (f'<div class="rowblock"><div class="rlabel">{html.escape(label)}</div><div class="row">'
                  + "".join(f'<div class="box">{html.escape(n)}</div>' for n, _ in ns)
                  + "</div></div>")
    return num, caption, kind, inner or '<div class="box">（待补节点）</div>', src


def main():
    figs = []
    for f in sorted(glob.glob(os.path.join(BODY, "*.md"))):
        if "_空壳旧文件" in f:
            continue
        src = os.path.basename(f)[:-3]
        for line in open(f, encoding="utf-8"):
            m = FIGRE.search(line.strip())
            if m:
                ch, no, cap = m.group(1), m.group(2), m.group(3)
                num = f"{int(ch)}-{int(no)}"
                figs.append((num, cap, src))
    seen = set()
    uniq = []
    for num, cap, src in figs:
        if num in seen:
            continue
        seen.add(num)
        uniq.append((num, cap, src))
    uniq.sort(key=lambda x: (int(x[0].split("-")[0]), int(x[0].split("-")[1])))

    cards = []
    for num, cap, src in uniq:
        cards.append(build_card(num, cap, src))

    css = """
 body{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f6f7f9;color:#222;margin:0;padding:28px}
 h1{font-size:24px;margin:0 0 6px}
 .note{background:#fff8e1;border-left:4px solid #f0a500;padding:10px 14px;border-radius:6px;margin:14px 0 22px;font-size:14px;line-height:1.7}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(430px,1fr));gap:18px}
 .fig{background:#fff;border:1px solid #e3e6ea;border-radius:10px;padding:14px 16px;box-shadow:0 1px 3px rgba(0,0,0,.04)}
 .fignum{font-size:13px;color:#667eea;font-weight:700}
 .figtitle{font-size:15px;font-weight:600;line-height:1.5;margin:4px 0 12px}
 .figmeta{font-size:12px;color:#888;margin-top:12px;border-top:1px dashed #eee;padding-top:8px;line-height:1.6}
 .rowblock{display:flex;align-items:flex-start;gap:10px;margin-bottom:8px}
 .rlabel{flex:0 0 62px;font-size:12px;color:#667eea;font-weight:600;line-height:1.5;padding-top:6px}
 .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;flex:1}
 .box{background:#eef1fd;border:1px solid #c7d0f5;color:#3a4a9a;border-radius:6px;padding:7px 10px;font-size:13px;line-height:1.4}
 .box.r{background:#ffebee;border-color:#ef9a9a;color:#c62828}
 .cmp{display:grid;grid-template-columns:1fr 1fr;gap:10px}
 .col{display:flex;flex-direction:column;gap:6px}
 .coltitle{font-size:12px;color:#888;font-weight:600}
"""
    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
           '<title>《大模型时代的项目管理变革》全书图版 v2（骨架稿）</title>',
           f'<style>{css}</style></head><body>',
           '<h1>《大模型时代的项目管理变革》全书图版 v2（骨架稿）</h1>',
           f'<div class="note">全书共 <b>{len(cards)}</b> 张图示占位。本版按图题中的方位词与结构描述自动切分节点（上层/中层/下层、左侧/右侧、左/右、上/下轨等），'
           '<b>节点文字全部来自图题原文，未新增任何事实</b>；图形类型按图题语义判定（时间轴/对照/矩阵/闭环/分层/流程）。'
           '<b>这是骨架稿</b>：每张图仍需作者确认「要表达什么、节点如何取舍、方向与箭头含义」。</div>',
           '<div class="grid">']
    for num, cap, kind, inner, src in cards:
        out.append(f'<div class="fig"><div class="fignum">图 {num}</div>'
                   f'<div class="figtitle">{html.escape(cap)}</div>'
                   f'<div class="figbody">{inner}</div>'
                   f'<div class="figmeta">文件：{html.escape(src)}.md　｜　版式：{kind}　｜　'
                   f'<b>骨架稿（节点取自图题原文，需作者确认）</b></div></div>')
    out.append("</div></body></html>")
    p = os.path.join(BASE, "图版_全书示意图_v2.html")
    open(p, "w", encoding="utf-8").write("\n".join(out))
    print("生成", p, "共", len(cards), "张")


if __name__ == "__main__":
    main()
