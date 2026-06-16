from pathlib import Path
from shutil import copy2

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "competition" / "待填写_项目介绍.docx"
OUTPUT = ROOT / "docs" / "competition" / "黔游智伴_AI大赛项目介绍_填写完成版.docx"


REPLACEMENTS = {
    "1. 用户数据很难获得，但人格测试让用户愿意主动表达（作为初创项目，我们没有资源去拿到用户信息）":
        "1. 用人格测试解决初创项目用户偏好数据不足的问题",
    "旅游偏好往往藏在日常选择中。用户很难直接回答自己适合什么路线，却愿意完成类似 MBTI、SBTI 的人格测试并分享结果。黔游智伴用 25 道真实旅行场景题，把“喜欢怎样旅行”变成一套低门槛、可传播、可计算的旅行画像。":
        "初创旅游产品通常缺少足够的用户行为数据，直接询问“你喜欢什么”又很难得到准确答案。"
        "但用户愿意主动完成类似 MBTI、SBTI 的人格测试并分享结果。黔游智伴通过 25 道真实旅行场景题，"
        "将难以表达的旅行偏好转化为低门槛、可传播、可计算的连续画像，以较低成本获得路线推荐所需的初始用户信息。",
    "2. 普通攻略告诉用户去哪里，我们的 AI 计算怎样去（多种约束转为可执行的闭环路线）\n":
        "2. 将多种旅行约束转化为可执行的闭环路线",
    "二、大模型是项目的智能中枢（deepseek现在使用的是 可更换）":
        "二、大模型是项目的智能中枢",
    "黔游智伴不是在路线计算完成后简单调用大模型润色文案。大模型贯穿需求理解、信息整合、工具协调、路线解释、评论总结和对话修改，是连接用户与旅行决策系统的智能中枢。":
        "黔游智伴当前接入 DeepSeek 大模型，但整体采用可替换的模型接口，不依赖单一模型供应商。"
        "大模型并非只在路线完成后润色文案，而是贯穿需求理解、信息整合、工具协调、路线解释、评论总结和对话修改，"
        "成为连接用户与旅行决策系统的智能中枢。",
    "四、人格社区如何反向训练算法（后续方向）":
        "四、人格社区如何持续优化推荐算法",
    "人格提供初始画像，真实行为则验证这个画像是否准确。":
        "该部分属于产品积累用户后的重点发展方向。人格测试提供初始旅行画像，用户后续的点击、收藏、替换、导航、"
        "真实到访和满意度反馈则用于验证画像，并逐步学习目的地排序、天气适应、路线密度和距离容忍等推荐权重。"
        "早期以可解释规则保障可用，数据积累后再训练个性化排序模型。",
}


def replace_paragraph_text(paragraph, text):
    if paragraph.text == text:
        return
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def main():
    copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)
    applied = []
    for paragraph in document.paragraphs:
        source = paragraph.text
        if source in REPLACEMENTS:
            replace_paragraph_text(paragraph, REPLACEMENTS[source])
            applied.append(source)

    missing = set(REPLACEMENTS) - set(applied)
    if missing:
        raise RuntimeError(f"Missing paragraphs: {missing}")

    document.core_properties.title = "黔游智伴 AI 大赛项目介绍（填写完成版）"
    document.core_properties.subject = "旅行人格、大模型行程决策与人格社区反馈学习"
    document.core_properties.author = "黔游智伴项目组"
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
