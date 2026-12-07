p = "miyue/AI落地/项目管理变革/.patch_body2.py"
lines = open(p, encoding="utf-8").read().split("\n")
new_line = (
    '    ("| **成员级助手（含组长/组级小助手）** | 每人一个；组长另有一个组级小助手 | '
    '接任务、报完成、提交自己的任务清单；组长汇总本组 | '
    '★ 权限细则是作者推论，待确认（本章只给“成员向智能体提交、项目级智能体可访问本项目数据底座”这一层） |"),'
)
for i, l in enumerate(lines):
    if l.strip().startswith('("| **成员级助手**'):
        lines[i] = new_line
        print("replaced line", i + 1)
open(p, "w", encoding="utf-8").write("\n".join(lines))
