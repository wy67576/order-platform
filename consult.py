"""
咨询洽谈系统 - 数据管理
客户在网站留言 → 我（Hermes）自动回复
"""
import json, os, time
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONSULT_FILE = os.path.join(BASE_DIR, "consultations.json")

def _load():
    if os.path.exists(CONSULT_FILE):
        with open(CONSULT_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def _save(data):
    with open(CONSULT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def generate_id():
    """生成咨询ID: CONS + 时间戳 + 随机4位"""
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    rand = os.urandom(2).hex()[:4].upper()
    return f"CONS{ts}{rand}"

def create_consultation(name, contact, message, order_id=None):
    """创建新咨询线程"""
    data = _load()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    consult = {
        "id": generate_id(),
        "name": name[:50],
        "contact": contact[:200],
        "order_id": order_id or None,
        "status": "open",
        "messages": [
            {
                "role": "customer",
                "content": message[:2000],
                "created_at": now,
            }
        ],
        "created_at": now,
        "updated_at": now,
    }
    data.append(consult)
    _save(data)
    return consult

def add_message(consult_id, role, content):
    """添加消息到指定咨询线程"""
    data = _load()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    for c in data:
        if c["id"] == consult_id:
            c["messages"].append({
                "role": role,
                "content": content[:2000],
                "created_at": now,
            })
            c["updated_at"] = now
            if role == "agent":
                c["status"] = "answered"
            else:
                c["status"] = "open"
            _save(data)
            return True
    return False

def get_consultation(consult_id):
    """获取单个咨询线程"""
    data = _load()
    for c in data:
        if c["id"] == consult_id:
            return c
    return None

def get_by_contact(contact):
    """按联系方式查找咨询（客户用，看自己有哪些咨询）"""
    data = _load()
    return [c for c in data if c["contact"] == contact]

def get_all():
    """获取全部咨询，按时间倒序"""
    data = _load()
    return sorted(data, key=lambda x: x["created_at"], reverse=True)

def get_unanswered():
    """获取未回复的咨询（客户最后一条是customer角色）"""
    data = _load()
    result = []
    for c in data:
        if c["status"] == "open" and c["messages"]:
            last = c["messages"][-1]
            if last["role"] == "customer":
                result.append(c)
    return result

def close_consultation(consult_id):
    """关闭咨询"""
    data = _load()
    for c in data:
        if c["id"] == consult_id:
            c["status"] = "closed"
            _save(data)
            return True
    return False
