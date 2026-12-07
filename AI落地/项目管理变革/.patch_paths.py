#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修：合订本图片路径 / HTML 构建跳过 markdown 图片行"""
B = "miyue/AI落地/项目管理变革/"

# 1) 合订本：正文里的 ../图版/ 改为 图版/
p = B + ".build_review.py"
s = open(p, encoding="utf-8").read()
if '"../图版/"' not in s:
    s = s.replace('    body = re.sub(r"^#\\s+.+\\n", "", body, count=1, flags=re.M)',
                  '    body = re.sub(r"^#\\s+.+\\n", "", body, count=1, flags=re.M)\n'
                  '    body = body.replace("../图版/", "图版/")')
    open(p, "w", encoding="utf-8").write(s)
    print("patched build_review: 路径")
else:
    print("build_review 已处理")

# 2) HTML 构建：跳过 "![图" 的 markdown 图片行
p = B + ".build_final.py"
s = open(p, encoding="utf-8").read()
old = '''        if st.startswith(">"):
            if in_ul:
                out.append("</ul>"); in_ul = False
            out.append(f'<blockquote>{inline(st.lstrip("> "))}</blockquote>'); i += 1; continue'''
new = '''        if st.startswith(">"):
            if st.startswith("> ![图"):
                i += 1; continue
            if in_ul:
                out.append("</ul>"); in_ul = False
            out.append(f'<blockquote>{inline(st.lstrip("> "))}</blockquote>'); i += 1; continue'''
if old in s:
    s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("patched build_final: 跳过图片行")
else:
    print("build_final 已处理")
