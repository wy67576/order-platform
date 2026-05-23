#!/usr/bin/env python3
"""
小红书封面图生成器
生成适合小红书风格的封面图 (1080x1440, 3:4)
"""
from PIL import Image, ImageDraw, ImageFont
import os, sys

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "images")

def make_cover(title, subtitle="", color_scheme="dark", filename="cover.png"):
    """生成小红书封面图"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    font_title = ImageFont.truetype(f"{FONT_DIR}/simhei.ttf", 85)
    font_sub = ImageFont.truetype(f"{FONT_DIR}/simhei.ttf", 48)
    font_body = ImageFont.truetype(f"{FONT_DIR}/msyhbd.ttf", 36)
    font_small = ImageFont.truetype(f"{FONT_DIR}/msyhbd.ttf", 26)
    
    W, H = 1080, 1440
    
    if color_scheme == "dark":
        bg1, bg2, bg3 = (20,20,45), (35,35,65), (45,30,70)
        text_color = (255,255,255)
        accent_color = (255,200,60)
        circle_color = (255,255,255)
    else:
        bg1, bg2, bg3 = (255,248,240), (255,255,255), (255,240,230)
        text_color = (40,40,50)
        accent_color = (255,100,80)
        circle_color = (255,200,150)
    
    img = Image.new("RGB", (W, H), bg1)
    draw = ImageDraw.Draw(img)
    
    for y in range(H):
        r = int(bg1[0] + y/H * (bg2[0]-bg1[0]))
        g = int(bg1[1] + y/H * (bg2[1]-bg1[1]))
        b = int(bg1[2] + y/H * (bg2[2]-bg1[2]))
        draw.rectangle([(0,y),(W,y+1)], fill=(r,g,b))
    
    draw.ellipse([(-130,-160),(370,340)], fill=(*circle_color, 8))
    draw.ellipse([(800,120),(1280,580)], fill=(*circle_color, 6))
    draw.ellipse([(870,1020),(1330,1480)], fill=(*circle_color, 4))
    
    draw.text((540, 200), title, fill=text_color, font=font_title, anchor="mt")
    if subtitle:
        draw.text((540, 310), subtitle, fill=accent_color, font=font_sub, anchor="mt")
    
    path = os.path.join(OUTPUT_DIR, filename)
    img.save(path, quality=95)
    return path

if __name__ == "__main__":
    title = sys.argv[1] if len(sys.argv) > 1 else "默认标题"
    subtitle = sys.argv[2] if len(sys.argv) > 2 else ""
    fname = sys.argv[3] if len(sys.argv) > 3 else "cover.png"
    path = make_cover(title, subtitle, filename=fname)
    print(f"封面已生成: {path}")
