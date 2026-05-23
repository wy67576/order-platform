#!/usr/bin/env python3
"""
OPC流水线监视器 — 轮询触发器并调度 Builder+Reviewer

工作流程:
1. 扫描 order_pipeline/ 目录下的 .json 触发器文件
2. 对每个触发器，更新订单状态为 processing
3. 将触发器信息写入 JSONL，供 cron agent 处理

由 cron job 每分钟轮询一次。
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
TRIGGERS_DIR = BASE_DIR / "order_pipeline"
OUTPUT_DIR = BASE_DIR / "output"
ORDERS_FILE = BASE_DIR / "orders.json"

def load_orders():
    if ORDERS_FILE.exists():
        with open(ORDERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_orders(orders):
    with open(ORDERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def list_triggers():
    """列出待处理的触发器"""
    if not TRIGGERS_DIR.exists():
        return []
    triggers = []
    for f in sorted(TRIGGERS_DIR.glob("*.json")):
        try:
            with open(f, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
            triggers.append({
                "file": str(f),
                "order_id": data["order_id"],
                "name": data["name"],
                "description": data["description"],
                "type": data.get("type", "编程"),
                "contact": data.get("contact", ""),
                "created_at": data.get("created_at", ""),
            })
        except Exception as e:
            print(f"⚠️ 读取触发器失败 {f.name}: {e}", file=sys.stderr)
    return triggers

def update_order_status(order_id, pipeline_status):
    """更新订单的流水线状态"""
    orders = load_orders()
    for o in orders:
        if o["id"] == order_id:
            o["pipeline_status"] = pipeline_status
            save_orders(orders)
            return True
    return False

def main():
    triggers = list_triggers()
    
    if not triggers:
        # 没有待处理任务
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] OPC流水线: 发现 {len(triggers)} 个待处理任务")
    
    for t in triggers:
        print(f"\n--- TRIGGER START ---")
        print(json.dumps(t, ensure_ascii=False))
        print(f"--- TRIGGER END ---")
        
        # 更新订单状态为 processing
        update_order_status(t["order_id"], "processing")

if __name__ == "__main__":
    main()
