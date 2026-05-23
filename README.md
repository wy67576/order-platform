# 🚀 码上帮 · 编程代做接单平台

> **Python编程 · 自动化开发 · 数学建模 · 毕业设计 · AIGC降重**

[![Flask](https://img.shields.io/badge/Flask-2.3%2B-blue?logo=flask)](https://flask.palletsprojects.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-brightgreen?logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

自动化接单平台，集成**AI报价咨询、订单管理、自动推广（小红书/SEO/博客）、OPC流水线**。客户提交需求 → AI自动报价洽谈 → 你确认收款 → 自动开工交付。

---

## 📋 服务与价格

| 服务类别 | 价格区间 | 说明 |
|---------|---------|------|
| ⚙️ **Python自动化** | ¥50 ~ ¥800 | 爬虫/自动脚本/批量表格/Web开发 |
| 🏆 **数学建模** | ¥90 ~ ¥800 | 国赛/美赛/华为杯/建模作业 |
| 🎓 **毕业设计** | ¥288 ~ ¥1,500 | 完整项目+论文辅导 |
| 🤖 **AIGC降重** | ¥50 ~ ¥300 | 人工降重+知网检测套餐 |
| 🎁 **毕设福利** | 免费 | 下单毕设送AIGC降重 |

> 💡 **定价策略**：低于市场价50~80%，30分钟出报价，先报价后付款。

---

## ✨ 核心功能

### 🧠 AI智能报价
- 客户提交需求描述 → AI自动分析复杂度 → 30分钟输出精准报价
- 时薪 ¥50~90 透明计算，无隐藏费用

### 💬 AI在线咨询
- 客户可在网站直接咨询，AI自动回复技术问题
- 支持实时聊天线程，客户可随时查询对话记录

### 💳 安全付款流程
```
客户下单 → 付款到账 → 你确认收款(Admin) → 自动开工 → 交付验收
```
**先付款后开工，杜绝被骗！** 付款状态有独立"待确认"环节，确认到账后才进入工作流。

### 📢 自动推广矩阵
| 渠道 | 状态 | 频率 |
|------|:---:|:----:|
| 📕 小红书 | ✅ 已接入 | 每天10:00 |
| 📝 技术博客 | ✅ 每日生成 | 每天9:00 |
| 🔍 SEO Ping | ✅ 已接入 | 每天10:00 |
| 🐙 GitHub | ✅ README推广 | 持续 |

内容由AI自动生成，覆盖编程/数学建模/毕设三大方向。

### ⚡ OPC流水线
通过文件触发自动工作流，接入项目即自动执行：
1. 客户确认付款 → `order_pipeline/` 生成JSON触发器
2. Agent检测到新订单 → 自动处理
3. 完成产物写入 `output/` 目录

---

## 🏗️ 技术栈

| 组件 | 技术 |
|------|------|
| 后端框架 | Flask + Jinja2 |
| 身份认证 | JWT + Cloudflare Access |
| 前端 | 原生HTML/CSS + 响应式设计 |
| 数据库 | JSON文件存储（零依赖） |
| 支付 | 虎皮椒/PayJS API |
| 推广 | Playwright自动化 + SEO |
| 部署 | Cloudflare Tunnel |

---

## 🚀 快速开始

```bash
# 克隆
git clone https://github.com/wy67576/order-platform.git
cd order-platform

# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export FLASK_SECRET_KEY="your-secret-key"
export JWT_SECRET="your-jwt-secret"
export ADMIN_PASSWORD="your-admin-password"
export ADMIN_EMAIL="your-email@example.com"

# 运行
python3 app.py
```

访问 `http://localhost:5000` 查看网站，`http://localhost:5000/admin` 管理后台。

---

## 📁 项目结构

```
order-platform/
├── app.py                 # Flask主应用（含SEO路由）
├── quote_agent.py         # AI报价引擎
├── consult.py             # 咨询洽谈系统
├── auto_post.py           # 自动内容生成与推广
├── publish_note.py        # 小红书自动发文
├── payment_verify.py      # 付款验证
├── templates/             # HTML模板（响应式）
│   ├── index.html         # 首页
│   ├── pricing.html       # 价格表
│   ├── order.html         # 下单页
│   ├── admin.html         # 管理后台
│   ├── consult.html       # 在线咨询
│   └── ...
├── static/                # 静态资源（CSS/图片）
├── blog_posts/            # 自动生成的博客文章
├── posts/                 # 发布的内容存档
├── orders.json            # 订单数据
└── consultations.json     # 咨询记录
```

---

## 🔗 链接

- **在线服务**：[https://savings-profit-newly-milton.trycloudflare.com](https://savings-profit-newly-milton.trycloudflare.com)
- **博客**：[在线服务/blog](https://savings-profit-newly-milton.trycloudflare.com/blog)

---

<div align="center">
  
**码上帮 — 编程问题，码上解决！**

<a href="https://github.com/wy67576"><img src="https://img.shields.io/badge/GitHub-follow-181717?logo=github" alt="GitHub"></a>

</div>
