#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第四轮质检·深度分析（只读）：断词 / 截断 / 配色 / 箭头"""
import re, glob, os, html, sys, importlib.util

BASE = "miyue/AI落地/项目管理变革/"
OUT = BASE + "图版/"

spec = importlib.util.spec_from_file_location("g3", BASE + ".gen_figs_v3.py")
g3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g3)

# 图题来源
figs = []
for f in sorted(glob.glob(BASE + "正文/*.md")):
    fn = os.path.basename(f)
    if "_空壳旧文件" in fn: continue
    ch = fn.split("_")[0]
    for line in open(f, encoding="utf-8"):
        m = g3.FIGRE.search(line.strip())
        if m:
            figs.append((f"{int(m.group(1))}-{int(m.group(2))}", m.group(3), ch))
seen, uniq = set(), []
for num, cap, ch in figs:
    if num in seen: continue
    seen.add(num); uniq.append((num, cap, ch))
uniq.sort(key=lambda x: (int(x[0].split("-")[0]), int(x[0].split("-")[1])))

# 用户点名要盯的词 + 常见双字词
WATCH = "人力 资源 字段 之间 属于 呈现 判定 汇总 平台 清单 能力 技术 载体 报告 执行 回写 断点 要素 规则 指标 数据 说明 评估 结论 阶段 责任 权限 需求 场景 价值 成本 周期 进度 问题 风险 类型 级别 结果 方式 条件 位置 渠道 机制 路径 要素 冲突 检测 沉淀 复用 演进 部署 配置 链条 闭环 迭代 角色 任务 时间 数量 质量 效率 收益 智能体 助手 边界 口径 状态 顺序 内容 对象 触发 反馈 循环 起点 终点 关键 核心 整体 局部 主次 先后 左右 上下 来源 去向 归属 岗位 层级 分类 编码 版本 期限 频率 阈值 区间 误差 精度 效果 采集 核对 抽取 过滤 替换 组合 拆分 追溯 归因 复现 校准 对齐 关联 展开 收敛 沉淀 迭代 追溯 编制 报缺失 补齐 稳定 匹配 关联 落地 治理 覆盖 承载 承接 建模 抽象 约束 评估 反馈 输入 输出 归口 牵头 参与 审批 起草 评审 验收 检查 定义 发布 执行 抽查 制度 规范 指标".split()
WATCH_SET = set(WATCH)

def svg_boxes(path):
    svg = open(path, encoding="utf-8").read()
    boxes = []
    cur = None
    for m in re.finditer(r'<rect([^>]*)/>|<text([^>]*)>(.*?)</text>|<line([^>]*)/>|<path([^>]*)/>', svg, re.S):
        if m.group(1) is not None:
            a = m.group(1)
            g = lambda k: float((re.search(k + r'="([-\d.]+)"', a) or [0,0])[1])
            fill = (re.search(r'fill="([^"]+)"', a) or [0,""])[1]
            if g("width") >= 895 and g("height") >= 515: continue
            cur = dict(x=g("x"), y=g("y"), w=g("width"), h=g("height"), fill=fill, lines=[])
            boxes.append(cur)
        elif m.group(2) is not None:
            a, body = m.group(2), m.group(3)
            t = html.unescape(re.sub(r"<[^>]+>", "", body))
            fs = float((re.search(r'font-size="([-\d.]+)"', a) or [0,13])[1])
            yy = float((re.search(r'\by="([-\d.]+)"', a) or [0,0])[1])
            if cur is not None and t.strip():
                cur["lines"].append((yy, t, fs))
        elif m.group(4) is not None:
            pass
    for b in boxes:
        b["lines"].sort()
    return boxes

print("############### A. 断词扫描（渲染行交界处） ###############")
allbreaks = []
for num, cap, ch in uniq:
    boxes = svg_boxes(OUT + f"fig_{num}.svg")
    for bi, b in enumerate(boxes):
        ls = [t for _, t, _ in b["lines"]]
        for i in range(len(ls)-1):
            a, c = ls[i], ls[i+1]
            if not a or not c: continue
            pair = a[-1] + c[0]
            if pair in WATCH_SET:
                allbreaks.append((num, bi, pair, a, c))
for num, bi, pair, a, c in allbreaks:
    print(f"  fig_{num}  断成「{pair}」  {a!r} / {c!r}")
print(f"  —— 共 {len(allbreaks)} 处（词表命中）")

print()
print("############### B. 全部交界处（人工过目用） ###############")
for num, cap, ch in uniq:
    boxes = svg_boxes(OUT + f"fig_{num}.svg")
    hits = []
    for bi, b in enumerate(boxes):
        ls = [t for _, t, _ in b["lines"]]
        for i in range(len(ls)-1):
            a, c = ls[i], ls[i+1]
            if a and c and (a[-1] + c[0]) in WATCH_SET:
                hits.append(f"      «{a[-1]}{c[0]}» {a!r} / {c!r}")
    if hits:
        print(f"  fig_{num}:")
        for h in hits: print(h)

print()
print("############### C. 内容截断（源节点文本 vs 渲染行） ###############")
# 各版式保留行数上限
LIMIT = {"flow": 3, "matrix": 4, "compare": 3, "layer": 2, "timeline": 3, "cycle": 3}
for num, cap, ch in uniq:
    rows = g3.build_rows(cap)
    kind = g3.classify(cap, rows)
    lim = LIMIT.get(kind, 3)
    for pos, ns in rows:
        for n, note in ns:
            for w in (8, 11, 13, 14, 30):
                lines = g3.wrap(n, w)
                if len(lines) > lim and w in (8, 11, 13, 14):
                    print(f"  fig_{num} [{kind}] 截断 w={w}: {lines[:lim]} ... 丢掉 {lines[lim:]}")
                    break
