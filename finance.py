#!/usr/bin/env python3
"""
OPC 财务追踪模块
跟踪每个订单的报价、实收、成本和利润
"""
import json
import os
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
FINANCE_FILE = BASE_DIR / "finance.json"

def load():
    if FINANCE_FILE.exists():
        with open(FINANCE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"orders": [], "total_income": 0, "total_expense": 0, "total_profit": 0}

def save(data):
    with open(FINANCE_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def add_order(order_id, name, quote_amount, description=""):
    """添加一笔新订单财务记录（报价阶段）"""
    data = load()
    data["orders"].append({
        "order_id": order_id,
        "name": name,
        "description": description,
        "quote": quote_amount,
        "actual_received": 0,
        "cost": 0,
        "profit": 0,
        "status": "quoted",     # quoted → paid → delivered → completed
        "quoted_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "paid_at": None,
        "delivered_at": None,
    })
    save(data)
    return data["orders"][-1]

def mark_paid(order_id, amount):
    """标记订单已收款"""
    data = load()
    for o in data["orders"]:
        if o["order_id"] == order_id:
            o["actual_received"] = amount
            o["profit"] = amount - o["cost"]
            o["status"] = "paid"
            o["paid_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            break
    _recalc_totals(data)
    save(data)

def mark_delivered(order_id, cost=0):
    """标记订单已交付"""
    data = load()
    for o in data["orders"]:
        if o["order_id"] == order_id:
            o["cost"] = cost
            o["profit"] = o["actual_received"] - cost
            o["status"] = "delivered"
            o["delivered_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            break
    _recalc_totals(data)
    save(data)

def mark_completed(order_id):
    """标记订单已完成"""
    data = load()
    for o in data["orders"]:
        if o["order_id"] == order_id:
            o["status"] = "completed"
            break
    save(data)

def _recalc_totals(data):
    data["total_income"] = sum(o["actual_received"] for o in data["orders"])
    data["total_expense"] = sum(o["cost"] for o in data["orders"])
    data["total_profit"] = data["total_income"] - data["total_expense"]

def get_summary():
    data = load()
    orders = data["orders"]
    return {
        "total_orders": len(orders),
        "quoted": len([o for o in orders if o["status"] == "quoted"]),
        "paid": len([o for o in orders if o["status"] == "paid"]),
        "delivered": len([o for o in orders if o["status"] == "delivered"]),
        "completed": len([o for o in orders if o["status"] == "completed"]),
        "total_income": data["total_income"],
        "total_expense": data["total_expense"],
        "total_profit": data["total_profit"],
        "orders": sorted(orders, key=lambda x: x.get("quoted_at", ""), reverse=True),
    }

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "summary":
            s = get_summary()
            print(f"📊 OPC 财务概览")
            print(f"  总订单: {s['total_orders']}")
            print(f"  总收入: ¥{s['total_income']}")
            print(f"  总支出: ¥{s['total_expense']}")
            print(f"  净利润: ¥{s['total_profit']}")
        elif cmd == "add" and len(sys.argv) >= 4:
            add_order(sys.argv[2], sys.argv[3], float(sys.argv[4]))
            print(f"✅ 已添加订单 {sys.argv[2]}")
        elif cmd == "paid" and len(sys.argv) >= 4:
            mark_paid(sys.argv[2], float(sys.argv[3]))
            print(f"✅ 已标记收款 {sys.argv[2]}")
    else:
        print(json.dumps(get_summary(), ensure_ascii=False, indent=2))
