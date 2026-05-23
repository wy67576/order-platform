#!/usr/bin/env python3.10
"""
小红书自动发布 - 定时任务脚本
每天自动发一篇，轮换不同方向的内容
"""
import sys, os, json, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_cover_v2 import make_cover_v2
from publish_note import publish

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")
LOG_FILE = os.path.join(BASE_DIR, "auto_publish.log")

# ============ 内容库 ============
POSTS = [
    # Python方向
    {
        "title": "Python爬虫实战｜一天学会抓数据",
        "text": "🐍 Python爬虫到底难不难？\n\n说实话，入门只需要3步：\n\n1️⃣ 学会requests发请求\n  import requests\n  r = requests.get(\"https://...\")\n  print(r.text)\n\n2️⃣ 学会解析HTML\n  用BeautifulSoup或lxml\n  soup.find(\"div\", class_=\"title\")\n\n3️⃣ 学会存数据\n  存成CSV或Excel\n  pandas直接搞定\n\n💡 爬虫最重要的是：\n• 目标清晰（先想好要什么数据）\n• 反爬策略（User-Agent、代理、延时）\n• 数据清洗（脏数据怎么处理）\n\n需要爬虫代码/数据分析帮忙的，可以直接私信我！",
        "theme": "深空",
        "subtitle": "爬虫入门到实战",
        "tags": ["Python", "爬虫", "编程", "数据"],
        "image": "cover_crawler.png",
    },
    # 数学建模方向
    {
        "title": "数学建模常用模型大全｜建议收藏",
        "text": "📚 数学建模最常用的10个模型\n\n1️⃣ 层次分析法（AHP）\n  适用：评价类问题（选方案、评优秀）\n  \n2️⃣ 多属性决策（TOPSIS）\n  适用：多指标评价\n  \n3️⃣ 灰色关联分析\n  适用：小样本数据关联分析\n  \n4️⃣ 模糊综合评价\n  适用：边界模糊的评价问题\n  \n5️⃣ 线性规划\n  适用：资源分配、优化问题\n  \n6️⃣ 整数规划\n  适用：选址、排班\n  \n7️⃣ 回归分析\n  适用：预测、因果关系分析\n  \n8️⃣ 聚类分析（K-means）\n  适用：数据分类、用户分群\n  \n9️⃣ 神经网络\n  适用：复杂模式识别\n  \n🔟 时间序列（ARIMA）\n  适用：预测类问题\n\n💡 需要数学建模辅导、代码实现，私信我！",
        "theme": "晨曦",
        "subtitle": "建模竞赛必备模型",
        "tags": ["数学建模", "算法", "竞赛", "模型"],
        "image": "cover_models.png",
    },
    # AI方向
    {
        "title": "普通人用AI赚钱的5种方式",
        "text": "💡 2025年普通人怎么用AI搞钱？\n\n1️⃣ AI代写文案\n  帮人写小红书文案、公众号文章\n  用Claude/Kimi一次生成10篇\n  客户自己改改用，200元/篇\n\n2️⃣ AI绘图接单\n  头像设计、海报制作\n  Midjourney出图，修一修就能卖\n  50~500元/张\n\n3️⃣ AI数据分析\n  帮学生/公司做数据分析报告\n  上传数据→自动分析→出图表\n  200~800元/份\n\n4️⃣ AI编程代做\n  帮留学生做作业、课程项目\n  用Cursor/Copilot效率翻倍\n  200~2000元/单\n\n5️⃣ AI知识付费\n  做个AI工具使用教程合集\n  一份资料卖多次\n  29.9~99元/份\n\n🚀 这些我都能做！需要帮忙私信我",
        "theme": "森系",
        "subtitle": "5条路子总有一条适合你",
        "tags": ["AI", "副业", "赚钱", "工具"],
        "image": "cover_ai_money.png",
    },
    # Python方向2
    {
        "title": "零基础学Python｜别踩这5个坑",
        "text": "🚫 自学Python最容易踩的5个坑\n\n❌ 坑1：一上来就啃书\n  《Python从入门到实践》是好书\n  但纯看书太枯燥，第3天就放弃了\n  ✅ 建议：跟着视频做项目，边做边学\n\n❌ 坑2：死磕语法\n  Python语法1周就能上手\n  别纠结装饰器、生成器这些高级特性\n  ✅ 先学会写能跑的程序再说\n\n❌ 坑3：不学调试\n  遇到报错就懵了\n  ✅ 学会看Traceback + 用print调试\n  \n❌ 坑4：不做项目\n  光学不练等于白学\n  ✅ 做个爬虫、做个数据分析、写个脚本\n  \n❌ 坑5：不懂搜索引擎\n  遇到问题硬想\n  ✅ 学会用Google/Stack Overflow找答案\n\n💡 需要Python辅导、项目帮忙的，私信我！",
        "theme": "极简白",
        "subtitle": "自学Python的血泪教训",
        "tags": ["Python", "零基础", "编程", "学习"],
        "image": "cover_pitfalls.png",
    },
    # 数据分析方向
    {
        "title": "Excel用户转Python指南｜效率翻10倍",
        "text": "📊 Excel用户为什么应该学Python？\n\n💡 场景对比：\n\n场景1：合并10个Excel文件\n  Excel：打开→复制→粘贴 × 10\n  Python：3行代码搞定\n  \n场景2：数据清洗（去重、填充空值）\n  Excel：筛选→删除→填充 × N次\n  Python：df.drop_duplicates().fillna()\n  \n场景3：分析100万行数据\n  Excel：卡死/崩溃\n  Python：几秒钟出结果\n  \n📌 最实用的Pandas操作：\n• read_excel() — 读Excel\n• df.head() — 看前几行\n• df.describe() — 统计描述\n• df.groupby() — 分组汇总\n• df.plot() — 直接出图\n\n💡 Python数据分析有需要帮忙的，私信我！",
        "theme": "莫兰迪",
        "subtitle": "数据分析效率提升指南",
        "tags": ["数据分析", "Excel", "Python", "效率"],
        "image": "cover_excel2py.png",
    },
    # AI工具方向
    {
        "title": "5款国产免费AI工具｜学生党必看",
        "text": "🇨🇳 2025年最好用的国产AI工具\n\n1️⃣ DeepSeek\n  • 数学和编程超强\n  • 完全免费，不限次数\n  • 上下文1M tokens（能读整本书）\n  \n2️⃣ Kimi（月之暗面）\n  • 超长文档处理（20万字+）\n  • 上传PDF/Excel直接分析\n  • 联网搜索信息\n  \n3️⃣ 通义千问（阿里）\n  • 数据分析超强\n  • 代码解释器（上传文件出图表）\n  • 文档翻译、总结\n  \n4️⃣ 豆包（字节跳动）\n  • 语音对话流畅\n  • AI绘画免费\n  • 适合日常使用\n  \n5️⃣ 文心一言（百度）\n  • 中文理解最准\n  • 适合写中文内容\n  • 和百度生态联动\n\n💡 需要AI工具使用指导、工作流搭建，私信我！",
        "theme": "霓虹",
        "subtitle": "好用不花钱，建议收藏",
        "tags": ["AI", "工具", "免费", "国产"],
        "image": "cover_ai_tools.png",
    },
]

def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def main():
    """自动发布一篇笔记"""
    log("=" * 50)
    log("开始自动发文任务")

    # 随机选一篇（或者按日期轮换）
    day = time.localtime().tm_yday
    post = POSTS[day % len(POSTS)]

    log(f"选中: {post['title']}")

    # 生成封面
    fname = post["image"]
    try:
        path = make_cover_v2(
            post["title"].split("｜")[0] if "｜" in post["title"] else post["title"],
            post["subtitle"],
            post["tags"],
            post["theme"],
            fname,
        )
        log(f"封面生成: {path}")
    except Exception as e:
        log(f"封面生成失败: {e}")
        path = None

    # 发布
    success = False
    try:
        success = publish(post["title"], post["text"], path)
        if success:
            log(f"✅ 发布成功: {post['title']}")
        else:
            log(f"⚠️ 发布可能失败: {post['title']}")
    except Exception as e:
        log(f"❌ 发布异常: {e}")

    log("自动发文任务结束\n")
    return success

if __name__ == "__main__":
    main()
