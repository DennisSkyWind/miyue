#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D4：出 2 张封面级总览图（内容全部取自正文，不新增事实）"""
import os
BASE = "miyue/AI落地/项目管理变革/"
OUT = BASE + "图版/"
os.makedirs(OUT, exist_ok=True)

C = dict(main="#667eea", main_bg="#eef1fd", main_bd="#c7d0f5", main_tx="#3a4a9a",
         red="#f44336", red_bg="#ffebee", red_bd="#ef9a9a", red_tx="#c62828",
         green="#4caf50", green_bg="#e8f5e9", green_bd="#a5d6a7", green_tx="#2e7d32",
         orange="#ff9800", orange_bg="#fff3e0", orange_bd="#ffcc80", orange_tx="#bd3f00",
         text="#333333", sub="#666666", line="#d0d5dd")


def txt(x, y, s, size=14, fill=C["text"], anchor="middle", weight=""):
    w = f' font-weight="{weight}"' if weight else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w} '
            f'font-family="PingFang SC,Microsoft YaHei,sans-serif">{s}</text>')


def rect(x, y, w, h, fill, bd, r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{bd}" stroke-width="1"/>'


# ============ 封面图 1：三快两轨 ============
W, H = 1000, 620
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
     'font-family="PingFang SC,Microsoft YaHei,sans-serif">',
     '<defs><marker id="a1" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">'
     f'<path d="M0,0 L9,4.5 L0,9 z" fill="{C["main"]}"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
s.append(txt(W / 2, 44, "三快两轨：AI 项目的节奏底座", 22, C["text"], weight="700"))
s.append(txt(W / 2, 68, "（内容取自第 1.5 节、第 2 章、第 11 章）", 12, C["sub"]))

# 上半：三个快
s.append(txt(50, 108, "三个快（第 1.5 节）", 15, C["main_tx"], "start", "700"))
fasts = [("需求快", "应用模式随行业与模式\n变化快速变化", "外部推着走"),
         ("决策快", "决定采用新的模式、\n新的工具", "要跟上，就得快"),
         ("交付快", "一个 AI 项目\n两三个月封顶", "不像大型系统那样长期交付")]
for i, (t, d, note) in enumerate(fasts):
    x = 50 + i * 310
    s.append(rect(x, 122, 290, 118, C["main_bg"], C["main_bd"]))
    s.append(txt(x + 145, 152, t, 17, C["main_tx"], "middle", "700"))
    for j, ln in enumerate(d.split("\n")):
        s.append(txt(x + 145, 180 + j * 19, ln, 13, C["text"]))
    s.append(txt(x + 145, 226, note, 12.5, C["sub"]))
s.append(f'<line x1="340" y1="181" x2="356" y2="181" stroke="{C["main"]}" stroke-width="1.6" marker-end="url(#a1)"/>')
s.append(f'<line x1="650" y1="181" x2="666" y2="181" stroke="{C["main"]}" stroke-width="1.6" marker-end="url(#a1)"/>')
s.append(txt(50, 276, "★ 三个快里，只有一个地方可以慢——基础建设", 13.5, C["orange_tx"], "start", "700"))

# 中部：两条轨
s.append(txt(50, 316, "两条轨（第 2 章）", 15, C["main_tx"], "start", "700"))
rails = [("基建轨", "慢变量", ["提前准备", "按季演进"], C["orange_bg"], C["orange_bd"], C["orange_tx"]),
         ("需求轨", "快变量", ["按周/月响应", "价值/可行性两轨打分"], C["green_bg"], C["green_bd"], C["green_tx"])]
for i, (t, k, pts, bg, bd, tx) in enumerate(rails):
    y = 330 + i * 84
    s.append(rect(50, y, 900, 70, bg, bd))
    s.append(txt(80, y + 28, t, 16, tx, "start", "700"))
    s.append(txt(80, y + 50, k, 12.5, C["sub"], "start"))
    for j, p in enumerate(pts):
        s.append(txt(260 + j * 210, y + 40, p, 13.5, C["text"], "middle"))

# 下部：三层要素
s.append(txt(50, 528, "三层要素（第 11 章）", 15, C["main_tx"], "start", "700"))
doms = [("进度管理", "做什么 / 谁 / 何时 / 完成情况"),
        ("问题管理", "源于哪里 / 何时 / 怎么解 / 状态"),
        ("风险管理", "是什么 / 多高 / 会怎样 / 怎么办 / 状态 / 谁负责")]
for i, (t, d) in enumerate(doms):
    x = 50 + i * 310
    s.append(rect(x, 542, 290, 58, C["main_bg"], C["main_bd"]))
    s.append(txt(x + 145, 566, t, 15, C["main_tx"], "middle", "700"))
    s.append(txt(x + 145, 588, d, 11.5, C["sub"]))
s.append("</svg>")
open(OUT + "cover_三快两轨.svg", "w", encoding="utf-8").write("\n".join(s))

# ============ 封面图 2：一张图看懂本书 ============
W2, H2 = 1000, 700
t = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W2} {H2}" width="{W2}" height="{H2}" '
     'font-family="PingFang SC,Microsoft YaHei,sans-serif">',
     f'<rect width="{W2}" height="{H2}" fill="#ffffff"/>']
t.append(txt(W2 / 2, 46, "一张图看懂《AI 项目管理的变革》", 23, C["text"], weight="700"))
t.append(txt(W2 / 2, 72, "（结构取自《详细目录 v3.0》，章节名未改）", 12, C["sub"]))

blocks = [
    ("引言", "AI 项目没有结束，所以管理方式必须先变", 1, C["gray_bg"] if False else C["main_bg"], C["main_bd"], C["main_tx"]),
    ("第一编　为什么旧办法失效", "AI 项目没有结束 · 三个快与两条轨 · 增益型与门槛型 · 业务部门的能力阶梯 · 编排会过时底座不会", 5, C["main_bg"], C["main_bd"], C["main_tx"]),
    ("第二编　怎么选", "需求怎么进来 · 基建合并场景不合并 · 评价指标也会过期", 3, C["green_bg"], C["green_bd"], C["green_tx"]),
    ("第三编　怎么管", "人人皆软件 · 统一底座不等于统一界面 · 核心要素与最小要素集 · 面向 Agent 的说明书 · 多层智能体与逐级汇总", 5, C["green_bg"], C["green_bd"], C["green_tx"]),
    ("第四编　怎么活下来", "从制度到关键指标 · 选一个阻力最小的战场 · 项目不背培训 · 永续治理 · 失误清单（回归复现与假逾期）", 5, C["orange_bg"], C["orange_bd"], C["orange_tx"]),
    ("附录 A~F", "与既有管理框架的对照 · 需求评估表模板 · 核心要素集与最小要素契约 · 指标说明书模板 · 落地自检 20 条 · 术语表", 6, C["red_bg"], C["red_bd"], C["red_tx"]),
]
y = 92
for title, desc, n, bg, bd, tx in blocks:
    h = 74 if n <= 3 else 92
    t.append(rect(70, y, 860, h, bg, bd))
    t.append(txt(92, y + 26, title, 15.5, tx, "start", "700"))
    t.append(txt(92, y + 48, desc, 12.5, C["text"], "start"))
    t.append(txt(910, y + 26, f"{n} 章/节", 12.5, tx, "end"))
    y += h + 14
t.append(txt(W2 / 2, y + 14, "核心命题：AI 时代 PM 的核心能力不是「会用 AI」，而是重新设计责任的交接面", 13, C["orange_tx"], weight="700"))
t.append("</svg>")
open(OUT + "cover_一张图看懂本书.svg", "w", encoding="utf-8").write("\n".join(t))
print("生成 2 张封面图")
