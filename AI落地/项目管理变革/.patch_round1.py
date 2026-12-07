#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""附录 A~F 第二遍校订 · 机械可修项批量修正（事实错误 / 编号错误 / 口径矛盾 / 体例）"""
import io, sys

def patch(path, pairs):
    p = "miyue/AI落地/项目管理变革/正文/" + path
    t = open(p, encoding="utf-8").read()
    for old, new in pairs:
        if old not in t:
            print(f"  ⚠️ 未命中：{path} :: {old[:40]}")
            continue
        t = t.replace(old, new)
    open(p, "w", encoding="utf-8").write(t)
    print(f"  ✓ {path}")


# ---------------- 附录 A ----------------
patch("附录A_与既有管理框架的对照.md", [
    # A.0 声明加例外
    ("> ★ 本附录的第三方描述**全部来自公开官方资料**，不引用二手转述；每节末尾列出处。核实时间：2026-11-18。",
     "> ★ 本附录的第三方框架描述**来自公开官方资料**，不引用二手转述；每节末尾列出处。核实时间：2026-11-18。\n> 说明：其中 **TOAD** 与**传统阶段式管理**两行未能抓到官方出处，已单独标注 ⚠️，其余各节均以官方页面为准。"),
    # TOAD 清单编号 Q3 → Q9
    ("正文只写阶段含义、不写书名细节（见确认清单 Q3）",
     "正文只写阶段含义、不写书名细节（见书末《待确认与勘误》Q9）"),
    ("因此本节**只写阶段含义，不写书名、作者与年份**（见确认清单 Q3）。",
     "因此本节**只写阶段含义，不写书名、作者与年份**（见书末《待确认与勘误》Q9）。"),
    ("> 出处：⚠️ 待确认清单 Q3）*",
     "> 出处：⚠️ 待核实（见书末《待确认与勘误》Q9）*"),
    # 一期 vs 二期待答编号
    ("### ⚠️ 待作者校对的 5 处（一期侧的空白较多，已并入确认清单 Q4~Q8）",
     "### ⚠️ 待作者校对的 5 处（一期侧的空白较多，已并入书末《待确认与勘误》Q5~Q8）"),
    # DoD 承诺口径
    ('2. **Scrum 的"完成定义（Definition of Done）"不是三个工件之一**。官方三工件是 Product Backlog、Sprint Backlog、Increment；DoD 是"Sprint Backlog 的承诺基础"与"Increment 的完成标准"，它不占用工件名额，但 Sprint Planning 会参考它。',
     '2. **Scrum 的"完成定义（Definition of Done）"不是三个工件之一**。官方三工件是 Product Backlog、Sprint Backlog、Increment。官方的三个**承诺**分别是：Product Backlog → Product Goal、Sprint Backlog → Sprint Goal、Increment → Definition of Done。也就是说 **DoD 是 Increment 的承诺（完成标准）**，它不占用工件名额，但 Sprint Planning 会参考它。'),
    ("- **Sprint Goal**：Sprint 的单一目标；**Sprint Backlog 的承诺**是 Sprint Goal；**Increment 的完成标准**是 Definition of Done",
     "- **Sprint Goal**：Sprint 的单一目标；**Sprint Backlog 的承诺**是 Sprint Goal；**Increment 的承诺（完成标准）**是 Definition of Done"),
    # 三支柱口径
    ("- **三个不可协商要素**：经验性过程控制（Empirical Process Control）、Sprint Goal、迭代增量（Iterative Incremental Approach）",
     "- **三支柱**：透明（Transparency）、检视（Inspection）、适应（Adaptation）；官方另讲三条**不可协商要素**：经验性过程控制（Empirical Process Control）、Sprint Goal、迭代增量（Iterative Incremental Approach）\n  - ★ 说明：「三支柱／三工件／五事件／三责任」是官方表述；「不可协商要素」虽是官方术语，但把它与前两者并列成一套“三要素”，是**本书的归纳写法**，不是官方提法"),
    # Essential SAFe 译名
    ("**Essential SAFe（最小要素集）**", "**Essential SAFe（最小配置）**"),
    # PI 全称
    ("- **双层节奏**：**PI（Program Increment，程序增量）** 与其下的 **Iteration（迭代，固定长度时间盒）**",
     "- **双层节奏**：**PI（Planning Interval，规划区间）** 与其下的 **Iteration（迭代，固定长度时间盒）**"),
    # DORA 结论口径
    ("**结论**：DORA 是**度量思路的来源**，本书把它扩展到 AI 场景，并加上\"指标也要被治理\"这一层。",
     "**结论**：本书的度量思路与 DORA **高度相近、可借鉴**（本书并非源自 DORA），并在此基础上加上\"指标也要被治理\"这一层。"),
    ("——**这五条我们几乎原样踩过或正在防（第 18 章）**",
     "——**官方共列出 7 项常见误用，我们几乎原样踩过或正在防的是其中 5 项（第 18 章）**"),
    # 抽取式聚合 → 正文用词
    ("★ **抽取式聚合**：汇总智能体从各子系统抽要素", "★ **异构汇总（抽取）**：汇总智能体从各子系统抽取要素"),
    # 内部编号外露
    ("见确认清单 Q9", "见书末《待确认与勘误》Q9"),
])

# ---------------- 附录 B ----------------
patch("附录B_需求评估表模板.md", [
    ("**第 6.4 节**", "**第 6.5 节、第 7 章**"),
    ("160 个需求筛到 **50 多个**", "160 个需求筛到 **六七十**，再收敛到 **10**（送高层拍定）、**8**（合并后）"),
])

# ---------------- 附录 F ----------------
patch("附录F_术语表.md", [
    ("★ **抽取式聚合** | 不改各子系统的表结构，由汇总智能体按最小要素抽取、聚合（第 10.4 节）",
     "★ **异构汇总（抽取）** | 不改各子系统的表结构，由汇总智能体按最小要素抽取、聚合（第 10.4 节）"),
])

print("done")
