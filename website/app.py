#!/usr/bin/env python3
"""
🔥 接单官网 - Flask后端
功能：服务展示、在线咨询、自动报价、客户管理
"""
from flask import Flask, render_template, request, jsonify, session
import json, os, time, hashlib
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24).hex()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "orders.json")

# 服务配置
SERVICES = [
    {
        "id": "python",
        "icon": "🐍",
        "title": "Python编程",
        "desc": "爬虫、自动化脚本、Web开发、算法实现",
        "price": "¥20起",
        "features": ["数据爬虫", "办公自动化", "Web后端", "算法实现"],
    },
    {
        "id": "data",
        "icon": "📊",
        "title": "数据分析",
        "desc": "数据清洗、可视化、统计建模、机器学习",
        "price": "¥40起",
        "features": ["Python数据分析", "数据可视化", "统计建模", "机器学习"],
    },
    {
        "id": "math",
        "icon": "🧮",
        "title": "数学建模",
        "desc": "数模竞赛、运筹优化、仿真模拟",
        "price": "¥90起",
        "features": ["竞赛代做", "算法实现", "论文撰写", "模型建立"],
    },
    {
        "id": "graduation",
        "icon": "🎓",
        "title": "毕业设计",
        "desc": "毕设代做、论文辅导、答辩PPT",
        "price": "¥288起",
        "features": ["系统开发", "论文指导", "PPT制作", "降重辅导"],
    },
    {
        "id": "ai",
        "icon": "🤖",
        "title": "AI应用开发",
        "desc": "AI工具开发、Prompt工程、RAG系统",
        "price": "¥40起",
        "features": ["AI Agent开发", "Prompt工程", "知识库搭建", "API集成"],
    },
]

def load_orders():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []

def save_orders(orders):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, indent=2, ensure_ascii=False)

@app.route("/")
def index():
    return render_template("index.html", services=SERVICES)

@app.route("/api/submit", methods=["POST"])
def submit_order():
    data = request.json
    if not data or not data.get("name") or not data.get("contact") or not data.get("requirement"):
        return jsonify({"success": False, "msg": "请填写完整信息"}), 400

    order = {
        "id": f"ORD{int(time.time())}",
        "name": data["name"],
        "contact": data["contact"],
        "contact_type": data.get("contact_type", "微信"),
        "requirement": data["requirement"],
        "service_type": data.get("service_type", "其他"),
        "budget": data.get("budget", "面议"),
        "status": "待报价",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    orders = load_orders()
    orders.append(order)
    save_orders(orders)

    return jsonify({"success": True, "msg": "收到！我马上联系你👌", "order_id": order["id"]})

@app.route("/api/check", methods=["GET"])
def check_orders():
    """查看最新订单（简单鉴权）"""
    token = request.args.get("token", "")
    if token != "yxy666":
        return jsonify({"success": False, "msg": "无权访问"}), 403
    orders = load_orders()
    return jsonify({"success": True, "orders": orders[-20:]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
