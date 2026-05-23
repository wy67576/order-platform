# Python爬虫实战：一键采集淘宝商品数据（附完整代码）

> **标签**：`Python` `爬虫` `数据分析` `实战`  
> **预计阅读**：3分钟

---

做数据分析最头疼的就是 **没数据**。今天就教大家用 Python 写一个爬虫，自动采集淘宝商品信息，让你从此告别"无米之炊"。

---

## 一、需要用到的库

```python
import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import random
```

| 库 | 用途 |
|---|------|
| `requests` | 发送 HTTP 请求，获取网页内容 |
| `pandas` | 数据清洗与分析 |
| `BeautifulSoup` | 解析 HTML，提取数据 |
| `time` / `random` | 控制请求频率，模拟人类行为 |

---

## 二、核心代码

```python
def fetch_taobao_data(keyword, pages=5):
    """采集淘宝商品数据"""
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

### 代码要点解析

1. **User-Agent 伪装**：设置浏览器标识，避免被反爬
2. **分页处理**：淘宝每页 44 条商品，通过 `s` 参数翻页
3. **礼貌延迟**：每次请求后随机等待 1~3 秒，降低被封风险
4. **超时保护**：`timeout=10` 防止请求卡死

---

## 三、数据处理与分析

采集到的数据用 pandas 清洗后，可以直接做分析：

```python
df = pd.DataFrame(data)
df['price'] = df['price'].astype(float)

print(f"平均价格: {df['price'].mean():.2f}元")
print(f"最高销量: {df.loc[df['sales'].idxmax(), 'title']}")
print(f"商品总数: {len(df)}")
```

### 可以分析的方向

- 📊 **价格分布**：直方图看哪个价位段竞争最激烈
- 🔥 **销量排行**：找出爆款商品的共同特征
- 🏷️ **关键词分析**：商品标题中的高频词提取
- 📈 **店铺分析**：头部店铺的集中度

---

## 四、注意事项 ⚠️

1. **遵守 robots.txt** — 采集前先检查站点规则
2. **控制频率** — 别把爬虫写成 DDOS 攻击
3. **仅用于学习** — 采集的数据不要商用
4. **反爬升级** — 淘宝有较严格的反爬机制，实际使用建议加上 Cookie 和代理池

---

## 五、进阶建议

> 想稳定采集大型电商平台？推荐以下方案：

| 方案 | 难度 | 稳定性 |
|------|------|--------|
| 本脚本 + 代理池 | ⭐⭐ | 中等 |
| Selenium 自动化 | ⭐⭐⭐ | 较高 |
| API 接口接入 | ⭐ | 最高（需申请） |

---

如果这篇文章对你有帮助，欢迎 **点赞 + 收藏** 📌，后续还会分享更多 Python 实战技巧！

---

*本文由 AI 辅助生成，仅供学习参考。*
