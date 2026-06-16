from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "frontend" / "assets" / "personas"
OUT_DIR = ROOT / "docs" / "competition"
OUTPUT = OUT_DIR / "黔游智伴_24种旅行人格图鉴_4K.png"

FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

PERSONAS = [
    ("RUSH", "贵阳暴走特种兵", "高密度 · 早出发", "rush.webp"),
    ("CHIL", "黔灵山长椅哲学家", "慢节奏 · 重舒适", "chil.webp"),
    ("FOOD", "青云市集干饭王", "美食 · 本地生活", "food.webp"),
    ("SOUP", "酸汤续命研究员", "酸汤 · 文化味觉", "soup.webp"),
    ("MIAO", "苗寨串门体质", "民族文化 · 参与", "miao.webp"),
    ("SNAP", "甲秀楼机位雷达", "摄影 · 找机位", "snap.webp"),
    ("WILD", "黔山野路玩家", "户外 · 冒险", "wild.webp"),
    ("CAVE", "喀斯特洞穴人", "洞穴 · 秘境", "cave.webp"),
    ("NITE", "贵阳夜生活永动机", "夜游 · 社交", "nite.webp"),
    ("HIDE", "贵州秘境隐身客", "小众 · 避开人群", "hide.webp"),
    ("HYPE", "热榜景点收割机", "热门 · 地标", "hype.webp"),
    ("LORE", "老城故事考据员", "历史 · 深度", "lore.webp"),
    ("CITY", "贵阳城市漫游体", "街区 · 城市观察", "city.webp"),
    ("ROAM", "随机路线流浪者", "随性 · 无计划", "roam.webp"),
    ("PLAN", "行程表格掌控者", "精确 · 高规划", "plan.webp"),
    ("FLEX", "临时改道天选之人", "灵活 · 天气适应", "flex.webp"),
    ("SOLO", "一人游自由体", "独行 · 自主", "solo.webp"),
    ("CREW", "贵州饭搭子召集人", "结伴 · 氛围", "crew.webp"),
    ("HILL", "上坡也要去的人", "徒步 · 爬坡", "hill.webp"),
    ("REST", "景区长椅常驻人口", "休闲 · 低强度", "rest.webp"),
    ("VIEW", "风景大片生产者", "风景 · 大片", "view.webp"),
    ("TOWN", "古镇缓慢生活派", "古镇 · 慢生活", "town.webp"),
    ("RAIN", "贵州雨天漫游者", "雨天 · 氛围", "rain.webp"),
    ("LUCK", "走哪算哪幸运玩家", "随机 · 惊喜", "luck.webp"),
]

W, H = 3840, 2160
COLS, ROWS = 6, 4
MARGIN_X = 130
TOP = 310
BOTTOM = 90
GAP_X = 28
GAP_Y = 24
CARD_W = (W - MARGIN_X * 2 - GAP_X * (COLS - 1)) // COLS
CARD_H = (H - TOP - BOTTOM - GAP_Y * (ROWS - 1)) // ROWS

INK = (22, 61, 52)
GREEN = (36, 108, 83)
JADE = (77, 143, 115)
GOLD = (204, 174, 101)
RED = (190, 82, 60)
MIST = (246, 244, 237)
MUTED = (100, 119, 111)


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def draw_center(draw, box, text, font, fill):
    x1, y1, x2, y2 = box
    bbox = draw.textbbox((0, 0), text, font=font)
    x = x1 + (x2 - x1 - bbox[2] + bbox[0]) / 2
    y = y1 + (y2 - y1 - bbox[3] + bbox[1]) / 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=fill)


def fit_image(path, size):
    image = Image.open(path).convert("RGBA")
    # Existing assets use white backgrounds; make near-white pixels transparent.
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            whiteness = min(r, g, b)
            if whiteness > 248:
                pixels[x, y] = (r, g, b, 0)
            elif whiteness > 232:
                alpha = int((248 - whiteness) / 16 * 255)
                pixels[x, y] = (r, g, b, min(a, alpha))
    image.thumbnail(size, Image.Resampling.LANCZOS)
    return image


def add_motif(draw):
    for row_y in (120, 2050):
        points = []
        for x in range(-80, W + 120, 120):
            points.extend([(x, row_y), (x + 60, row_y - 32), (x + 120, row_y)])
        draw.line(points, fill=(76, 139, 113, 42), width=8, joint="curve")
    # Abstract karst silhouette behind the title.
    draw.polygon(
        [(0, 270), (320, 175), (560, 235), (820, 125), (1110, 245),
         (1420, 160), (1740, 260), (2060, 140), (2380, 245), (2700, 150),
         (3000, 255), (3300, 165), (3600, 238), (3840, 180), (3840, 310), (0, 310)],
        fill=(37, 100, 79, 20),
    )


def make_background():
    base = Image.new("RGB", (W, H), MIST)
    pix = base.load()
    for y in range(H):
        ratio = y / H
        for x in range(W):
            glow = max(0, 1 - ((x - W * 0.5) / (W * 0.65)) ** 2)
            r = int(247 - ratio * 7 + glow * 3)
            g = int(245 - ratio * 5 + glow * 4)
            b = int(238 - ratio * 2 + glow * 2)
            pix[x, y] = (r, g, b)
    return base


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    canvas = make_background().convert("RGBA")
    decor = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(decor)
    add_motif(dd)
    canvas = Image.alpha_composite(canvas, decor)
    draw = ImageDraw.Draw(canvas)

    draw.text((MARGIN_X, 70), "黔游智伴", font=f(42, True), fill=RED)
    draw.text((MARGIN_X, 130), "24 种旅行人格图鉴", font=f(92, True), fill=INK)
    draw.text(
        (MARGIN_X, 245),
        "人格是可传播的入口，连续旅行画像才是路线推荐的计算基础",
        font=f(30),
        fill=MUTED,
    )
    pill = (W - 690, 92, W - MARGIN_X, 182)
    draw.rounded_rectangle(pill, radius=45, fill=INK)
    draw_center(draw, pill, "QIANBTI · TRAVEL DNA", f(30, True), (255, 255, 255))

    for index, (code, name, tags, filename) in enumerate(PERSONAS):
        row, col = divmod(index, COLS)
        x = MARGIN_X + col * (CARD_W + GAP_X)
        y = TOP + row * (CARD_H + GAP_Y)
        box = (x, y, x + CARD_W, y + CARD_H)

        shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle((x + 5, y + 8, x + CARD_W + 5, y + CARD_H + 8),
                             radius=34, fill=(20, 55, 47, 36))
        shadow = shadow.filter(ImageFilter.GaussianBlur(8))
        canvas = Image.alpha_composite(canvas, shadow)
        draw = ImageDraw.Draw(canvas)

        fill = (255, 255, 253, 238) if row % 2 == 0 else (250, 252, 248, 238)
        draw.rounded_rectangle(box, radius=34, fill=fill, outline=(70, 128, 105, 70), width=2)

        accent = [GREEN, GOLD, RED, JADE][row]
        draw.rounded_rectangle((x + 24, y + 22, x + 142, y + 72), radius=24, fill=accent)
        draw_center(draw, (x + 24, y + 22, x + 142, y + 72), code, f(25, True), (255, 255, 255))

        persona = fit_image(ASSET_DIR / filename, (CARD_W - 80, 245))
        px = x + (CARD_W - persona.width) // 2
        py = y + 72 + (245 - persona.height) // 2
        canvas.alpha_composite(persona, (px, py))
        draw = ImageDraw.Draw(canvas)

        draw_center(draw, (x + 14, y + 315, x + CARD_W - 14, y + 363),
                    name, f(26, True), INK)
        draw_center(draw, (x + 14, y + 365, x + CARD_W - 14, y + 405),
                    tags, f(20), MUTED)

    draw.text(
        (MARGIN_X, H - 56),
        "旅行人格用于解释与社区传播；路线算法同时考虑日期、住宿、天气、距离、同行关系与必去目的地。",
        font=f(22),
        fill=MUTED,
    )
    draw.text((W - 650, H - 56), "QianTour AI · Guizhou", font=f(22, True), fill=GREEN)

    canvas.convert("RGB").save(OUTPUT, quality=96)
    print(OUTPUT)


if __name__ == "__main__":
    main()
