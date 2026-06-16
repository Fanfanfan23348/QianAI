from pathlib import Path
from shutil import copy2

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "competition"
BASE_IMAGE = Path(
    r"C:\Users\zhang\.codex\generated_images"
    r"\019ebc45-9045-79d2-952b-bf2adf74c4be"
    r"\ig_058efed217affb95016a2fb4990b748195a3301f76725a64fd.png"
)
DIAGRAM = OUT_DIR / "黔游智伴_AI项目架构图.png"
DOCX = OUT_DIR / "黔游智伴_项目优势与AI大赛说明.docx"

FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

INK = "153C34"
GREEN = "17634F"
JADE = "3E8D72"
GOLD = "C9A75D"
RED = "B84F3A"
MIST = "F4F2EB"
LIGHT_GREEN = "E8F0EA"
GRAY = "66756F"
WHITE = "FFFFFF"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def centered_text(draw, box, text, text_font, fill, max_width=None):
    x1, y1, x2, y2 = box
    if max_width:
        while text_font.size > 14 and draw.textbbox((0, 0), text, font=text_font)[2] > max_width:
            text_font = font(text_font.size - 1, FONT_BOLD in str(text_font.path))
    bbox = draw.textbbox((0, 0), text, font=text_font)
    x = x1 + (x2 - x1 - (bbox[2] - bbox[0])) / 2
    y = y1 + (y2 - y1 - (bbox[3] - bbox[1])) / 2 - bbox[1]
    draw.text((x, y), text, font=text_font, fill=fill)


def rounded_label(draw, box, text, fill=(244, 242, 235, 235), outline=(23, 99, 79, 100),
                  text_fill=(21, 60, 52, 255), size=24):
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=2)
    centered_text(draw, box, text, font(size, True), text_fill, box[2] - box[0] - 20)


def build_diagram():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source_copy = OUT_DIR / "architecture-concept-source.png"
    copy2(BASE_IMAGE, source_copy)
    image = Image.open(source_copy).convert("RGBA")
    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle((425, 24, 1255, 94), radius=28, fill=(21, 60, 52, 238))
    centered_text(
        draw,
        (425, 24, 1255, 94),
        "黔游智伴：理解游客、理解目的地、生成可执行路线",
        font(34, True),
        (255, 255, 255, 255),
        790,
    )

    rounded_label(draw, (278, 142, 430, 196), "旅行画像")
    rounded_label(draw, (540, 255, 720, 306), "实时天气")
    rounded_label(draw, (758, 255, 940, 306), "地图与距离")
    rounded_label(draw, (998, 255, 1170, 306), "近十日印象")
    rounded_label(draw, (108, 704, 430, 766), "城市级目的地知识库")
    rounded_label(
        draw,
        (730, 634, 960, 696),
        "可解释路线决策",
        fill=(21, 60, 52, 238),
        outline=(201, 167, 93, 220),
        text_fill=(255, 255, 255, 255),
        size=27,
    )
    rounded_label(draw, (1262, 632, 1458, 700), "移动地图行程")

    draw.rounded_rectangle((595, 825, 1088, 905), radius=28, fill=(184, 79, 58, 235))
    centered_text(
        draw,
        (595, 825, 1088, 905),
        "行为反馈 → 权重学习 → 推荐持续进化",
        font(28, True),
        (255, 255, 255, 255),
        455,
    )
    draw.text(
        (40, 900),
        "离线稳定知识 + 每日动态数据 + 受约束大模型增强",
        font=font(19, False),
        fill=(76, 98, 89, 245),
    )

    result = Image.alpha_composite(image, overlay).convert("RGB")
    result.save(DIAGRAM, quality=95)
    return DIAGRAM


def set_cell_fill(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), color)


def set_cell_margins(cell, top=120, start=140, bottom=120, end=140):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color="D8E2DC", size="6"):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = borders.find(qn(f"w:{edge}"))
        if tag is None:
            tag = OxmlElement(f"w:{edge}")
            borders.append(tag)
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), size)
        tag.set(qn("w:color"), color)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_run(run, size=11, bold=False, color=INK, name="Microsoft YaHei"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def add_para(doc, text="", size=11, bold=False, color=INK, align=None, before=0, after=6,
             line=1.15, keep=False):
    p = doc.add_paragraph()
    if text:
        set_run(p.add_run(text), size=size, bold=bold, color=color)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line
    p.paragraph_format.keep_with_next = keep
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), size={1: 17, 2: 13.5, 3: 12}[level], bold=True,
            color={1: GREEN, 2: RED, 3: INK}[level])
    return p


def start_page_heading(doc, text):
    p = add_heading(doc, text, 1)
    p.paragraph_format.page_break_before = True
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.28)
    p.paragraph_format.first_line_indent = Inches(-0.16)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    set_run(p.add_run(text), size=10.7, color=INK)
    return p


def add_number(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.15
    set_run(p.add_run(text), size=10.7, color=INK)
    return p


def add_callout(doc, title, body, fill=LIGHT_GREEN, accent=GREEN):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Inches(6.3)
    cell = table.cell(0, 0)
    set_cell_fill(cell, fill)
    set_cell_margins(cell, top=180, start=220, bottom=180, end=220)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    set_run(p.add_run(title), size=11.5, bold=True, color=accent)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.2
    set_run(p2.add_run(body), size=10.6, color=INK)
    return table


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    set_run(run, size=9, color=GRAY)


def style_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.72)
    section.bottom_margin = Inches(0.72)
    section.left_margin = Inches(0.82)
    section.right_margin = Inches(0.82)
    section.header_distance = Inches(0.34)
    section.footer_distance = Inches(0.34)

    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for level, size, color, before, after in (
        (1, 17, GREEN, 15, 7),
        (2, 13.5, RED, 11, 5),
        (3, 12, INK, 8, 4),
    ):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_run(header.add_run("黔游智伴 QianTour AI  |  AI 大赛项目简报"), size=8.8, bold=True, color=GRAY)
    footer = section.footer.paragraphs[0]
    set_run(footer.add_run("贵州智能旅行决策系统  ·  "), size=8.5, color=GRAY)
    add_page_number(footer)


def add_metric_strip(doc):
    table = doc.add_table(rows=1, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    metrics = [
        ("2000", "L1 POI"),
        ("222", "L2 目的地"),
        ("24", "旅行人格"),
        ("25", "场景题"),
        ("近10日", "动态印象"),
    ]
    for idx, (value, label) in enumerate(metrics):
        cell = table.cell(0, idx)
        cell.width = Inches(1.26)
        set_cell_fill(cell, INK if idx in (0, 2, 4) else GREEN)
        set_cell_margins(cell, top=125, start=80, bottom=125, end=80)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        set_run(p.add_run(value), size=16, bold=True, color=WHITE)
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(0)
        set_run(p2.add_run(label), size=8.2, color=WHITE)
    return table


def add_comparison_table(doc):
    rows = [
        ("能力", "通用大模型问答", "传统旅游平台", "黔游智伴"),
        ("用户理解", "依赖一次文字描述", "筛选与猜你喜欢", "旅行人格连续画像 + 显式约束"),
        ("目的地知识", "可能过时或产生幻觉", "榜单与商家内容", "城市级 L1/L2 数据底座"),
        ("路线执行", "多为文字建议", "偏单景点与商品", "酒店往返、多日地图排程"),
        ("近期体验", "搜索结果不稳定", "评论多、阅读成本高", "后台每日聚合近十日主题"),
        ("稳定与解释", "依赖模型输出", "推荐逻辑不透明", "算法负责事实，大模型负责表达"),
    ]
    table = doc.add_table(rows=len(rows), cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [1.08, 1.67, 1.67, 2.08]
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            cell = table.cell(r, c)
            cell.width = Inches(widths[c])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if r == 0:
                set_cell_fill(cell, INK)
            elif c == 3:
                set_cell_fill(cell, LIGHT_GREEN)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 or c == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            set_run(p.add_run(text), size=8.7 if r else 9.2, bold=(r == 0 or c == 3),
                    color=WHITE if r == 0 else INK)
    set_repeat_table_header(table.rows[0])
    set_table_borders(table)
    return table


def build_doc(diagram_path):
    doc = Document()
    style_document(doc)

    add_para(doc, "AI COMPETITION PROJECT BRIEF", size=9.5, bold=True, color=GOLD,
             align=WD_ALIGN_PARAGRAPH.CENTER, before=28, after=14)
    add_para(doc, "黔游智伴", size=30, bold=True, color=INK,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=5)
    add_para(doc, "项目优势、AI 大赛关联与用户反馈学习路径", size=16, bold=True, color=GREEN,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    add_para(
        doc,
        "不是生成一段旅游文案，而是把用户画像、目的地知识、实时环境和空间约束，"
        "转化为可解释、可执行、可持续进化的地图行程。",
        size=11.5,
        color=GRAY,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        after=22,
        line=1.3,
    )
    add_metric_strip(doc)
    add_para(doc, "", after=10)
    doc.add_picture(str(diagram_path), width=Inches(6.5))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_para(doc, "当前以贵阳完成原型验证，产品定位面向贵州省多城市扩展。", size=9.5,
             color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, before=4, after=0)

    start_page_heading(doc, "一、项目最核心的优势")
    add_callout(
        doc,
        "一句话定位",
        "黔游智伴是一套“先理解游客，再理解目的地，最后计算路线”的智能旅行决策系统。",
    )
    advantages = [
        ("1. 自研旅行人格形成传播入口",
         "25 道真实旅行场景题输出 24 种旅行人格。人格代码适合分享传播，后台则保留节奏、体力、规划需求、摄影、美食、文化等连续分数，避免把用户粗暴归入固定模板。"),
        ("2. 城市级目的地数据不是模型记忆",
         "现有贵阳 2000 条 L1 POI 候选池、222 个 L2 独立目的地，并保留坐标、区域、类别、标签、来源和可信度，为推荐提供可治理的数据底座。"),
        ("3. 输出可执行地图路线，而非景点清单",
         "路线尊重日期、每日住宿地、必去景点、同行关系和用户节奏，从酒店出发并返回酒店，同时安排访问顺序、停留时间和交通方式。"),
        ("4. 稳定知识与近期变化分层",
         "离线数据库保存稳定事实和历史认知；后台每日更新近十日游客印象，用户规划时直接读取聚合结果，不需要现场等待爬取。"),
        ("5. 算法负责事实，大模型负责表达",
         "目的地排序、天气权重、距离成本和路线顺序由确定性算法计算；DeepSeek 在受约束结果上补充自然语言理由和玩法建议，降低幻觉对路线正确性的影响。"),
        ("6. 贵阳验证、贵州复制",
         "画像模型、推荐框架、动态印象服务和地图交互可复用。扩展新城市时主要替换目的地数据、城市规则与本地内容来源。"),
    ]
    for title, body in advantages:
        add_heading(doc, title, 2)
        add_para(doc, body, size=10.6, after=5, line=1.22)

    start_page_heading(doc, "二、它与 AI 大赛的直接挂钩")
    add_para(
        doc,
        "本项目不应被介绍成“RAG + 地图 + 大模型 API 的接口拼装”。比赛价值在于："
        "AI 被放进一个真实、复杂、可验证的旅行决策闭环中。",
        size=11.2,
        bold=True,
        color=INK,
        after=12,
        line=1.25,
    )
    competition_points = [
        ("AI 原生产品创新", "自研旅行人格将主观偏好转化为连续特征，直接参与目的地排序与路线密度决策。"),
        ("多源数据融合", "融合 POI、评论、近十日内容、天气、住宿地、地图距离和用户硬约束，而不是依赖单一模型回答。"),
        ("可解释推荐", "每个推荐结果可追溯至兴趣、画像、可信度、天气、距离、同行关系和必去点等信号。"),
        ("受约束生成式 AI", "大模型增强表达，但不能擅自修改路线事实，体现对生成式 AI 风险的工程控制。"),
        ("动态感知能力", "后台每日更新近期游客印象，使系统能感知景点当下的人流、拍照、交通和体验变化。"),
        ("可落地与可扩展", "已有手机 Web App、地图交互、路线 API 和本地数据库，可现场演示；后续可复制到贵州其他城市。"),
    ]
    for title, body in competition_points:
        add_heading(doc, title, 2)
        add_para(doc, body, size=10.6, after=4)
    add_callout(
        doc,
        "答辩时最重要的表达",
        "我们不是让大模型凭记忆推荐贵州，而是先建设可治理的城市知识底座，"
        "再让 AI 在天气、距离、时间和用户约束下完成个性化路线决策。",
        fill="F8EEE9",
        accent=RED,
    )

    start_page_heading(doc, "三、积累用户后能否“反向训练”")
    add_para(
        doc,
        "可以，但更准确的说法是“反馈驱动的推荐学习”，不建议一开始就宣称训练一个新的通用大模型。",
        size=11.2,
        bold=True,
        color=RED,
        after=10,
    )
    add_heading(doc, "第一阶段：先形成可用的行为数据闭环", 2)
    for text in (
        "记录用户对人格测试的完成、跳过与结果修正。",
        "记录景点曝光、点击、收藏、删除、替换、停留时长和路线重新生成。",
        "记录导航启动、到访确认、实际停留、行程完成和满意度评分。",
        "记录不同天气、同行关系、住宿位置下的选择差异。",
    ):
        add_bullet(doc, text)
    add_heading(doc, "第二阶段：学习推荐权重与排序", 2)
    add_para(
        doc,
        "使用匿名化行为样本训练点击率、收藏率、到访率、路线接受率和行程完成率模型。"
        "模型学习的对象首先是目的地排序、天气惩罚、距离容忍和每日密度，而不是直接生成文案。",
        size=10.7,
        line=1.24,
    )
    add_heading(doc, "第三阶段：再做个性化与内容模型优化", 2)
    add_para(
        doc,
        "当样本量足够且已取得用户授权后，可训练人群分层模型、路线重排模型、目的地向量表示，"
        "也可使用经过脱敏和审核的高质量问答数据优化提示词或微调专用小模型。",
        size=10.7,
        line=1.24,
    )
    add_heading(doc, "必须设置的数据边界", 2)
    for text in (
        "默认只采集完成推荐所必需的数据，并提供明确的用户授权和退出机制。",
        "身份、生日、住址等敏感信息应最小化存储；用于训练前必须去标识化或聚合化。",
        "不把未经授权的小红书、携程等平台内容作为模型训练语料，只用于合规的数据分析与事实摘要。",
        "保留人工评估集和离线回放机制，防止模型为了点击率牺牲路线可执行性与安全性。",
    ):
        add_bullet(doc, text)
    add_callout(
        doc,
        "建议对外表述",
        "随着用户增长，系统将从“人工设定权重”升级为“反馈驱动的个性化排序”，"
        "让每一次点击、替换和真实到访都帮助下一次推荐更准确。",
    )

    start_page_heading(doc, "四、项目架构特点")
    doc.add_picture(str(diagram_path), width=Inches(6.5))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_heading(doc, "五层协同", 2)
    layers = [
        ("用户画像层", "旅行人格连续分数、同行关系、日期、住宿地、必去点与自由文本需求。"),
        ("城市知识层", "L1/L2 目的地、属性标签、历史评论、坐标、可信度和路线资格。"),
        ("动态感知层", "天气、地图距离与后台每日更新的近十日游客印象。"),
        ("路线决策层", "加权排序、空间聚类、访问顺序、时间排程、酒店往返与交通建议。"),
        ("体验与学习层", "移动地图行程、目的地详情、用户行为反馈和后续权重学习。"),
    ]
    for title, body in layers:
        add_heading(doc, title, 3)
        add_para(doc, body, size=10.4, after=3)
    add_para(
        doc,
        "架构特点：离线稳定知识保证基本可用；动态数据库提供当下体验；"
        "确定性算法保证路线事实；受约束大模型提升表达；用户反馈形成长期数据壁垒。",
        size=10.8,
        bold=True,
        color=GREEN,
        before=8,
        line=1.25,
    )

    start_page_heading(doc, "五、与常见方案相比")
    add_comparison_table(doc)
    add_heading(doc, "真正可形成壁垒的部分", 1)
    for text in (
        "目的地数据治理能力：不是简单抓取，而是从候选池到独立目的地、属性、可信度和评论映射的持续维护。",
        "旅行画像与真实行为之间的映射：人格只是入口，长期价值来自画像分数能否预测路线接受和真实到访。",
        "路线反馈数据：用户删除了什么、替换了什么、最终去了哪里，比单纯聊天记录更适合优化旅行推荐。",
        "城市级动态体验数据库：稳定积累后可以形成贵州目的地近期变化的结构化时间序列。",
    ):
        add_bullet(doc, text)

    start_page_heading(doc, "六、比赛展示建议")
    demo_steps = [
        "用 20 秒讲清痛点：榜单同质、评论过载、路线不落地、近期信息变化快。",
        "展示旅行人格测试结果，强调人格是连续画像入口，不是娱乐标签。",
        "填写日期、同行关系、每日住宿地和必去景点，说明这些是路线硬约束。",
        "生成路线，重点展示酒店出发与返回、天气、地图路径、每日交通和停留时间。",
        "点击一个目的地，展示来自后台数据库的近十日主题和评论证据。",
        "最后展示架构图，说明算法、大模型、动态数据与用户反馈如何形成闭环。",
    ]
    for step in demo_steps:
        add_number(doc, step)
    add_heading(doc, "评委可能追问的回答", 2)
    qas = [
        ("这是不是一个 AI 套壳？",
         "不是。大模型只负责受约束的语言增强，核心路线由目的地数据、用户画像、天气、距离和时间算法共同计算。"),
        ("为什么需要旅行人格？",
         "它把难以描述的旅行偏好转化为可计算的连续特征，同时提供用户愿意完成和分享的低门槛入口。"),
        ("数据量不够怎么训练？",
         "早期先用规则和可解释权重保证可用，积累反馈后训练排序模型，并通过离线评估和 A/B 测试逐步替换权重。"),
        ("能否扩展到贵州全省？",
         "技术框架可复用，但必须为每座城市建立独立目的地数据、规则和内容更新管线，不能只改城市名称。"),
    ]
    table = doc.add_table(rows=len(qas), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, (question, answer) in enumerate(qas):
        for j, text in enumerate((question, answer)):
            cell = table.cell(i, j)
            cell.width = Inches(2.05 if j == 0 else 4.45)
            set_cell_margins(cell, top=150, start=170, bottom=150, end=170)
            set_cell_fill(cell, LIGHT_GREEN if j == 0 else "FAFBF8")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            set_run(p.add_run(text), size=9.5, bold=(j == 0), color=GREEN if j == 0 else INK)
    set_table_borders(table)

    add_para(doc, "", after=4)
    add_callout(
        doc,
        "最终结论",
        "黔游智伴的比赛竞争力，不在于调用了多少 API，而在于它把 AI、城市数据、实时环境、"
        "空间规划和用户反馈组织成一个可现场演示、可解释、可扩展的旅行决策系统。",
        fill="F8EEE9",
        accent=RED,
    )

    for section in doc.sections:
        section.top_margin = Inches(0.72)
        section.bottom_margin = Inches(0.72)
        section.left_margin = Inches(0.82)
        section.right_margin = Inches(0.82)

    doc.core_properties.title = "黔游智伴：项目优势与AI大赛说明"
    doc.core_properties.subject = "项目优势、AI大赛关联、反馈学习与技术架构"
    doc.core_properties.author = "黔游智伴项目组"
    doc.save(DOCX)
    return DOCX


if __name__ == "__main__":
    diagram = build_diagram()
    document = build_doc(diagram)
    print(diagram)
    print(document)
