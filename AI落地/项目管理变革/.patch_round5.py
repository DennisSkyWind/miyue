B = "miyue/AI落地/项目管理变革/"
import re

# ---- 附录A：A.8 二期关键指标字段数与附录C 对齐（6 → 7，注明含"开始时间"）----
p = B + "正文/附录A_与既有管理框架的对照.md"
t = open(p, encoding="utf-8").read()
old = "任务内容/负责人/预计与实际起止时间"
if old in t:
    t = t.replace(old, "任务内容/负责人/预计与实际起止时间 + 开始时间（共 7 项，对外口径见附录 C）")
    print("  ok: 附录A A.8 字段数")
else:
    print("  miss: A.8 字段数")
open(p, "w", encoding="utf-8").write(t)

# ---- 详细目录：附录状态与说明更新 ----
p = B + "详细目录_v2.0.md"
t = open(p, encoding="utf-8").read()
for o, n in [
    ("附录 A | 外部框架对照", "附录 A | 与既有管理框架的对照"),
]:
    if o in t:
        t = t.replace(o, n)
        print("  ok: 目录命名")
    else:
        print("  miss: 目录命名", o)
open(p, "w", encoding="utf-8").write(t)
