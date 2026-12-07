#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第四轮质检：只读分析 SVG，不修改任何文件"""
import re, glob, os, html

BASE = "miyue/AI落地/项目管理变革/"
OUT = BASE + "图版/"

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
WORD_SET = set(_NOUN_WORDS)
WORD_TAILS = set(w[-1] for w in _NOUN_WORDS)
NO_LINE_START = set("，。、；：？！）】》」』%,.;:?!)]}\"“”「」")

def parse(svg):
    """把 SVG 切成 token 流：rect / text / line / path"""
    toks = []
    for m in re.finditer(r'<rect([^>]*)/>|<text([^>]*)>(.*?)</text>|<line([^>]*)/>|<path([^>]*)/>', svg, re.S):
        if m.group(1) is not None:
            a = m.group(1)
            g = lambda k: float((re.search(k + r'="([-\d.]+)"', a) or [0,0])[1])
            fill = (re.search(r'fill="([^"]+)"', a) or [0,""])[1]
            toks.append(("rect", dict(x=g("x"), y=g("y"), w=g("width"), h=g("height"), fill=fill, raw=a)))
        elif m.group(2) is not None:
            a, body = m.group(2), m.group(3)
            txt = html.unescape(re.sub(r"<[^>]+>", "", body))
            gx = float((re.search(r'\bx="([-\d.]+)"', a) or [0,0])[1])
            gy = float((re.search(r'\by="([-\d.]+)"', a) or [0,0])[1])
            fs = float((re.search(r'font-size="([-\d.]+)"', a) or [0,13])[1])
            fill = (re.search(r'fill="([^"]+)"', a) or [0,""])[1]
            toks.append(("text", dict(t=txt, x=gx, y=gy, fs=fs, fill=fill, bold="font-weight=\"700\"" in a)))
        elif m.group(4) is not None:
            a = m.group(4)
            if "marker-end" not in a: continue
            g = lambda k: float((re.search(k + r'="([-\d.]+)"', a) or [0,0])[1])
            toks.append(("line", dict(x1=g("x1"), y1=g("y1"), x2=g("x2"), y2=g("y2"), fill=(re.search(r'stroke="([^"]+)"',a) or [0,""])[1])))
        else:
            a = m.group(5)
            if "marker-end" not in a: continue
            d = (re.search(r'd="([^"]*)"', a) or [0,""])[1]
            pts = [tuple(map(float, p.split())) for p in re.findall(r'([-\d.]+ [-\d.]+)', d)]
            for i in range(len(pts)-1):
                toks.append(("line", dict(x1=pts[i][0], y1=pts[i][1], x2=pts[i+1][0], y2=pts[i+1][1], fill="path")))
    return toks

def tw(t, fs):
    return sum(fs if ord(c) > 0x2E80 else fs*0.55 for c in t)

issues_all = {}
for f in sorted(glob.glob(OUT + "fig_*.svg")):
    name = os.path.basename(f)[:-4]
    svg = open(f, encoding="utf-8").read()
    toks = parse(svg)
    issues = []

    boxes = []   # (rect, [texts])
    cur = None
    arrows = []
    free_texts = []
    for kind, d in toks:
        if kind == "rect":
            if d["w"] >= 895 and d["h"] >= 515:   # 背景
                continue
            cur = (d, [])
            boxes.append(cur)
        elif kind == "text":
            if cur is not None:
                cur[1].append(d)
            else:
                free_texts.append(d)
        elif kind == "line":
            arrows.append(d)

    # --- A. 箭头几何 ---
    for a in arrows:
        for (r, ts) in boxes:
            if r["w"] <= 0 or r["h"] <= 0: continue
            if (r["x"] < a["x1"] < r["x"]+r["w"]) and (r["y"] < a["y1"] < r["y"]+r["h"]):
                issues.append(f"[箭头起点在框内] ({a['x1']},{a['y1']}) 落入框 {r['x']},{r['y']},{r['w']}x{r['h']} 文本={ts[0]['t'] if ts else ''}")
            if (r["x"] < a["x2"] < r["x"]+r["w"]) and (r["y"] < a["y2"] < r["y"]+r["h"]):
                issues.append(f"[箭头终点在框内] ({a['x2']},{a['y2']}) 落入框 {r['x']},{r['y']},{r['w']}x{r['h']} 文本={ts[0]['t'] if ts else ''}")

    # --- B. 框内断词 ---
    for (r, ts) in boxes:
        ts = sorted(ts, key=lambda d: d["y"])
        for i in range(len(ts)-1):
            a, b = ts[i]["t"], ts[i+1]["t"]
            if not a or not b: continue
            if b[0] in NO_LINE_START:
                issues.append(f"[标点落行首] {a!r} / {b!r}")
            if (a[-1]+b[0]) in WORD_SET:
                issues.append(f"[跨断点成词 {a[-1]}{b[0]}] {a!r} / {b!r}")
            if b[0] in PRE_NOBREAK and (a[-1]+b[0]) not in WORD_SET:
                issues.append(f"[行首是词首字 {b[0]}] {a!r} / {b!r}")

    # --- C. 文本横向溢出框 ---
    for (r, ts) in boxes:
        for t in ts:
            wtxt = tw(t["t"], t["fs"])
            if wtxt > r["w"] - 4:
                issues.append(f"[文字溢出框] {t['t']!r} 宽{wtxt:.0f} > 框宽{r['w']:.0f}")

    # --- D. 自由文本（标题/图注/层标签/时间轴标签）相邻断词 ---
    groups = {}
    for t in free_texts:
        groups.setdefault((round(t["x"],1), t.get("bold")), []).append(t)
    for k, lst in groups.items():
        lst.sort(key=lambda d: d["y"])
        for i in range(len(lst)-1):
            a, b = lst[i]["t"], lst[i+1]["t"]
            if not a or not b: continue
            if (a[-1]+b[0]) in WORD_SET:
                issues.append(f"[跨断点成词 {a[-1]}{b[0]}] (自由文本) {a!r} / {b!r}")

    # --- E. compare 红绿/中性 ---
    fills = set()
    for (r, ts) in boxes:
        fills.add(r["fill"])
    red = any(f in ("#ffebee","#ef9a9a") for f in fills)
    green = any(f in ("#e8f5e9","#a5d6a7") for f in fills)
    if red and green:
        issues.append(f"[compare 红绿] 存在红绿配色")
    if red != green:
        issues.append(f"[compare 半红半绿] red={red} green={green}")

    issues_all[name] = issues

print("########## 逐图问题 ##########")
for name, iss in issues_all.items():
    if iss:
        print("="*72)
        print(name)
        for i in iss: print("   -", i)

print()
print("########## 配色统计 ##########")
for name, iss in issues_all.items():
    svg = open(OUT + name + ".svg", encoding="utf-8").read()
    toks = parse(svg)
    fills = set(d["fill"] for k, d in toks if k=="rect" and not(d["w"]>=895 and d["h"]>=515))
    tone = []
    if "#ffebee" in fills or "#ef9a9a" in fills: tone.append("RED")
    if "#e8f5e9" in fills or "#a5d6a7" in fills: tone.append("GREEN")
    if "#f5f5f5" in fills or "#e0e0e0" in fills: tone.append("GRAY")
    if "#eef1fd" in fills: tone.append("BLUE")
    if "#fff3e0" in fills: tone.append("ORANGE")
    print(f"{name}: {'+'.join(tone) or '-'}  arrows={sum(1 for k,d in toks if k=='line')}  texts={sum(1 for k,d in toks if k=='text')}")
