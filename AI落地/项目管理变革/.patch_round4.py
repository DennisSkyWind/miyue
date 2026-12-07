import io
B = "miyue/AI落地/项目管理变革/"

def fix(rel, pairs):
    p = B + rel
    t = open(p, encoding="utf-8").read()
    for o, n in pairs:
        if o not in t:
            print("  miss:", rel, o[:30])
            continue
        t = t.replace(o, n)
    open(p, "w", encoding="utf-8").write(t)
    print("  ok:", rel)

fix("正文/附录B_需求评估表模板.md", [
    ("R2-Q08", "R2-Q8"),
    ("# 附录 B　需求评估表模板（需求评估模板）", "# 附录 B　需求评估表模板"),
])
fix("正文/附录A_与既有管理框架的对照.md", [
    ("需求评估表", "需求评估表模板"),
])
