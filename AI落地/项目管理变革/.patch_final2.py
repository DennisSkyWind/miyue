#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补齐 3 处未命中"""
B = "miyue/AI落地/项目管理变革/正文/"

p = B + "附录C_核心要素集与最小要素契约模板.md"
t = open(p, encoding="utf-8").read()
old = ('> ★ **对外口径**：**三域 17 项**（进度 7 + 问题 4 + 风险 6）。"进度 7 + 问题 4 = 11 项"是 2026-11-10 风险域并入**之前**的旧口径，书中不再使用。')
new = ('> ★ **对外口径（已定，2026-11-19）**：**三域 17 项**（进度 7 + 问题 4 + 风险 6）。'
       '"进度 7 + 问题 4 = 11 项"是 2026-11-10 风险域并入**之前**的旧口径，书中不再使用；'
       '抽象层的"三域四问"是**语义说明**，不是字段计数。')
if old in t:
    t = t.replace(old, new); print("  ok 附录C 对外口径")
else:
    print("  miss 附录C")
open(p, "w", encoding="utf-8").write(t)

p = B + "附录A_与既有管理框架的对照.md"
t = open(p, encoding="utf-8").read()
old = ('1. **DORA 已是 5 项指标，不是 4 项**。官方现在的口径是：吞吐侧 3 项（Change Lead Time、Deployment Frequency、Failed Deployment Recovery Time）+ 不稳定侧 2 项（Change Fail Rate、Deployment Rework Rate）。早期流传的"四把钥匙"是历史版本（官方页面明确写了"shifting from the original four keys to the current five-metric model"）。')
new = ('1. **DORA 现为 5 项指标**（吞吐侧 3 项：Change Lead Time / Deployment Frequency / Failed Deployment Recovery Time；不稳定侧 2 项：Change Fail Rate / Deployment Rework Rate）；早期流传的"四把钥匙"是历史版本（官方页面明确写了 shifting from the original four keys to the current five-metric model）。')
if old in t:
    t = t.replace(old, new); print("  ok 附录A DORA 脚注")
else:
    print("  miss 附录A DORA")
open(p, "w", encoding="utf-8").write(t)
