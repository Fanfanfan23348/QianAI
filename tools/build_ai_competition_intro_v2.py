from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from build_competition_materials import (
    GOLD,
    GRAY,
    GREEN,
    INK,
    LIGHT_GREEN,
    RED,
    WHITE,
    add_bullet,
    add_callout,
    add_heading,
    add_number,
    add_page_number,
    add_para,
    set_cell_fill,
    set_cell_margins,
    set_run,
    set_table_borders,
)


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "competition"
OUTPUT = OUT_DIR / "黔游智伴_AI大赛项目介绍_新版.docx"
ARCH = OUT_DIR / "黔游智伴_AI项目架构图.png"
ATLAS = OUT_DIR / "黔游智伴_24种旅行人格图鉴_4K.png"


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
    set_run(header.add_run("黔游智伴 QianTour AI  |  AI 大赛项目介绍"), size=8.8, bold=True, color=GRAY)
    footer = section.footer.paragraphs[0]
    set_run(footer.add_run("先理解游客，再规划贵州  ·  "), size=8.5, color=GRAY)
    add_page_number(footer)


def start_page(doc, title):
    p = add_heading(doc, title, 1)
    p.paragraph_format.page_break_before = True
    return p


def add_three_columns(doc):
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    content = [
        ("01", "主动获得旅行偏好", "用人格测试降低表达门槛，让用户愿意主动提供节奏、体力、兴趣和规划习惯。"),
        ("02", "AI 生成可执行路线", "把需求、天气、地图、住宿地、交通与近期体验共同转化为每天真正走得通的行程。"),
        ("03", "人格社区持续进化", "沉淀不同人格的收藏、替换和到访偏好，形成社区标签并反向优化推荐。"),
    ]
    for idx, (number, title, body) in enumerate(content):
        cell = table.cell(0, idx)
        cell.width = Inches(2.08)
        set_cell_fill(cell, INK if idx == 1 else LIGHT_GREEN)
        set_cell_margins(cell, top=210, start=180, bottom=210, end=180)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(5)
        set_run(p.add_run(number), size=16, bold=True, color=GOLD if idx == 1 else RED)
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(8)
        set_run(p2.add_run(title), size=11.5, bold=True, color=WHITE if idx == 1 else GREEN)
        p3 = cell.add_paragraph()
        p3.paragraph_format.space_after = Pt(0)
        p3.paragraph_format.line_spacing = 1.2
        set_run(p3.add_run(body), size=9.5, color=WHITE if idx == 1 else INK)
    return table


def add_ai_table(doc):
    rows = [
        ("大模型能力", "在黔游智伴中的作用", "用户得到的结果"),
        ("自然语言理解", "理解“想轻松一点但必须去甲秀楼”等复合、模糊甚至矛盾的需求", "不必学习复杂筛选器"),
        ("工具调用与信息整合", "协调人格画像、天气、地图、住宿、目的地知识和近期印象", "一个入口完成多源决策"),
        ("受约束行程生成", "在日期、时间、距离、必去点等约束下组织每日行程", "路线不是空泛攻略"),
        ("评论主题总结", "从近期公开内容中提炼拥挤、拍照、交通、体验等高频主题", "快速理解景点当下状态"),
        ("个性化解释", "按不同人格的表达偏好解释推荐理由、玩法重点和注意事项", "建议更像为自己定制"),
        ("对话式调整", "理解“第二天太累”“换掉这个景点”等反馈并重新规划", "路线可以持续修改"),
    ]
    table = doc.add_table(rows=len(rows), cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [1.35, 3.25, 1.9]
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            cell = table.cell(r, c)
            cell.width = Inches(widths[c])
            set_cell_margins(cell, top=130, start=140, bottom=130, end=140)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if r == 0:
                set_cell_fill(cell, INK)
            elif c == 0:
                set_cell_fill(cell, LIGHT_GREEN)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 or c == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            set_run(
                p.add_run(text),
                size=8.8 if r else 9.2,
                bold=(r == 0 or c == 0),
                color=WHITE if r == 0 else INK,
            )
    set_table_borders(table)
    return table


def add_feedback_flow(doc):
    steps = [
        ("人格测试", "获得初始旅行偏好"),
        ("AI 推荐", "生成第一版行程"),
        ("用户行为", "点击、收藏、删除、替换"),
        ("真实反馈", "导航、到访、停留、评分"),
        ("社区标签", "不同人格喜欢什么"),
        ("算法学习", "下一次推荐更准确"),
    ]
    table = doc.add_table(rows=1, cols=len(steps))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for idx, (title, body) in enumerate(steps):
        cell = table.cell(0, idx)
        cell.width = Inches(1.04)
        set_cell_fill(cell, INK if idx in (1, 5) else LIGHT_GREEN)
        set_cell_margins(cell, top=135, start=70, bottom=135, end=70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        set_run(p.add_run(title), size=9.2, bold=True, color=WHITE if idx in (1, 5) else GREEN)
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(0)
        set_run(p2.add_run(body), size=7.8, color=WHITE if idx in (1, 5) else INK)
    return table


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    style_document(doc)

    add_para(doc, "AI COMPETITION PROJECT INTRODUCTION", size=9.5, bold=True, color=GOLD,
             align=WD_ALIGN_PARAGRAPH.CENTER, before=26, after=14)
    add_para(doc, "黔游智伴", size=30, bold=True, color=INK,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=5)
    add_para(doc, "先理解游客，再规划贵州", size=17, bold=True, color=GREEN,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    add_para(
        doc,
        "通过旅行人格主动获得用户偏好，由大模型理解需求并协调天气、地图、目的地知识和近期游客体验，"
        "生成可执行的个性化路线；再通过人格社区反馈让推荐持续进化。",
        size=11.5,
        color=GRAY,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        after=22,
        line=1.3,
    )
    add_three_columns(doc)
    add_para(doc, "", after=8)
    doc.add_picture(str(ARCH), width=Inches(6.4))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    start_page(doc, "一、我们解决的三个关键问题")
    add_heading(doc, "1. 用户数据很难获得，但人格测试让用户愿意主动表达", 2)
    add_para(
        doc,
        "旅游偏好往往藏在日常选择中。用户很难直接回答自己适合什么路线，却愿意完成类似 MBTI、"
        "SBTI 的人格测试并分享结果。黔游智伴用 25 道真实旅行场景题，把“喜欢怎样旅行”变成"
        "一套低门槛、可传播、可计算的旅行画像。",
        size=10.8,
        line=1.25,
    )
    for text in (
        "用户得到有趣、易传播的人格代码和人物形象。",
        "系统获得行程节奏、体力、规划性、美食、摄影、文化、小众探索和天气适应等偏好。",
        "用户不想测试时可以跳过，正常使用路线规划，避免人格测试成为门槛。",
    ):
        add_bullet(doc, text)

    add_heading(doc, "2. 普通攻略告诉用户去哪里，我们的 AI 计算怎样去", 2)
    add_para(
        doc,
        "系统不仅推荐景点，还会结合具体日期、每日住宿位置、同行关系、用户指定景点、天气、"
        "交通和景点之间的空间关系，组织每天的访问顺序、停留时间、交通方式和酒店往返。",
        size=10.8,
        line=1.25,
    )
    for text in (
        "天气变化会影响室内外目的地的推荐优先级。",
        "住宿位置会影响每天从哪里出发、晚上回到哪里，以及路线是否绕行。",
        "不同人格会影响每日密度、时间精确度、景点类型和建议表达方式。",
        "近期游客印象会帮助用户理解景点这几天的拥挤、拍照、交通和体验变化。",
    ):
        add_bullet(doc, text)

    add_heading(doc, "3. 人格不是一次性结果，而是社区与数据飞轮的入口", 2)
    add_para(
        doc,
        "当用户逐渐增加，系统可以观察不同人格真实喜欢什么。例如 RUSH 人格最常把哪些地方放在"
        "第一站，FOOD 人格收藏哪些小吃街，SNAP 人格在哪些地点停留和拍照更久。",
        size=10.8,
        line=1.25,
    )
    add_callout(
        doc,
        "社区标签示例",
        "“78% 的 RUSH 用户把这里作为上午第一站”　“SNAP 用户最常收藏的日落机位”　"
        "“CHIL 用户平均停留时间最长的古镇”。",
        fill="F8EEE9",
        accent=RED,
    )

    start_page(doc, "二、大模型是项目的智能中枢")
    add_para(
        doc,
        "黔游智伴不是在路线计算完成后简单调用大模型润色文案。大模型贯穿需求理解、信息整合、"
        "工具协调、路线解释、评论总结和对话修改，是连接用户与旅行决策系统的智能中枢。",
        size=11.2,
        bold=True,
        line=1.25,
        after=12,
    )
    add_ai_table(doc)
    add_heading(doc, "为什么不让大模型独立决定全部路线", 2)
    add_para(
        doc,
        "大模型擅长理解语言、归纳信息和生成解释，但对准确距离、天气事实、营业时间和路线顺序仍需要"
        "外部数据与规则约束。因此系统采用“数据与算法保证可执行，大模型负责理解、协调与表达”的方式，"
        "兼顾 AI 能力和结果可靠性。",
        size=10.7,
        line=1.25,
    )
    add_callout(
        doc,
        "AI 大赛表达",
        "我们不是把贵州旅游资料塞进聊天机器人，而是让大模型成为旅行决策智能体："
        "它理解人、调用工具、读取城市变化、组织路线，并能根据用户反馈继续调整。",
    )

    start_page(doc, "三、AI 行程决策的具体优势")
    advantages = [
        ("理解复杂需求",
         "用户可以说“带父母、少走路、住在观山湖、想吃酸汤但必须去甲秀楼”。大模型先拆解其中的同行、体力、住宿、兴趣和必去约束。"),
        ("融合实时环境",
         "系统读取具体日期的天气和地图信息。雨天优先考虑更适合的目的地，路线同时考虑住宿往返和景点之间的实际空间关系。"),
        ("形成多日完整行程",
         "不是推荐若干热门景点，而是安排每天从住宿地出发、按顺序游玩、合理停留并返回住宿地。"),
        ("解释推荐原因",
         "每个目的地为什么适合该用户、为什么安排在这一天、天气和近期游客体验有什么影响，都可以被清楚说明。"),
        ("支持自然语言修改",
         "用户不需要重新填写全部表单，只要说“第二天轻松一点”“换掉博物馆”“晚上想逛夜市”，系统即可理解并重排。"),
        ("保持可用与可信",
         "即使大模型或部分外部服务暂时不可用，基础路线规划仍可运行；大模型也不能凭空修改已经确认的天气与路线事实。"),
    ]
    for title, body in advantages:
        add_heading(doc, title, 2)
        add_para(doc, body, size=10.6, after=4, line=1.22)

    start_page(doc, "四、人格社区如何反向训练算法")
    add_para(
        doc,
        "这里的“反向训练”更准确地说，是用用户行为持续训练和优化推荐模型。人格提供初始画像，"
        "真实行为则验证这个画像是否准确。",
        size=11.1,
        bold=True,
        color=RED,
        after=12,
    )
    add_feedback_flow(doc)
    add_heading(doc, "系统可以学习哪些信号", 2)
    for text in (
        "用户看过、点击、收藏和分享了哪些目的地。",
        "用户从路线中删除或替换了哪些目的地，以及替换成了什么。",
        "用户是否启动导航、真正到访、停留多久、是否完成整条路线。",
        "同一人格在不同天气、同行关系、住宿位置下的选择差异。",
        "用户对路线密度、交通时间、玩法建议和整体满意度的评分。",
    ):
        add_bullet(doc, text)
    add_heading(doc, "最终形成的人格社区能力", 2)
    for text in (
        "人格目的地榜单：不同人格最常选择、收藏和到访的地方。",
        "人格玩法标签：某类用户在一个目的地最关注的景观、食物或活动。",
        "相似用户推荐：参考相似画像用户的真实选择，而不是只看全网热度。",
        "社区内容沉淀：用户可围绕人格分享路线、点评和玩法，增强身份认同和传播。",
    ):
        add_bullet(doc, text)
    add_callout(
        doc,
        "数据飞轮",
        "用户越多 → 人格与目的地的关系越清晰 → AI 推荐越准确 → 用户更愿意使用和分享 → "
        "社区继续增长。",
        fill="F8EEE9",
        accent=RED,
    )

    start_page(doc, "五、为什么适合参加 AI 大赛")
    points = [
        ("具有明确的 AI 原生入口",
         "人格测试不是装饰功能，而是把难以获取的旅行偏好转化为大模型和推荐算法可以使用的用户画像。"),
        ("大模型参与完整决策链",
         "从自然语言理解、工具调用、近期内容总结，到路线解释和对话调整，大模型贯穿产品核心流程。"),
        ("解决真实且高频的问题",
         "旅游信息很多，但用户仍需要自己阅读、比较和拼接路线。本项目直接输出可执行结果。"),
        ("具备动态感知能力",
         "系统不仅理解目的地通常是什么样，还能结合天气和近十日游客体验理解“现在去怎么样”。"),
        ("能够形成长期数据壁垒",
         "人格、路线和真实到访行为之间的关系会随着用户增长持续积累，普通攻略和通用聊天模型难以直接复制。"),
        ("已有可演示原型",
         "当前手机端可以完成测试、信息填写、路线生成、地图展示、天气提示和近期印象查看，具备比赛现场展示基础。"),
    ]
    for title, body in points:
        add_heading(doc, title, 2)
        add_para(doc, body, size=10.6, after=4)
    add_callout(
        doc,
        "比赛总结句",
        "黔游智伴通过人格测试解决用户偏好难获取的问题，通过大模型与路线算法解决旅行计划难落地的问题，"
        "再通过人格社区和行为反馈形成持续进化的数据飞轮。",
    )

    start_page(doc, "六、产品形态与比赛演示")
    doc.add_picture(str(ATLAS), width=Inches(6.5))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_para(
        doc,
        "24 种旅行人格既是用户理解自己的入口，也是后续社区内容和群体偏好标签的组织方式。",
        size=9.5,
        color=GRAY,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        before=4,
        after=10,
    )
    add_heading(doc, "建议现场演示顺序", 2)
    for step in (
        "完成几道人格测试题，快速展示旅行人格、人物形象和旅行偏好。",
        "输入日期、同行身份、每天住宿位置和一个必去景点。",
        "用自然语言补充需求，例如“不要太累，希望晚上吃小吃”。",
        "生成地图行程，展示天气、交通、每日住宿往返和目的地访问顺序。",
        "点击目的地，展示近十日游客印象及大模型总结出的游玩重点。",
        "修改一句需求并重新规划，体现大模型的理解与动态调整能力。",
        "最后展示人格社区数据飞轮，说明项目如何随着用户增长持续进化。",
    ):
        add_number(doc, step)

    add_heading(doc, "一句话项目定位", 2)
    add_callout(
        doc,
        "黔游智伴",
        "一个通过旅行人格理解用户、通过大模型协调多源信息、通过地图算法生成可执行路线，"
        "并能从人格社区反馈中持续学习的贵州智能旅行伙伴。",
        fill="F8EEE9",
        accent=RED,
    )

    doc.core_properties.title = "黔游智伴 AI 大赛项目介绍"
    doc.core_properties.subject = "旅行人格、大模型行程决策与人格社区数据飞轮"
    doc.core_properties.author = "黔游智伴项目组"
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
