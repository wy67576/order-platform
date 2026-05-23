#!/usr/bin/env python3
"""
Quote Agent — 需求报价插件
根据客户需求自动分析复杂度、估算工时、生成报价清单。

用法:
    from quote_agent import QuoteAgent

    agent = QuoteAgent()
    result = agent.analyze("写一个简单的网页爬虫")
    print(result["quote_md"])    # markdown格式报价单
    print(result["quote_json"])  # JSON格式元数据

命令行:
    python3 quote_agent.py "写一个Python爬虫抓取豆瓣电影Top250"
    python3 quote_agent.py --json "需求描述"   # 仅输出JSON
"""

import re
import json
import sys
import argparse
from datetime import datetime
from pathlib import Path

# ─────────────────────────────────────────────
# 关键词库：需求类型识别
# ─────────────────────────────────────────────
TYPE_KEYWORDS = {
    "frontend": [
        "前端", "网页", "页面", "UI", "界面", "前端开发",
        "HTML", "CSS", "JavaScript", "JS", "React", "Vue", "Angular",
        "小程序", "H5", "移动端", "响应式", "Bootstrap", "Tailwind",
        "组件", "动画", "Canvas", "WebGL", "切图", "静态网站",
    ],
    "backend": [
        "后端", "API", "接口", "数据库", "爬虫", "脚本", "自动化",
        "服务器", "SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis",
        "Django", "Flask", "FastAPI", "Spring", "Node", "Express",
        "RESTful", "GraphQL", "微服务", "Docker", "部署", "Nginx",
    ],
    "fullstack": [
        "全栈", "前后端", "完整系统", "平台", "网站", "管理系统",
        "后台+前端", "CMS", "电商", "博客系统", "社区", "论坛",
    ],
    "data": [
        "数据", "分析", "可视化", "报表", "图表", "Pandas",
        "机器学习", "AI", "人工智能", "模型", "训练", "预测",
        "统计", "Numpy", "Matplotlib", "ECharts", "Tableau",
        "清洗", "ETL", "数据挖掘", "大模型", "LLM",
    ],
    "algorithm": [
        "算法", "数学", "建模", "优化", "计算", "递归", "动态规划",
        "排序", "搜索", "图论", "数论", "密码", "加密",
    ],
}

# ─────────────────────────────────────────────
# 复杂度判定
# ─────────────────────────────────────────────
COMPLEXITY_KEYWORDS = {
    "simple": [
        "简单", "小", "基本", "入门", "演示", "示例", "demo",
        "练手", "学习", "测试", "单个", "一个",
    ],
    "complex": [
        "复杂", "大型", "企业", "生产", "高并发", "分布式",
        "系统", "平台", "全套", "完整方案", "架构", "微服务",
        "集群", "多端", "App+Web", "实时", "流式",
    ],
}

# 基础工时（小时）
HOURS_BY_COMPLEXITY = {
    "simple": 2,
    "medium": 6,
    "complex": 20,
}

# 单价（元/小时）— 比市场价低30~50%
# 市场学生价¥50~80/h，我们取偏低端
RATE_BY_TYPE = {
    "frontend": 50,
    "backend": 60,
    "fullstack": 60,
    "data": 60,
    "algorithm": 90,   # 数学建模方向
}

# 类型中文名（用于显示）
TYPE_NAMES = {
    "frontend": "前端开发",
    "backend": "后端开发",
    "fullstack": "全栈开发",
    "data": "数据分析/AI",
    "algorithm": "算法实现",
}

# 类型短名（用于报价项名称）
TYPE_SHORT = {
    "frontend": "前端",
    "backend": "后端",
    "fullstack": "全栈",
    "data": "数据",
    "algorithm": "算法",
}


class QuoteAgent:
    """需求报价代理 — 输入需求文本，输出报价清单"""

    def __init__(self, rate_override: dict | None = None):
        """
        Args:
            rate_override: 可选，覆盖默认单价，如 {"backend": 200}
        """
        self.rates = dict(RATE_BY_TYPE)
        if rate_override:
            self.rates.update(rate_override)

    # ── 关键词匹配评分 ──────────────────────────
    @staticmethod
    def _match_score(text: str, keywords: list[str]) -> int:
        """统计 text 中命中 keywords 的个数"""
        text_lower = text.lower()
        return sum(1 for kw in keywords if kw.lower() in text_lower)

    # ── 类型判定 ────────────────────────────────
    def detect_type(self, requirement: str) -> str:
        """返回需求类型: frontend / backend / fullstack / data / algorithm"""
        scores = {
            t: self._match_score(requirement, kws)
            for t, kws in TYPE_KEYWORDS.items()
        }
        # 全栈：同时命中前端+后端各 ≥ 2，或直接命中 fullstack 关键词
        if scores.get("fullstack", 0) >= 1:
            return "fullstack"
        if scores.get("frontend", 0) >= 2 and scores.get("backend", 0) >= 2:
            return "fullstack"

        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "backend"  # 默认按后端

    # ── 复杂度判定 ──────────────────────────────
    @staticmethod
    def detect_complexity(requirement: str) -> str:
        """返回 simple / medium / complex"""
        simple_score = QuoteAgent._match_score(requirement, COMPLEXITY_KEYWORDS["simple"])
        complex_score = QuoteAgent._match_score(requirement, COMPLEXITY_KEYWORDS["complex"])

        # 文字长度辅助判断
        length_bonus = 1 if len(requirement) > 200 else 0

        if complex_score >= 2 or (complex_score >= 1 and length_bonus):
            return "complex"
        if simple_score >= 2 and complex_score == 0:
            return "simple"
        return "medium"

    # ── 工时估算 ────────────────────────────────
    def estimate_hours(self, complexity: str, requirement: str) -> float:
        """返回估算工时（小时）"""
        base = HOURS_BY_COMPLEXITY.get(complexity, 6)
        # 需求字数调整: 超过300字加20%
        if len(requirement) > 300:
            base *= 1.2
        return round(base, 1)

    # ── 主分析方法 ──────────────────────────────
    def analyze(self, requirement: str, customer_name: str = "") -> dict:
        """
        分析需求并生成报价。

        Returns:
            dict with keys:
                - quote_md:  Markdown 格式报价单
                - quote_json: dict (包含 type, complexity, hours, rate, total, items...)
        """
        req_type = self.detect_type(requirement)
        complexity = self.detect_complexity(requirement)
        hours = self.estimate_hours(complexity, requirement)
        rate = self.rates.get(req_type, 150)
        total = round(hours * rate)

        # ── 构建 JSON 元数据 ──
        quote_json = {
            "version": "1.0",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "customer": customer_name or "客户",
            "requirement": requirement,
            "analysis": {
                "type": req_type,
                "type_name": TYPE_NAMES.get(req_type, req_type),
                "complexity": complexity,
                "complexity_name": {"simple": "简单", "medium": "中等", "complex": "复杂"}[complexity],
                "estimated_hours": hours,
                "hourly_rate": rate,
            },
            "quote": {
                "subtotal": total,
                "items": [
                    {
                        "name": f"{TYPE_SHORT.get(req_type, req_type)}开发",
                        "hours": hours,
                        "rate": rate,
                        "amount": total,
                    }
                ],
            },
        }

        # ── 构建 Markdown 报价单 ──
        cname = {"simple": "⭐ 简单", "medium": "⭐⭐ 中等", "complex": "⭐⭐⭐ 复杂"}[complexity]
        md = self._build_markdown(requirement, req_type, complexity, hours, rate, total, customer_name)

        return {"quote_md": md, "quote_json": quote_json}

    # ── Markdown 渲染 ───────────────────────────
    def _build_markdown(
        self,
        requirement: str,
        req_type: str,
        complexity: str,
        hours: float,
        rate: int,
        total: int,
        customer: str,
    ) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cname = {"simple": "⭐ 简单", "medium": "⭐⭐ 中等", "complex": "⭐⭐⭐ 复杂"}[complexity]
        tname = TYPE_NAMES.get(req_type, req_type)
        sname = TYPE_SHORT.get(req_type, req_type)

        return f"""# 📋 需求报价单

> 生成时间：{now}
> 客户：{customer or "客户"}

---

## 📝 需求概述

{requirement[:500]}{"..." if len(requirement) > 500 else ""}

---

## 🔍 需求分析

| 维度       | 判定                              |
| ---------- | --------------------------------- |
| **需求类型** | {tname}                           |
| **复杂度**   | {cname}                           |
| **预估工时** | **{hours} 小时**                  |

---

## 💰 报价明细

| 项目           | 工时       | 单价（元/h） | 小计       |
| -------------- | ---------- | ------------ | ---------- |
| {sname}开发    | {hours}h   | ¥{rate}      | ¥{total}   |

---

## 📊 总计

| 项目     | 金额      |
| -------- | --------- |
| **合计** | **¥{total}** |

> ⚠️ 以上报价为AI自动估算，最终价格以人工确认为准。
> 📞 如有疑问请联系客服，可提供更精准的估价。
"""


# ─────────────────────────────────────────────
# 命令行入口
# ─────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Quote Agent - 需求报价插件")
    parser.add_argument("requirement", nargs="?", default="", help="客户需求描述")
    parser.add_argument("--json", action="store_true", help="仅输出 JSON 格式")
    parser.add_argument("--name", default="", help="客户名称")
    parser.add_argument("--file", default="", help="从文件读取需求")
    args = parser.parse_args()

    # 读取需求
    requirement = args.requirement
    if args.file:
        requirement = Path(args.file).read_text(encoding="utf-8")
    if not requirement:
        print("请提供需求描述，用法: python3 quote_agent.py \"需求描述\"")
        sys.exit(1)

    agent = QuoteAgent()
    result = agent.analyze(requirement, customer_name=args.name)

    if args.json:
        print(json.dumps(result["quote_json"], ensure_ascii=False, indent=2))
    else:
        print(result["quote_md"])


if __name__ == "__main__":
    main()
