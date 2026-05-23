#!/usr/bin/env python3
"""
=============================================================================
  命令行英汉词典翻译工具  |  English-Chinese Dictionary CLI
=============================================================================
  用法: python translator.py <english_word>
  示例: python translator.py hello
  数据来源: dict.cn (海词词典) + Free Dictionary API
  依赖: 仅使用 Python 标准库，无需安装任何第三方包
=============================================================================
"""

import sys
import re
import json
import urllib.request
import urllib.error
import urllib.parse
import textwrap
import html as html_mod


# ─── 配置 ────────────────────────────────────────────────────────────────────

DICT_CN_URL = "https://dict.cn/{}"
FREE_API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{}"
TIMEOUT = 10  # 请求超时秒数

# 模拟的 User-Agent，避免被反爬
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


# ─── 辅助函数 ────────────────────────────────────────────────────────────────

def http_get(url, is_json=False):
    """发起 HTTP GET 请求并返回响应内容。
    
    Args:
        url: 请求 URL
        is_json: 若为 True，将响应解析为 JSON 后返回
        
    Returns:
        str 或 dict: 响应内容
        
    Raises:
        urllib.error.URLError: 网络错误
        urllib.error.HTTPError: HTTP 状态码错误
    """
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = resp.read().decode("utf-8", errors="replace")
    if is_json:
        return json.loads(data)
    return data


def strip_html_tags(text):
    """去除 HTML 标签，并解码 HTML 实体。"""
    text = re.sub(r"<[^>]+>", "", text)
    text = html_mod.unescape(text)
    return text.strip()


def normalize_text(text):
    """规范化文本：合并空白、去除首尾空格。"""
    return re.sub(r"\s+", " ", text).strip()


def extract_tag_content(html, start_pos, tag="div"):
    """从 start_pos 开始，找到匹配的闭合标签，返回标签内的内容。
    
    通过计数嵌套深度来正确处理嵌套的同名标签。
    
    Args:
        html: HTML 字符串
        start_pos: 开始搜索的位置（在开标签之后）
        tag: 标签名，默认 "div"
        
    Returns:
        str or None: 标签内的内容
    """
    depth = 1
    i = start_pos
    open_pattern = f"<{tag}"
    close_pattern = f"</{tag}>"

    while i < len(html) and depth > 0:
        next_open = html.find(open_pattern, i)
        next_close = html.find(close_pattern, i)

        if next_close == -1:
            return None

        # 确保 <div 后面是空格或 >，避免匹配 <divxxx
        if next_open != -1:
            after_open = html[next_open + len(open_pattern)]
            if after_open not in (" ", ">", "\t", "\n", "\r"):
                next_open = -1  # 无效匹配，重新搜索

        if next_open != -1 and next_open < next_close:
            depth += 1
            i = next_open + len(open_pattern)
        else:
            depth -= 1
            if depth == 0:
                return html[start_pos:next_close]
            i = next_close + len(close_pattern)

    return None


# ─── dict.cn 解析 ────────────────────────────────────────────────────────────

def parse_dict_cn(html_content, word):
    """从 dict.cn 的 HTML 中提取词典数据。
    
    Returns:
        dict: {
            "word": str,
            "phonetic_uk": str or None,
            "phonetic_us": str or None,
            "basic_meanings": list of (pos, meaning),
            "detail_meanings": list of (pos, list of meanings),
            "examples": list of (en, zh),
            "phrases": list of (en, zh),
        }
        若单词不存在则返回 None。
    """
    # ── 检查单词是否存在 ──
    title_match = re.search(r"<title>([^<]+)</title>", html_content)
    if title_match and "该词条未找到" in title_match.group(1):
        return None

    result = {
        "word": word,
        "phonetic_uk": None,
        "phonetic_us": None,
        "basic_meanings": [],
        "detail_meanings": [],
        "examples": [],
        "phrases": [],
    }

    # ── 提取音标 ──
    # 英式音标
    uk_match = re.search(
        r"<span>英\s*<bdo[^>]*>([^<]+)</bdo>", html_content, re.DOTALL
    )
    if uk_match:
        result["phonetic_uk"] = normalize_text(uk_match.group(1))

    # 美式音标
    us_match = re.search(
        r"<span>美\s*<bdo[^>]*>([^<]+)</bdo>", html_content, re.DOTALL
    )
    if us_match:
        result["phonetic_us"] = normalize_text(us_match.group(1))

    # ── 提取基本释义 (dict-basic-ul) ──
    basic_ul_match = re.search(
        r'<ul class="dict-basic-ul">(.*?)</ul>', html_content, re.DOTALL
    )
    if basic_ul_match:
        basic_html = basic_ul_match.group(1)
        # 匹配每个 <li> 中的词性和释义
        items = re.findall(
            r"<li>.*?<span>([^<]*)</span>.*?<strong>([^<]*)</strong>",
            basic_html,
            re.DOTALL,
        )
        for pos, meaning in items:
            pos = strip_html_tags(pos).strip()
            meaning = strip_html_tags(meaning).strip()
            if pos and meaning:
                result["basic_meanings"].append((pos, meaning))

    # ── 提取详细释义 (layout detail) ──
    detail_start = html_content.find('<div class="layout detail">')
    if detail_start != -1:
        detail_html = extract_tag_content(
            html_content, detail_start + len('<div class="layout detail">'), "div"
        )
        if detail_html:
            # 匹配每个词性块：<span>词性<bdo>...</bdo></span><ol>...</ol>
            blocks = re.findall(
                r"<span>(.*?)</span>\s*<ol[^>]*>(.*?)</ol>",
                detail_html,
                re.DOTALL,
            )
            for span_html, ol_html in blocks:
                pos_raw = strip_html_tags(span_html)
                # 清除多余的空白和中文注释
                pos = re.sub(r"\s+", " ", pos_raw).strip()
                # 提取每个 <li> 的内容
                items = re.findall(r"<li>(.*?)</li>", ol_html, re.DOTALL)
                meanings = [strip_html_tags(item).strip() for item in items]
                meanings = [m for m in meanings if m]
                if pos and meanings:
                    result["detail_meanings"].append((pos, meanings))

    # ── 提取例句 (layout sort) ──
    sent_start = html_content.find('<div class="layout sort">')
    if sent_start != -1:
        sent_html = extract_tag_content(
            html_content, sent_start + len('<div class="layout sort">'), "div"
        )
        if sent_html:
            # 匹配每个 <li>：英文<br/>中文
            items = re.findall(r"<li>(.*?)</li>", sent_html, re.DOTALL)
            for item in items:
                parts = re.split(r"<br\s*/?\s*>", item, maxsplit=1)
                if len(parts) == 2:
                    en = strip_html_tags(parts[0]).strip()
                    zh = strip_html_tags(parts[1]).strip()
                    if en and zh:
                        result["examples"].append((en, zh))

    # ── 提取词组搭配 (layout anno) ──
    anno_match = re.search(
        r'<div class="layout anno">(.*?)</div>', html_content, re.DOTALL
    )
    if anno_match:
        anno_html = anno_match.group(1)
        items = re.findall(r"<li>(.*?)</li>", anno_html, re.DOTALL)
        for item in items:
            # 结构: <a href="...">phrase</a> 中文释义
            a_match = re.search(r"<a[^>]*>(.*?)</a>", item, re.DOTALL)
            if a_match:
                phrase = strip_html_tags(a_match.group(1)).strip()
                # 提取 <a> 后面的中文释义
                zh_raw = re.sub(r"<a[^>]*>.*?</a>", "", item, flags=re.DOTALL)
                zh = strip_html_tags(zh_raw).strip()
                if phrase and zh:
                    result["phrases"].append((phrase, zh))

    # ── 判断是否真正有数据 ──
    if (
        not result["basic_meanings"]
        and not result["detail_meanings"]
        and not result["phonetic_uk"]
        and not result["phonetic_us"]
    ):
        return None

    return result


# ─── Free Dictionary API 解析 ────────────────────────────────────────────────

def parse_free_api(data, word):
    """从 Free Dictionary API 的 JSON 中提取音标和英文释义。
    
    Returns:
        dict: {
            "phonetic": str or None,
            "phonetics": list of dict,
            "meanings": list of dict,
        }
    """
    result = {"phonetic": None, "phonetics": [], "meanings": []}

    if not isinstance(data, list) or len(data) == 0:
        return result

    entry = data[0]
    result["phonetic"] = entry.get("phonetic")

    for p in entry.get("phonetics", []):
        result["phonetics"].append({
            "text": p.get("text"),
            "audio": p.get("audio", ""),
        })

    for m in entry.get("meanings", []):
        definitions = []
        for d in m.get("definitions", []):
            definitions.append({
                "definition": d.get("definition", ""),
                "example": d.get("example"),
                "synonyms": d.get("synonyms", []),
                "antonyms": d.get("antonyms", []),
            })
        result["meanings"].append({
            "partOfSpeech": m.get("partOfSpeech", ""),
            "definitions": definitions,
        })

    return result


# ─── 输出格式化 ──────────────────────────────────────────────────────────────

def print_header(word):
    """打印词典头部。"""
    width = 60
    print()
    print("╔" + "═" * width + "╗")
    title = f"  📖  {word}"
    print(f"║{title:<{width}}║")
    print("╚" + "═" * width + "╝")
    print()


def print_phonetics(phonetic_uk, phonetic_us, free_phonetic):
    """打印音标区域。"""
    has_any = phonetic_uk or phonetic_us or free_phonetic
    if not has_any:
        return

    print("┌─ 🎵 音 标 " + "─" * 48 + "┐")
    if phonetic_uk:
        print(f"│  英式 (UK)  │  {phonetic_uk}")
    if phonetic_us:
        print(f"│  美式 (US)  │  {phonetic_us}")
    if free_phonetic and not phonetic_uk and not phonetic_us:
        print(f"│  发音       │  {free_phonetic}")
    print("└" + "─" * 57 + "┘")
    print()


def print_basic_meanings(meanings):
    """打印基本释义。"""
    if not meanings:
        return

    print("┌─ 📝 基本释义 " + "─" * 46 + "┐")
    for pos, meaning in meanings:
        label = f"  {pos}"
        print(f"│ {label:<10} │  {meaning}")
    print("└" + "─" * 57 + "┘")
    print()


def print_detail_meanings(meanings):
    """打印详细释义。"""
    if not meanings:
        return

    print("┌─ 📚 详细释义 " + "─" * 46 + "┐")
    for i, (pos, items) in enumerate(meanings):
        if i > 0:
            print("│" + " " * 59 + "│")
        print(f"│  【{pos}】")
        for j, item in enumerate(items, 1):
            # 处理长文本折行
            wrapped = textwrap.fill(
                f"{j}. {item}", width=52, subsequent_indent="     "
            )
            for line in wrapped.split("\n"):
                print(f"│  {line:<55} │")
    print("└" + "─" * 57 + "┘")
    print()


def print_examples(examples):
    """打印例句。"""
    if not examples:
        return

    print("┌─ 💬 例 句 " + "─" * 48 + "┐")
    for i, (en, zh) in enumerate(examples[:8], 1):  # 最多显示8条
        if i > 1:
            print("│" + " " * 59 + "│")
        # 英文
        wrapped_en = textwrap.fill(
            f"{i}. {en}", width=52, subsequent_indent="   "
        )
        for line in wrapped_en.split("\n"):
            print(f"│  {line:<55} │")
        # 中文翻译
        wrapped_zh = textwrap.fill(
            f"   {zh}", width=52, subsequent_indent="      "
        )
        for line in wrapped_zh.split("\n"):
            print(f"│  {line:<55} │")
    print("└" + "─" * 57 + "┘")
    print()


def print_phrases(phrases):
    """打印词组搭配。"""
    if not phrases:
        return

    print("┌─ 🔗 词组搭配 " + "─" * 46 + "┐")
    for en, zh in phrases[:10]:
        print(f"│  {en:<25} {zh:<30} │")
    print("└" + "─" * 57 + "┘")
    print()


def print_free_api_info(api_data):
    """打印 Free Dictionary API 补充信息（英文释义、同反义词）。"""
    if not api_data or not api_data.get("meanings"):
        return

    meanings = api_data["meanings"]
    print("┌─ 🌐 英文释义 (FreeDictionary) " + "─" * 31 + "┐")
    for m in meanings[:3]:  # 最多显示3个词性
        pos = m["partOfSpeech"]
        print(f"│  【{pos}】")
        for d in m["definitions"][:2]:  # 每个词性最多2条定义
            wrapped = textwrap.fill(
                f"  • {d['definition']}", width=52, subsequent_indent="    "
            )
            for line in wrapped.split("\n"):
                print(f"│  {line:<55} │")
            # 同义词和反义词
            if d.get("synonyms"):
                syns = ", ".join(d["synonyms"][:5])
                print(f"│    近义词: {syns:<46} │")
            if d.get("antonyms"):
                ants = ", ".join(d["antonyms"][:5])
                print(f"│    反义词: {ants:<46} │")
    print("└" + "─" * 57 + "┘")
    print()


def print_footer():
    """打印页脚。"""
    print("─" * 60)
    print("  数据来源: dict.cn (海词词典) + api.dictionaryapi.dev")
    print()


# ─── 建议与纠错 ──────────────────────────────────────────────────────────────

def suggest_word(word):
    """尝试从 dict.cn 获取拼写建议。"""
    try:
        suggest_url = (
            "https://dict.cn/suggest.php?"
            + urllib.parse.urlencode({"q": word, "le": "eng"})
        )
        req = urllib.request.Request(suggest_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        # dict.cn 的 suggest 返回 HTML 片段，提取其中的链接
        suggestions = re.findall(
            r'<a[^>]*href="[^"]*/([^"/]+)"[^>]*>([^<]+)</a>', text
        )
        return [s[0] for s in suggestions if s[0] != word]
    except Exception:
        return []


# ─── 主逻辑 ──────────────────────────────────────────────────────────────────

def lookup_word(word):
    """查询单词并返回结构化结果。"""
    word = word.strip().lower()

    result = {
        "word": word,
        "dict_cn": None,
        "free_api": None,
        "error": None,
        "suggestions": [],
    }

    # ── 1. 查询 dict.cn ──
    try:
        html = http_get(DICT_CN_URL.format(urllib.parse.quote(word)))
        parsed = parse_dict_cn(html, word)
        if parsed is None:
            # 尝试获取建议
            result["suggestions"] = suggest_word(word)
            if not parsed:
                result["error"] = f"单词 '{word}' 在 dict.cn 中未找到"
        else:
            result["dict_cn"] = parsed
    except urllib.error.HTTPError as e:
        if e.code == 404:
            result["suggestions"] = suggest_word(word)
            result["error"] = f"单词 '{word}' 在 dict.cn 中未找到"
        else:
            result["error"] = f"dict.cn HTTP 错误: {e.code} {e.reason}"
    except urllib.error.URLError as e:
        result["error"] = f"网络错误 (dict.cn): {e.reason}"
    except Exception as e:
        result["error"] = f"dict.cn 解析错误: {e}"

    # ── 2. 查询 Free Dictionary API (作为补充) ──
    try:
        data = http_get(
            FREE_API_URL.format(urllib.parse.quote(word)), is_json=True
        )
        result["free_api"] = parse_free_api(data, word)
    except urllib.error.HTTPError:
        pass  # Free API 失败不影响主流程
    except urllib.error.URLError:
        pass
    except Exception:
        pass

    # ── 3. 如果 dict.cn 没有音标，尝试从 Free API 补充 ──
    if result["dict_cn"] and result["free_api"]:
        dc = result["dict_cn"]
        fa = result["free_api"]
        if not dc["phonetic_uk"] and not dc["phonetic_us"]:
            # 尝试使用 free API 的音标
            for p in fa.get("phonetics", []):
                if p.get("text"):
                    dc["phonetic_uk"] = p["text"]
                    break

    return result


def display_result(result):
    """格式化并显示查询结果。"""
    word = result["word"]
    dc = result["dict_cn"]

    print_header(word)

    if dc:
        # 音标
        free_phonetic = (
            result["free_api"].get("phonetic") if result["free_api"] else None
        )
        print_phonetics(
            dc.get("phonetic_uk"),
            dc.get("phonetic_us"),
            free_phonetic,
        )

        # 基本释义
        print_basic_meanings(dc.get("basic_meanings", []))

        # 详细释义
        print_detail_meanings(dc.get("detail_meanings", []))

        # 例句
        print_examples(dc.get("examples", []))

        # 词组搭配
        print_phrases(dc.get("phrases", []))

        # 英文释义补充
        if result["free_api"]:
            print_free_api_info(result["free_api"])

        print_footer()

    elif result["error"]:
        print(f"  ❌  {result['error']}")
        print()

        # 显示拼写建议
        if result["suggestions"]:
            print(f"  💡 您是否要找:")
            for s in result["suggestions"][:8]:
                print(f"     • {s}")
            print()

    else:
        print(f"  ❌  未能获取到 '{word}' 的任何信息")
        print()


# ─── 入口 ────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("用法: python translator.py <english_word>")
        print("示例: python translator.py hello")
        print("      python translator.py \"look forward to\"")
        sys.exit(1)

    word = " ".join(sys.argv[1:])

    print(f"  正在查询: {word} ...")
    result = lookup_word(word)
    display_result(result)


if __name__ == "__main__":
    main()
