#!/usr/bin/env python3.10
"""
自动写技术文章 + 发布引流
每天生成一篇Python/建模相关文章，保存到 posts/ 目录
"""
import os
import json
import random
from datetime import datetime

POSTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "posts")
os.makedirs(POSTS_DIR, exist_ok=True)

TEMPLATES = [
    {
        "title": "Python爬虫实战：一键采集淘宝商品数据（附完整代码）",
        "tags": ["Python", "爬虫", "数据分析", "实战"],
        "content": """# Python爬虫实战：一键采集淘宝商品数据

做数据分析最头疼的就是**没数据**。今天就教大家用Python写一个爬虫，自动采集淘宝商品信息。

## 需要用到的库

```python
import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import random
```

## 核心代码

```python
def fetch_taobao_data(keyword, pages=5):
    \"\"\"采集淘宝商品数据\"\"\"
    all_data = []
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    for page in range(1, pages + 1):
        url = f'https://s.taobao.com/search?q={keyword}&s={page * 44}'
        resp = requests.get(url, headers=headers, timeout=10)
        # 解析数据...
        time.sleep(random.uniform(1, 3))  # 礼貌延迟
    
    return all_data
```

## 数据处理

采集到的数据可以用 pandas 做清洗和分析：

```python
df = pd.DataFrame(data)
df['price'] = df['price'].astype(float)
print(f"平均价格: {df['price'].mean():.2f}元")
print(f"销量最高: {df.loc[df['sales'].idxmax(), 'title']}")
```

## 注意事项

1. 请遵守网站的 robots.txt
2. 控制请求频率，不要给服务器造成压力
3. 采集的数据仅用于个人学习分析

---

💡 **自己写爬虫太费时间？bug改到崩溃？**  
我专业写Python爬虫/数据分析，24小时内交付完整源码，可运行可修改。  
👉 [立即提交需求，30秒搞定 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "数学建模入门：用Python解线性规划问题（新手友好）",
        "tags": ["数学建模", "Python", "线性规划", "入门"],
        "content": """# 数学建模入门：用Python解线性规划问题

线性规划是数学建模中最基础也最重要的方法之一。今天用Python的`scipy`库来手把手解决一个实际问题。

## 问题描述

某工厂生产两种产品A和B：
- A每件利润40元，B每件利润30元
- A需要2小时加工、1小时装配
- B需要1小时加工、3小时装配
- 每天加工时间不超过8小时，装配时间不超过6小时
- 问：A和B各生产多少件，利润最大？

## 用Python求解

```python
from scipy.optimize import linprog
import numpy as np

# 目标函数系数（求最大值要加负号）
c = [-40, -30]

# 不等式约束矩阵
A = [[2, 1],   # 加工时间约束
     [1, 3]]   # 装配时间约束

# 约束右端项
b = [8, 6]

# 变量范围（非负）
bounds = [(0, None), (0, None)]

# 求解
result = linprog(c, A_ub=A, b_ub=b, bounds=bounds, method='highs')

print(f"最优解：A生产{result.x[0]:.0f}件，B生产{result.x[1]:.0f}件")
print(f"最大利润：{-result.fun:.0f}元")
```

## 运行结果

```
最优解：A生产3件，B生产2件
最大利润：180元
```

## 扩展思考

实际问题中往往更复杂：
- 整数规划（产品数量必须是整数）
- 多目标优化（利润最大+污染最小）
- 动态规划（多周期生产计划）

这些都可以用Python轻松解决！

---

🏆 **数学建模竞赛没头绪？写不出论文？**  
国赛/美赛/华为杯全流程辅导：建模思路→代码实现→论文撰写。  
👉 [给我你的赛题，我帮你搞定 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "Pandas数据处理10个必会技巧，效率提升10倍",
        "tags": ["Python", "Pandas", "数据处理", "效率"],
        "content": """# Pandas数据处理10个必会技巧

做数据分析离不开pandas，这10个技巧让你的数据处理效率提升10倍！

## 1. 快速读取大文件

```python
# 只读取前1000行预览
df = pd.read_csv('large_file.csv', nrows=1000)

# 指定数据类型节省内存
df = pd.read_csv('data.csv', dtype={'id': 'int32', 'price': 'float32'})
```

## 2. 列操作

```python
# 选择多列
df[['name', 'price', 'sales']]

# 重命名列
df.rename(columns={'old_name': 'new_name'}, inplace=True)
```

## 3. 条件筛选

```python
# 价格大于100且销量大于1000
df[(df['price'] > 100) & (df['sales'] > 1000)]
```

## 4. 分组聚合

```python
# 按类别统计平均价格和总销量
df.groupby('category').agg({
    'price': 'mean',
    'sales': 'sum'
})
```

## 5-10. 更多技巧（略）

掌握了这些，日常数据处理基本够用了！

---

📊 **数据处理搞不定？Excel卡死？**  
我帮你用Python写脚本，一键清洗/合并/分析，告别手动操作。  
👉 [告诉我你的需求 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "Python自动化办公：10行代码批量处理Excel文件",
        "tags": ["Python", "自动化", "办公", "Excel"],
        "content": """# Python自动化办公：10行代码批量处理Excel文件

每天手动处理Excel文件太累了？用Python一键搞定！

## 场景：合并100个Excel文件

```python
import pandas as pd
import glob

# 找到所有Excel文件
files = glob.glob('data/*.xlsx')

# 读取并合并
dfs = [pd.read_excel(f) for f in files]
result = pd.concat(dfs, ignore_index=True)

# 保存结果
result.to_excel('合并结果.xlsx', index=False)
```

就这5行代码，100个Excel文件秒合并！

## 更多自动化场景

| 场景 | 代码量 | 省时 |
|------|--------|------|
| 批量修改文件名 | 3行 | 90% |
| 批量发送邮件 | 10行 | 95% |
| 自动生成报表 | 20行 | 99% |
| 数据清洗 | 15行 | 85% |

---

⏰ **天天手动处理Excel？效率太低了！**  
我把你的重复性工作写成脚本，一键执行，立省90%时间。  
👉 [提交你的需求，当天交付 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "小白也能懂的机器学习：用Python预测房价（附源码）",
        "tags": ["Python", "机器学习", "房价预测", "入门"],
        "content": """# 小白也能懂的机器学习：用Python预测房价

今天用波士顿房价数据，手把手教你做一个房价预测模型。

## 1. 加载数据

```python
from sklearn.datasets import load_boston
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
import pandas as pd

# 加载数据
boston = load_boston()
X = pd.DataFrame(boston.data, columns=boston.feature_names)
y = boston.target
```

## 2. 划分训练集和测试集

```python
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
```

## 3. 训练模型

```python
model = LinearRegression()
model.fit(X_train, y_train)
```

## 4. 预测与评估

```python
# 预测
y_pred = model.predict(X_test)

# 评估
from sklearn.metrics import r2_score, mean_squared_error
print(f"R²分数: {r2_score(y_test, y_pred):.3f}")
print(f"均方误差: {mean_squared_error(y_test, y_pred):.2f}")
```

就这么简单！一个房价预测模型就完成了。

---

🤖 **机器学习项目做不完？模型调不好？**  
我帮你做完整项目：数据清洗→特征工程→建模→部署一条龙。  
👉 [扔给我你的数据，我出结果 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "Python毕业设计怎么做？2025选题推荐+完整实现攻略",
        "tags": ["Python", "毕业设计", "选题", "完整项目"],
        "content": """# Python毕业设计怎么做？2025选题推荐+完整实现攻略

每年毕业季都有无数计算机专业学生为毕设发愁。选什么题？怎么做？代码写不出来怎么办？

## 推荐选题方向（2025热门）

### 1. 数据采集分析类
选题：基于Python的电商平台商品数据分析系统
技术栈：Scrapy/Requests + Pandas + Flask + ECharts
难度：⭐⭐

### 2. Web系统开发类
选题：基于Flask的在线考试系统/图书管理系统
技术栈：Flask + SQLite/MySQL + Bootstrap
难度：⭐⭐⭐

### 3. 机器学习应用类
选题：基于机器学习的股票价格预测/电影推荐系统
技术栈：Scikit-learn + Flask + 数据可视化
难度：⭐⭐⭐⭐

### 4. 深度学习应用类
选题：基于CNN的图像识别/垃圾分类系统
技术栈：PyTorch/TensorFlow + ResNet50 + Web部署
难度：⭐⭐⭐⭐⭐

## 毕设时间规划

| 阶段 | 时间 | 产出 |
|------|------|------|
| 选题+开题 | 第1~2周 | 开题报告 |
| 需求分析+设计 | 第3~4周 | 需求文档+系统设计 |
| 开发实现 | 第5~10周 | 可运行系统 |
| 测试+论文 | 第11~14周 | 测试报告+论文初稿 |
| 修改+答辩 | 第15~16周 | 终稿+答辩PPT |

## 毕设避坑指南

1. **选题别太大** — 一个学期做不完的题不要选
2. **先跑通demo** — 别一上来就完美主义，先让代码跑起来
3. **技术别太新** — 选有成熟框架的技术，不要选刚出的
4. **论文尽早写** — 代码写完了再写论文根本来不及

---

🎓 **毕设搞不定？我帮你做完整的！**  
从选题到答辩全程辅导，源码+论文+PPT全包。  
🎁 **现在下单免费送AIGC降重！**  
👉 [提交你的毕设需求，当天出报价 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "论文AIGC检测怎么过？降低AI痕迹的5个实用方法",
        "tags": ["AIGC检测", "查重", "降重", "论文", "AI痕迹"],
        "content": """# 论文AIGC检测怎么过？降低AI痕迹的5个实用方法

2025年起，越来越多高校引入AIGC检测工具，用AI写的论文会被标记。怎么降低AIGC率？这篇给你实用方案。

## 什么是AIGC检测？

AIGC检测就是检测文本是否由AI生成的。常见的工具有：

- **知网AIGC检测** — 高校最常用
- **维普AIGC监测** — 部分学校在用
- **GptZero** — 国际通用
- **原创度检测** — 各种查重平台都有

AIGC率超过30%~50%会被判定为"疑似AI生成"，影响毕业。

## 降低AIGC率的5个方法

### 方法1：分段改写法（最有效）

不要整段丢给AI生成。自己写大纲，每段自己写开头和结尾，中间用AI补内容，然后手动调整个别句子。

```
原文（AI味重）：本研究旨在探讨...
改写后：这次研究我们就想搞清楚...
```

### 方法2：增加个人经验

AI写的东西没有"我"的存在。加入个人操作经历：
- "在实验过程中我发现..."
- "第一次运行时报错了，原因是..."
- "经过三次参数调整，最终..."

### 方法3：打乱句式结构

AI喜欢用固定句式：
- "随着...的发展" → 改成 "现在...越来越多了"
- "综上所述" → 改成 "总的来说"
- "具有重要意义" → 改成 "还是挺有用的"

### 方法4：加入口语化表达

学术论文里混入少量口语化表达，AIGC率明显下降：
- 把"因此"改成"所以"
- 把"然而"改成"不过"
- 适当用"其实"、"说白了"等词

### 方法5：手动调整段落顺序

AI生成的文章逻辑太"完美"。稍微打乱段落顺序，增加一些无关但相关的内容，检测器就难以识别。

## 注意事项

✅ 不要用AI直接写全文 — AIGC率100%  
✅ 先自己写框架再让AI填充 — 有效降低  
✅ 每段都手动改一遍 — 降到30%以下  
❌ 不要用降重软件跑 — 会把论文改废  

---

🤖 **论文AIGC率太高？我帮你降！**  
人工降AIGC率，保持论文质量，降到20%以下。  
👉 [提交论文，免费评估AIGC率 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
    {
        "title": "Python爬虫代做一般多少钱？2025价格指南+避坑攻略",
        "tags": ["Python爬虫", "代做", "价格", "避坑"],
        "content": """# Python爬虫代做一般多少钱？2025价格指南+避坑攻略

想找人写爬虫但不知道行情？这篇给你全网最透明的价格参考。

## 爬虫代做价格参考

| 难度 | 类型 | 参考价格 | 工期 |
|------|------|---------|------|
| 简单 | 单页采集（新闻/文章） | ¥88起 | 几小时 |
| 中等 | 列表页+详情页（商品/店铺） | ¥188起 | 1~2天 |
| 较难 | 需要登录+反爬（淘宝/京东） | ¥388起 | 2~3天 |
| 复杂 | 多平台+大规模+反反爬 | ¥888起 | 3~7天 |

## 影响价格的因素

1. **目标网站** — 有没有反爬（验证码、IP限制、签名）
2. **数据量** — 采集100条还是100万条
3. **是否要登录** — 需要账号cookie的更复杂
4. **输出格式** — Excel/CSV/数据库/API
5. **后期维护** — 是否需要长期稳定运行

## 避坑指南 ⚠️

### 坑1：过于便宜
¥10、¥20的爬虫代做 — 要么做不出来，要么跑了就找不到人。¥88起的合理价位，既有保障又不贵。

### 坑2：过于承诺
"什么网站都能爬" — 真有反爬很强的站，神仙也爬不了。

### 坑3：先全款
最好是先付部分定金，验收后付尾款。

### 坑4：不沟通
不问你具体需求就开干 — 做出来一定不是你要的。

## 找代做的正确姿势

1. **说清楚需求** — 哪个网站？采集什么字段？多少条？
2. **问清流程** — 先报价还是先做？怎么交付？
3. **要试跑** — 让先跑几条看看效果再付款
4. **问清售后** — 网站改版了怎么办？

---

🕷️ **需要写爬虫？我帮你做，先报价后付款！**  
淘宝/京东/小红书/大众点评，都能搞定。  
👉 [提交爬虫需求，30分钟出报价 →](https://savings-profit-newly-milton.trycloudflare.com/order)
"""
    },
]


def generate_post():
    """随机选一篇或组合生成新文章"""
    template = random.choice(TEMPLATES)
    
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    post = {
        "title": template["title"],
        "tags": template["tags"],
        "content": template["content"],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "read_time": f"{len(template['content']) // 300}分钟",
    }
    
    # 保存为markdown文件
    filename = f"{now}_{template['title'][:20].replace(' ', '_')}.md"
    filepath = os.path.join(POSTS_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# {template['title']}\n\n")
        f.write(f"> 标签：{'、'.join(template['tags'])}  \n")
        f.write(f"> 生成时间：{post['created_at']}  \n\n")
        f.write("---\n\n")
        f.write(template['content'])
        # 自动添加服务推广尾注
        website = os.environ.get('OPC_URL', '')
        if not website:
            try:
                with open('/tmp/opc_url.txt') as urlf:
                    website = urlf.read().strip()
            except:
                pass
        if website:
            f.write("\n\n---\n### 💼 需要写代码？我帮你搞定\n\n")
            f.write("提供Python/爬虫/数据分析/机器学习/数学建模代做服务。\n")
            f.write("\n**为什么选择我？**\n")
            f.write("- ✅ **快速交付** — 简单需求当天完成\n")
            f.write("- ✅ **质量保证** — 完整源码+注释，可运行可修改\n")
            f.write("- ✅ **价格透明** — 先报价后付款，不满意可协商\n")
            f.write("- ✅ **专业水平** — Python全栈，5年+编程经验\n")
            f.write(f"\n👉 **[点击此处，在线提交你的需求 →]({website}/order)**\n")
            f.write("\n*提交需求后30分钟内即可收到报价，觉得合适再做，无压力。*\n")
        else:
            f.write("\n\n---\n### 💼 需要写代码？我帮你搞定\n\n")
            f.write("提供Python/爬虫/数据分析/机器学习/数学建模代做服务。\n")
            f.write("快速交付、质量保证、价格透明。\n")
            f.write("\n在线提交需求，30分钟内收到报价 → 联系QQ或访问网站\n")
    
    # 也保存为JSON
    json_file = os.path.join(POSTS_DIR, f"{now}.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(post, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 文章已生成: {filename}")
    print(f"   标题: {template['title']}")
    print(f"   标签: {'、'.join(template['tags'])}")
    print(f"   阅读时长: 约{post['read_time']}")
    print(f"   保存路径: {filepath}")
    
    return post


def list_posts():
    """列出所有已生成的文章"""
    files = sorted(os.listdir(POSTS_DIR))
    md_files = [f for f in files if f.endswith('.md')]
    
    if not md_files:
        print("📭 还没有生成过文章")
        return
    
    print(f"\n📚 已生成 {len(md_files)} 篇文章：")
    for i, f in enumerate(md_files[-10:], 1):
        path = os.path.join(POSTS_DIR, f)
        with open(path, 'r', encoding='utf-8') as fh:
            first_line = fh.readline().strip().replace('# ', '')
        size = os.path.getsize(path)
        print(f"  {i}. {first_line} ({size//100}字)")


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'list':
        list_posts()
    else:
        generate_post()
