from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "competition" / "黔游智伴_AI能力竞争对比_4K.png"

W, H = 3840, 1640
FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

INK = (20, 67, 57)
GREEN = (18, 63, 53)
LIGHT = (234, 242, 237)
WHITE = (255, 255, 253)
GRID = (207, 220, 213)
RED = (190, 82, 60)
GOLD = (207, 174, 96)

HEADERS = ["能力", "通用大模型问答", "传统旅游平台", "黔游智伴"]
ROWS = [
    [
        "用户理解",
        "依赖一次文字描述",
        "筛选条件与猜你喜欢",
        "旅行人格连续画像\n+ 日期、同行、住宿与必去约束",
    ],
    [
        "目的地理解",
        "依赖模型记忆\n信息可能过时",
        "榜单、评论与商家内容",
        "贵州目的地知识库\n+ 后台每日更新近期印象",
    ],
    [
        "天气决策",
        "通常只提供天气提示",
        "展示天气\n较少改变推荐路线",
        "按具体日期调整景点权重\n雨天自动优化每日安排",
    ],
    [
        "路线执行",
        "多为文字建议\n缺少空间与时间计算",
        "偏单景点推荐与商品",
        "酒店往返、多日地图排程\n综合距离、停留与交通方式",
    ],
    [
        "大模型能力",
        "单轮生成回答\n缺少真实工具约束",
        "多用于搜索、客服或摘要",
        "理解需求、调用天气与地图\n总结评论、解释并对话重排",
    ],
    [
        "持续进化",
        "当前回答结束后\n难形成推荐闭环",
        "主要依据全局热度",
        "人格社区行为反馈\n反向优化目的地排序与路线",
    ],
]


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def wrap_lines(draw, text, text_font, max_width):
    lines = []
    for block in text.split("\n"):
        current = ""
        for char in block:
            trial = current + char
            if draw.textbbox((0, 0), trial, font=text_font)[2] <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = char
        if current:
            lines.append(current)
    return lines


def draw_cell_text(draw, box, text, text_font, fill, bold=False, line_gap=12):
    x1, y1, x2, y2 = box
    lines = wrap_lines(draw, text, text_font, x2 - x1 - 72)
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=text_font)
        heights.append(bbox[3] - bbox[1])
    total = sum(heights) + line_gap * max(0, len(lines) - 1)
    y = y1 + (y2 - y1 - total) / 2
    for line, line_h in zip(lines, heights):
        bbox = draw.textbbox((0, 0), line, font=text_font)
        x = x1 + (x2 - x1 - (bbox[2] - bbox[0])) / 2
        draw.text((x, y - bbox[1]), line, font=text_font, fill=fill)
        y += line_h + line_gap


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (W, H), (246, 245, 239))
    draw = ImageDraw.Draw(image)

    left = 80
    right = W - 80
    top = 92
    title_h = 125
    table_top = top + title_h + 50
    header_h = 142
    row_h = 178
    table_bottom = table_top + header_h + row_h * len(ROWS)

    draw.text((left, top), "黔游智伴与常见旅游方案的能力对比",
              font=font(58, True), fill=INK)
    draw.text(
        (left, top + 78),
        "核心差异：不仅回答“去哪里”，还通过大模型与路线算法共同决定“什么时候去、怎样走、为什么适合你”。",
        font=font(27), fill=(91, 112, 103),
    )

    col_widths = [650, 940, 900, 1190]
    x_positions = [left]
    for width in col_widths:
        x_positions.append(x_positions[-1] + width)

    for col in range(4):
        x1, x2 = x_positions[col], x_positions[col + 1]
        draw.rectangle((x1, table_top, x2, table_top + header_h), fill=GREEN)
        draw_cell_text(
            draw,
            (x1, table_top, x2, table_top + header_h),
            HEADERS[col],
            font(39, True),
            WHITE,
            line_gap=8,
        )

    for row_idx, row in enumerate(ROWS):
        y1 = table_top + header_h + row_idx * row_h
        y2 = y1 + row_h
        for col, text in enumerate(row):
            x1, x2 = x_positions[col], x_positions[col + 1]
            fill = LIGHT if col == 3 else WHITE
            draw.rectangle((x1, y1, x2, y2), fill=fill)
            if col == 0:
                color = INK
                text_font = font(32, True)
            elif col == 3:
                color = INK
                text_font = font(29, True)
            else:
                color = (43, 79, 70)
                text_font = font(28)
            draw_cell_text(draw, (x1, y1, x2, y2), text, text_font, color)

    for x in x_positions:
        draw.line((x, table_top, x, table_bottom), fill=GRID, width=4)
    for y in [table_top, table_top + header_h] + [
        table_top + header_h + row_h * i for i in range(1, len(ROWS) + 1)
    ]:
        draw.line((left, y, right, y), fill=GRID, width=4)

    badge = (right - 545, table_bottom + 24, right, table_bottom + 88)
    draw.rounded_rectangle(badge, radius=30, fill=RED)
    draw_cell_text(
        draw,
        badge,
        "算法保证可执行 · 大模型负责理解与协同",
        font(23, True),
        WHITE,
        line_gap=4,
    )

    image.save(OUT, quality=96)
    print(OUT)


if __name__ == "__main__":
    main()
