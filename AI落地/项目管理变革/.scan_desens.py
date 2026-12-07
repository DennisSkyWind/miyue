import glob, re, os
B = "miyue/AI落地/项目管理变革/正文/"
WORDS = ["作者", "作者", "家人", "某技术数据团队", "某医药企业", "某医药企业", "某医药企业", "某医药企业", "某科技企业",
         "某医药企业", "某医药企业", "即时通讯工具", "CoPaw", "QwenPaw", "家人", "家人", "家人",
         "数学与统计", "营销助手", "日报系统", "合同智审", "印章识别",
         "项目管理小助手", "协同办公", "投资系统", "报销系统"]
hits = {}
for f in sorted(glob.glob(B + "*.md")):
    t = open(f, encoding="utf-8").read()
    for w in WORDS:
        n = t.count(w)
        if n:
            hits.setdefault(w, []).append((os.path.basename(f), n))
for w, v in hits.items():
    print(f"{w:12s} {sum(n for _, n in v):3d}  " + "; ".join(f"{a}({b})" for a, b in v))
print("--- 章节内出现的人名/公司名模式 ---")
for f in sorted(glob.glob(B + "*.md")):
    t = open(f, encoding="utf-8").read()
    for m in re.finditer(r"[一-鿿]{2,4}(公司|集团|银行|事业部|中心|部门)", t):
        pass


def load_local_watchlist():
    """本地敏感词检查表：真实值只存在仓库根的不入库文件里，脚本本身不含真值。"""
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):                       # 往上找仓库根
        p = os.path.join(here, ".sensitive_watchlist.json")
        if os.path.exists(p):
            try:
                return json.load(open(p, encoding="utf-8"))
            except Exception:
                return []
        here = os.path.dirname(here)
    return []
