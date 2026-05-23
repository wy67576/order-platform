#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
豆瓣电影 Top250 爬虫脚本
=======================

功能：抓取豆瓣电影 Top250 榜单（电影名称、年份、评分、评价人数、导演、排名、URL、一句话简介），
      并输出到 CSV 文件。

依赖安装（运行前请执行）：
    pip install requests beautifulsoup4 lxml

使用方法：
    python3 douban_top250.py

输出文件：
    douban_top250.csv  （与脚本同目录）

注意事项：
    - 豆瓣有反爬机制，请勿频繁请求。本脚本已在每次请求间内置 2 秒延迟。
    - 若遇到 403 或验证码，请更换 User-Agent 或稍后再试。
    - 仅供学习交流使用，请遵守豆瓣 robots.txt 及相关法律法规。
"""

import csv
import re
import time
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup


# ============================================================
# 配置区
# ============================================================

# 豆瓣电影 Top250 基础 URL
BASE_URL = "https://movie.douban.com/top250"

# 每页条目数（豆瓣固定为 25）
PAGE_SIZE = 25

# 总条目数
TOTAL_ITEMS = 250

# 请求间隔（秒），避免请求过快被封
REQUEST_DELAY = 2

# 请求超时时间（秒）
REQUEST_TIMEOUT = 15

# 输出 CSV 文件名
OUTPUT_CSV = "douban_top250.csv"

# 请求头 - 模拟浏览器访问（豆瓣会检查 User-Agent）
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://movie.douban.com/",
}


# ============================================================
# 核心函数
# ============================================================

def fetch_page(start: int) -> str | None:
    """
    抓取单页数据。

    Args:
        start: 起始偏移量（0, 25, 50, ...）

    Returns:
        页面 HTML 内容，失败时返回 None
    """
    params = {"start": start, "filter": ""}
    try:
        resp = requests.get(
            BASE_URL,
            params=params,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        # 豆瓣使用 UTF-8 编码
        resp.encoding = "utf-8"
        return resp.text
    except requests.RequestException as e:
        print(f"  [错误] 请求第 {start // PAGE_SIZE + 1} 页失败: {e}", file=sys.stderr)
        return None


def parse_movie_item(item_soup: BeautifulSoup) -> dict | None:
    """
    解析单个电影条目，提取关键信息。

    Args:
        item_soup: 单个电影条目的 BeautifulSoup 对象

    Returns:
        包含电影信息的字典，解析失败返回 None
    """
    try:
        # ---- 排名 ----
        rank_tag = item_soup.find("em")
        rank = rank_tag.get_text(strip=True) if rank_tag else ""

        # ---- 电影标题区域 ----
        title_area = item_soup.find("div", class_="hd")
        # 完整标题（包含中文名 / 英文名 / 其他译名）
        titles = [t.get_text(strip=True) for t in title_area.find_all("span", class_="title")] if title_area else []
        title_cn = titles[0] if len(titles) >= 1 else ""   # 中文名（主标题）
        title_en = titles[1].replace("\xa0/\xa0", "").strip() if len(titles) >= 2 else ""  # 英文名
        # 其他译名（在 <span class="other"> 中）
        other_tag = title_area.find("span", class_="other") if title_area else None
        title_other = other_tag.get_text(strip=True).replace("\xa0/\xa0", "").strip() if other_tag else ""

        # ---- 详情区域 ----
        info_area = item_soup.find("div", class_="bd")
        # 导演、年份等信息在第一个 <p class=""> 中
        info_p = info_area.find("p") if info_area else None
        info_text = info_p.get_text(strip=True) if info_p else ""

        # 用正则提取年份 (e.g. "(1994)")
        year_match = re.search(r"\((\d{4})\)", info_text)
        year = year_match.group(1) if year_match else ""

        # 提取导演（"导演: xxx" 到第一个 &nbsp; 或 主演: 之前）
        director_match = re.search(r"导演[：:]\s*(.+?)(?:\s{2,}|主\s*演|$)", info_text)
        director = director_match.group(1).strip() if director_match else ""

        # ---- 评分 ----
        rating_tag = item_soup.find("span", class_="rating_num")
        rating = rating_tag.get_text(strip=True) if rating_tag else ""

        # ---- 评价人数 ----
        rating_people_tag = item_soup.find("span", string=re.compile(r"\d+人评价"))
        # 有时人数在 <span> 的文本中，格式如 "123456人评价"
        if not rating_people_tag:
            # 尝试从第四个 <span> 获取
            spans = info_area.find_all("span") if info_area else []
            for sp in spans:
                txt = sp.get_text(strip=True)
                if "人评价" in txt:
                    rating_people_tag = sp
                    break
        rating_people = ""
        if rating_people_tag:
            people_match = re.search(r"(\d+)", rating_people_tag.get_text(strip=True))
            rating_people = people_match.group(1) if people_match else ""

        # ---- 一句话简介（quote） ----
        quote_tag = item_soup.find("p", class_="quote")
        quote = quote_tag.get_text(strip=True) if quote_tag else ""

        # ---- 电影详情页 URL ----
        link_tag = title_area.find("a") if title_area else None
        movie_url = link_tag.get("href", "") if link_tag else ""

        return {
            "排名": rank,
            "电影名称": title_cn,
            "英文名": title_en,
            "其他译名": title_other,
            "年份": year,
            "导演": director,
            "评分": rating,
            "评价人数": rating_people,
            "一句话简介": quote,
            "详情链接": movie_url,
        }

    except Exception as e:
        print(f"  [警告] 解析条目时出错: {e}", file=sys.stderr)
        return None


def scrape_douban_top250() -> list[dict]:
    """
    主抓取逻辑：遍历所有页面，抓取并解析全部 250 部电影。

    Returns:
        包含所有电影信息字典的列表
    """
    all_movies: list[dict] = []
    total_pages = TOTAL_ITEMS // PAGE_SIZE  # 10 页

    print("=" * 60)
    print("  豆瓣电影 Top250 爬虫")
    print("=" * 60)
    print(f"  共 {total_pages} 页，{TOTAL_ITEMS} 部电影")
    print(f"  请求间隔: {REQUEST_DELAY} 秒")
    print("-" * 60)

    for page in range(total_pages):
        start = page * PAGE_SIZE
        page_num = page + 1
        print(f"\n[第 {page_num}/{total_pages} 页] 正在抓取 (start={start})...")

        html = fetch_page(start)
        if html is None:
            print(f"  [跳过] 第 {page_num} 页抓取失败，继续下一页...", file=sys.stderr)
            continue

        soup = BeautifulSoup(html, "lxml")

        # 豆瓣 Top250 每部电影在 class="item" 的 div 中
        # 也兼容 class 包含 "item" 的情况
        movie_items = soup.find_all("div", class_="item")
        if not movie_items:
            # 尝试更精确的选择器
            movie_items = soup.select("ol.grid_view > li > div.item")

        if not movie_items:
            print(f"  [警告] 第 {page_num} 页未找到电影条目，可能页面结构已变更或被反爬拦截", file=sys.stderr)
            continue

        page_movies = []
        for item in movie_items:
            movie = parse_movie_item(item)
            if movie:
                page_movies.append(movie)

        all_movies.extend(page_movies)
        print(f"  第 {page_num} 页解析完成，本页 {len(page_movies)} 部，累计 {len(all_movies)} 部")

        # 页间延迟（最后一页不需要延迟）
        if page < total_pages - 1:
            print(f"  等待 {REQUEST_DELAY} 秒...")
            time.sleep(REQUEST_DELAY)

    return all_movies


def save_to_csv(movies: list[dict], filepath: str) -> None:
    """
    将电影数据保存为 CSV 文件。

    Args:
        movies: 电影信息字典列表
        filepath: 输出 CSV 文件路径
    """
    if not movies:
        print("\n[错误] 没有数据可保存！", file=sys.stderr)
        return

    # CSV 列顺序
    fieldnames = [
        "排名", "电影名称", "英文名", "其他译名",
        "年份", "导演", "评分", "评价人数",
        "一句话简介", "详情链接",
    ]

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(movies)

    print(f"\n{'=' * 60}")
    print(f"  ✅ 保存成功！")
    print(f"  文件路径: {Path(filepath).resolve()}")
    print(f"  共 {len(movies)} 条记录")
    print(f"{'=' * 60}")


# ============================================================
# 主入口
# ============================================================

def main():
    """主函数：执行抓取并保存结果。"""
    print("正在启动豆瓣电影 Top250 爬虫...\n")
    print("提示：如遇到连接问题，请检查网络或稍后再试。\n")

    movies = scrape_douban_top250()

    if movies:
        save_to_csv(movies, OUTPUT_CSV)

        # 打印前 5 条预览
        print("\n--- 数据预览（前 5 条）---")
        for m in movies[:5]:
            print(
                f"  {m['排名']:>3s}. {m['电影名称']:<10s} "
                f"({m['年份']})  评分: {m['评分']:<4s}  "
                f"{m['评价人数']}人评价"
            )
        print("  ...")
    else:
        print("\n[失败] 未能获取任何电影数据。", file=sys.stderr)
        print("可能原因：", file=sys.stderr)
        print("  1. 豆瓣反爬拦截 - 请更换 HEADERS 中的 User-Agent", file=sys.stderr)
        print("  2. 网络连接问题 - 请检查网络或使用代理", file=sys.stderr)
        print("  3. 豆瓣页面结构变更 - 需要更新解析逻辑", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
