#!/usr/bin/env python3
"""
小红书高级封面图生成器 v2
- 毛玻璃/渐变背景
- 多层文字排版（主标题+副标题+标签+底部装饰）
- 小图标元素（相机/星星/箭头）
- 多种配色方案
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import os, sys, random, math

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE_DIR, "fonts")
OUTPUT_DIR = os.path.join(BASE_DIR, "images")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 字体初始化
def load_font(size):
    path = os.path.join(FONT_DIR, "msyhbd.ttf")
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    path2 = os.path.join(FONT_DIR, "simhei.ttf")
    if os.path.exists(path2):
        return ImageFont.truetype(path2, size)
    return ImageFont.load_default()

FONT_H1  = load_font(100)  # 主标题
FONT_H2  = load_font(55)   # 副标题
FONT_B1  = load_font(35)   # 正文/标签
FONT_B2  = load_font(28)   # 小标签
FONT_B3  = load_font(22)   # 极小装饰

# ============ 配色方案 ============
THEMES = {
    # name: (gradient_top, gradient_bottom, accent, text_color, extra_accents)
    "深空": {
        "top": (18, 18, 45), "bottom": (38, 28, 55),
        "accent": (255, 200, 60), "text": (255, 255, 255),
        "sub_accent": [(100, 180, 255), (255, 120, 150), (120, 255, 200)],
        "glass": (255, 255, 255),
    },
    "晨曦": {
        "top": (255, 200, 150), "bottom": (255, 120, 100),
        "accent": (255, 255, 255), "text": (255, 255, 255),
        "sub_accent": [(255, 230, 180), (255, 200, 200), (255, 220, 160)],
        "glass": (255, 255, 255),
    },
    "森系": {
        "top": (30, 60, 40), "bottom": (15, 40, 30),
        "accent": (180, 230, 120), "text": (255, 255, 255),
        "sub_accent": [(200, 230, 150), (160, 200, 130), (220, 240, 170)],
        "glass": (255, 255, 255),
    },
    "极简白": {
        "top": (255, 255, 255), "bottom": (240, 245, 250),
        "accent": (50, 120, 255), "text": (30, 30, 40),
        "sub_accent": [(200, 210, 230), (220, 230, 255), (200, 200, 220)],
        "glass": (255, 255, 255),
    },
    "莫兰迪": {
        "top": (180, 170, 190), "bottom": (150, 140, 170),
        "accent": (230, 210, 180), "text": (40, 35, 50),
        "sub_accent": [(200, 190, 210), (170, 160, 190), (210, 200, 190)],
        "glass": (255, 255, 255),
    },
    "霓虹": {
        "top": (10, 5, 30), "bottom": (30, 5, 50),
        "accent": (0, 255, 200), "text": (255, 255, 255),
        "sub_accent": [(255, 0, 120), (0, 200, 255), (200, 0, 255)],
        "glass": (255, 255, 255),
    },
}

def draw_gradient(draw, W, H, top_color, bottom_color):
    """绘制渐变背景"""
    for y in range(H):
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * y / H)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * y / H)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * y / H)
        draw.rectangle([(0, y), (W, y+1)], fill=(r, g, b))

def draw_circles(draw, W, H, theme, seed=42):
    """绘制装饰性圆/弧"""
    rng = random.Random(seed)
    circles = []
    colors = [theme["accent"]] + theme["sub_accent"]
    for i in range(12):
        cx = rng.randint(-100, W + 100)
        cy = rng.randint(-100, H + 100)
        radius = rng.randint(40, 300)
        alpha = rng.randint(3, 12)
        color = rng.choice(colors)
        circles.append((cx - radius, cy - radius, cx + radius, cy + radius, color, alpha))
    for cx1, cy1, cx2, cy2, color, alpha in circles:
        draw.ellipse([cx1, cy1, cx2, cy2], fill=(*color, alpha))

def draw_glass_panel(draw, x1, y1, x2, y2, wh=1440, theme=None):
    """绘制毛玻璃面板区域"""
    # 半透明矩形
    draw.rounded_rectangle([x1, y1, x2, y2], radius=20, fill=(255, 255, 255, 30))

def text_wrap(draw, text, font, max_width):
    """将文字按宽度换行"""
    lines = []
    for char in text:
        if not lines:
            lines.append(char)
        else:
            test = lines[-1] + char
            bbox = draw.textbbox((0, 0), test, font=font)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                lines[-1] = test
            else:
                lines.append(char)
    return lines if lines else [text]

def make_cover_v2(
    title,
    subtitle="",
    tags=None,
    theme_name="深空",
    filename="cover.png",
    watermark="",
    extra_text="",
):
    """生成高级封面图"""
    W, H = 1080, 1440
    theme = THEMES.get(theme_name, THEMES["深空"])

    # 1. 创建底图
    img = Image.new("RGB", (W, H), theme["top"])
    draw = ImageDraw.Draw(img, "RGBA")

    # 2. 渐变背景
    mid_color = (
        (theme["top"][0] + theme["bottom"][0]) // 2,
        (theme["top"][1] + theme["bottom"][1]) // 2,
        (theme["top"][2] + theme["bottom"][2]) // 2,
    )
    draw_gradient(draw, W, H, theme["top"], theme["bottom"])

    # 3. 装饰圆
    draw_circles(draw, W, H, theme)

    # 4. 装饰线条/点缀
    accent = theme["accent"]
    # 顶部装饰线
    line_y = 180
    draw.rectangle([(200, line_y), (880, line_y + 3)], fill=(*accent, 180))
    # 左侧竖线装饰
    draw.rectangle([(120, 200), (126, 700)], fill=(*accent, 120))

    # 5. 主标题 - 大号居中，如果太长则换行
    title_lines = text_wrap(draw, title, FONT_H1, 750)
    title_y_start = 320
    if len(title_lines) > 2:
        # 超长标题用小号字
        title_lines = text_wrap(draw, title, load_font(75), 750)
        font_title = load_font(75)
        title_y_start = 280
        # 最多3行
        if len(title_lines) > 3:
            title_lines = title_lines[:3]
            title_lines[-1] = title_lines[-1][:-1] + "…"
    else:
        font_title = FONT_H1

    for i, line in enumerate(title_lines):
        bbox = draw.textbbox((0, 0), line, font=font_title)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = title_y_start + i * 130
        # 文字阴影（发光效果）
        if theme["text"] == (255, 255, 255):
            draw.text((x + 3, y + 3), line, fill=(0, 0, 0, 60), font=font_title)
        draw.text((x, y), line, fill=theme["text"], font=font_title)

    y_offset = title_y_start + len(title_lines) * 130 + 30

    # 6. 副标题
    if subtitle:
        bbox = draw.textbbox((0, 0), subtitle, font=FONT_H2)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        draw.text((x, y_offset), subtitle, fill=accent, font=FONT_H2)
        y_offset += 80

    # 7. 标签组
    if tags:
        tag_x = 200
        tag_y = y_offset + 20
        row_h = 50
        for tag in tags:
            bbox = draw.textbbox((0, 0), f"# {tag}", font=FONT_B2)
            tw = bbox[2] - bbox[0] + 40
            if tag_x + tw > 880:
                tag_x = 200
                tag_y += row_h + 10
            # 标签背景
            draw.rounded_rectangle(
                [tag_x, tag_y - 5, tag_x + tw, tag_y + 35],
                radius=17, fill=(*accent, 60)
            )
            draw.text((tag_x + 20, tag_y + 2), f"# {tag}", fill=theme["text"], font=FONT_B2)
            tag_x += tw + 15

    # 8. 底部装饰区域
    # 底部渐变条
    bottom_grad = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bottom_grad)
    for y in range(120):
        alpha = int(30 * (1 - y / 120))
        bdraw.rectangle([(0, y), (W, y+1)], fill=(*accent, alpha))
    img = img.convert("RGBA")
    img.alpha_composite(bottom_grad)
    draw = ImageDraw.Draw(img)

    # 底部小文字
    if extra_text:
        bbox = draw.textbbox((0, 0), extra_text, font=FONT_B3)
        tw = bbox[2] - bbox[0]
        draw.text(((W - tw) // 2, H - 80), extra_text, fill=theme["text"] + (150,), font=FONT_B3)

    # 9. 水印
    if watermark:
        bbox = draw.textbbox((0, 0), watermark, font=FONT_B3)
        tw = bbox[2] - bbox[0]
        draw.text(((W - tw) // 2, H - 40), watermark, fill=theme["text"] + (100,), font=FONT_B3)

    # 10. 保存
    path = os.path.join(OUTPUT_DIR, filename)
    img = img.convert("RGB")
    img.save(path, quality=95)
    return path

def list_themes():
    print("可用配色方案:")
    for name, theme in THEMES.items():
        print(f"  {name}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="小红书高级封面图生成器 v2")
    parser.add_argument("title", nargs="?", default="Python 从入门到接单赚钱", help="主标题")
    parser.add_argument("--subtitle", "-s", default="零基础也能学会的数据分析", help="副标题")
    parser.add_argument("--theme", "-t", default="深空", choices=list(THEMES.keys()), help="配色方案")
    parser.add_argument("--tags", "-g", nargs="+", default=[], help="标签")
    parser.add_argument("--extra", "-e", default="", help="底部文字")
    parser.add_argument("--watermark", "-w", default="", help="水印")
    parser.add_argument("--filename", "-f", default="cover.png", help="输出文件名")
    args = parser.parse_args()

    if not args.tags:
        args.tags = ["数据分析", "Python", "副业赚钱"]
    path = make_cover_v2(
        args.title, args.subtitle, args.tags,
        args.theme, args.filename, args.watermark, args.extra,
    )
    print(f"封面已生成: {path}")
