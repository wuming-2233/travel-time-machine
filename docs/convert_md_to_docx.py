"""将 改进清单_grill-session.md 转换为 Word 文档"""
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import re
import os

SRC = os.path.join(os.path.dirname(__file__), "改进清单_grill-session.md")
DST = os.path.join(os.path.dirname(__file__), "改进清单_grill-session.docx")

with open(SRC, "r", encoding="utf-8") as f:
    lines = f.readlines()

doc = Document()

# ── 样式 ──
style = doc.styles["Normal"]
style.font.name = "Microsoft YaHei"
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.35
# 东亚字体回退
style.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

for level in range(1, 5):
    h = doc.styles[f"Heading {level}"]
    h.font.name = "Microsoft YaHei"
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    if level == 1:
        h.font.size = Pt(20)
        h.font.color.rgb = RGBColor(0x1A, 0x1A, 0x18)
    elif level == 2:
        h.font.size = Pt(16)
        h.font.color.rgb = RGBColor(0x1A, 0x1A, 0x18)
    elif level == 3:
        h.font.size = Pt(13)
        h.font.color.rgb = RGBColor(0x78, 0x77, 0x74)

# ── 解析状态机 ──
i = 0
in_code_block = False
code_lines = []
in_table = False
table_rows = []

def flush_code():
    global code_lines
    if code_lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.style = doc.styles["Normal"]
        for line in code_lines:
            run = p.add_run(line + "\n")
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        # 底部留一点间距
        spacer = doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        code_lines = []

def flush_table():
    global table_rows
    if not table_rows:
        return
    # 计算列数
    cols = max(len(r) for r in table_rows)
    tbl = doc.add_table(rows=len(table_rows), cols=cols)
    tbl.style = "Light Grid Accent 1"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(table_rows):
        for ci, cell_text in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = cell_text
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.size = Pt(10)
                    run.font.name = "Microsoft YaHei"
                    run.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    doc.add_paragraph()  # 表后空行
    table_rows = []

def add_paragraph_with_format(text):
    """解析行内格式：**粗体**、`代码`、普通文本"""
    p = doc.add_paragraph()
    # 正则匹配 **text** 和 `text`
    pattern = re.compile(r"(\*\*(.+?)\*\*|`(.+?)`|\[(.+?)\]\(.+?\))")
    parts = pattern.split(text)
    # re.split 返回 [full, group1_type, group1_content, group2_type, group2_content, ...]
    # 我们改用更简单的方式
    _render_text(p, text)

def _render_text(p, text):
    """逐字符解析 **bold** 和 `code` 和普通文本"""
    i = 0
    remaining = text
    while remaining:
        # **bold**
        bm = re.match(r"\*\*(.+?)\*\*", remaining)
        if bm:
            run = p.add_run(bm.group(1))
            run.bold = True
            run.font.name = "Microsoft YaHei"
            run.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
            remaining = remaining[bm.end():]
            continue
        # `code`
        cm = re.match(r"`([^`]+)`", remaining)
        if cm:
            run = p.add_run(cm.group(1))
            run.font.name = "Consolas"
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0xC7, 0x25, 0x4E)
            remaining = remaining[cm.end():]
            continue
        # link [text](url)
        lm = re.match(r"\[(.+?)\]\((.+?)\)", remaining)
        if lm:
            run = p.add_run(lm.group(1))
            run.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
            run.underline = True
            remaining = remaining[lm.end():]
            continue
        # emoji 和普通字符
        run = p.add_run(remaining[0])
        run.font.name = "Microsoft YaHei"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        remaining = remaining[1:]
    p.paragraph_format.space_after = Pt(6)

def add_code_paragraph(code_text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    run = p.add_run(code_text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

while i < len(lines):
    line = lines[i].rstrip()

    # 代码块
    if line.startswith("```"):
        if in_code_block:
            flush_code()
            in_code_block = False
        else:
            in_code_block = True
        i += 1
        continue

    if in_code_block:
        code_lines.append(line)
        i += 1
        continue

    # 表格检测
    if line.startswith("|") and line.endswith("|"):
        if not in_table:
            in_table = True
            table_rows = []
        # 跳过分隔行 (|---|---|)
        if re.match(r"^\|[\s\-:|]+\|$", line):
            i += 1
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        table_rows.append(cells)
        i += 1
        continue
    else:
        if in_table:
            flush_table()
            in_table = False

    # 空行
    if not line:
        doc.add_paragraph()
        i += 1
        continue

    # 标题
    if line.startswith("# "):
        flush_code()
        doc.add_heading(line[2:], level=1)
    elif line.startswith("## "):
        flush_code()
        doc.add_heading(line[3:], level=2)
    elif line.startswith("### "):
        flush_code()
        doc.add_heading(line[4:], level=3)
    elif line.startswith("#### "):
        flush_code()
        doc.add_heading(line[5:], level=4)
    elif line.startswith("> "):
        # 引用块
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1)
        run = p.add_run(line[2:])
        run.italic = True
        run.font.color.rgb = RGBColor(0x78, 0x77, 0x74)
        run.font.name = "Microsoft YaHei"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    elif line.startswith("- ") or line.startswith("* "):
        p = doc.add_paragraph(style="List Bullet")
        p.clear()
        _render_text(p, line[2:])
    elif re.match(r"^\d+\.\s", line):
        p = doc.add_paragraph(style="List Number")
        p.clear()
        _render_text(p, re.sub(r"^\d+\.\s", "", line))
    else:
        add_paragraph_with_format(line)

    i += 1

# 收尾
flush_code()
flush_table()

# ── 页面设置 ──
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(3)

doc.save(DST)
print(f"[OK] Generated: {DST}")
