"""
默认示例数据生成器
首次使用时自动生成示例交易记录和预算，让用户打开就有数据可看
"""
import os
import json
from datetime import datetime, timedelta
from models import Transaction, TransactionType, Budget
from storage import Storage


# ── 示例交易数据 ──
_SEED_TRANSACTIONS = [
    # 收入（每月工资）
    {"amount": 12500, "category": "工资", "type": "income", "date": "2026-05-10", "note": "5月工资"},
    {"amount": 12500, "category": "工资", "type": "income", "date": "2026-04-10", "note": "4月工资"},
    {"amount": 12800, "category": "工资", "type": "income", "date": "2026-03-10", "note": "3月工资"},

    # 日常支出
    {"amount": 35.5, "category": "餐饮", "type": "expense", "date": "2026-05-02", "note": "午餐"},
    {"amount": 42, "category": "餐饮", "type": "expense", "date": "2026-05-03", "note": "外卖"},
    {"amount": 128, "category": "餐饮", "type": "expense", "date": "2026-05-05", "note": "和朋友聚餐"},
    {"amount": 18, "category": "餐饮", "type": "expense", "date": "2026-05-07", "note": "早餐"},
    {"amount": 56, "category": "餐饮", "type": "expense", "date": "2026-05-09", "note": "超市便当"},

    {"amount": 6, "category": "交通", "type": "expense", "date": "2026-05-02", "note": "地铁"},
    {"amount": 6, "category": "交通", "type": "expense", "date": "2026-05-03", "note": "地铁"},
    {"amount": 35, "category": "交通", "type": "expense", "date": "2026-05-06", "note": "打车"},
    {"amount": 6, "category": "交通", "type": "expense", "date": "2026-05-08", "note": "地铁"},

    {"amount": 299, "category": "购物", "type": "expense", "date": "2026-05-04", "note": "日用品"},
    {"amount": 1599, "category": "购物", "type": "expense", "date": "2026-05-11", "note": "换季衣服"},

    {"amount": 2500, "category": "住房", "type": "expense", "date": "2026-05-01", "note": "房租"},
    {"amount": 2500, "category": "住房", "type": "expense", "date": "2026-04-01", "note": "房租"},
    {"amount": 2500, "category": "住房", "type": "expense", "date": "2026-03-01", "note": "房租"},

    {"amount": 89, "category": "通讯", "type": "expense", "date": "2026-05-05", "note": "话费"},
    {"amount": 89, "category": "通讯", "type": "expense", "date": "2026-04-05", "note": "话费"},

    {"amount": 45, "category": "娱乐", "type": "expense", "date": "2026-05-08", "note": "视频会员"},
    {"amount": 108, "category": "娱乐", "type": "expense", "date": "2026-05-10", "note": "电影票"},

    {"amount": 200, "category": "医疗", "type": "expense", "date": "2026-05-12", "note": "药店"},
    {"amount": 68, "category": "教育", "type": "expense", "date": "2026-05-06", "note": "电子书"},

    # 上月数据
    {"amount": 380, "category": "餐饮", "type": "expense", "date": "2026-04-15", "note": "朋友聚餐"},
    {"amount": 46, "category": "餐饮", "type": "expense", "date": "2026-04-18", "note": "午餐"},
    {"amount": 1500, "category": "购物", "type": "expense", "date": "2026-04-20", "note": "电子产品"},
    {"amount": 6, "category": "交通", "type": "expense", "date": "2026-04-12", "note": "地铁"},
    {"amount": 6, "category": "交通", "type": "expense", "date": "2026-04-19", "note": "地铁"},
    {"amount": 3500, "category": "工资", "type": "income", "date": "2026-04-15", "note": "兼职收入"},

    # 其他收入
    {"amount": 500, "category": "投资", "type": "income", "date": "2026-05-15", "note": "理财收益"},
    {"amount": 200, "category": "其他收入", "type": "income", "date": "2026-05-18", "note": "红包"},
]


# ── 示例预算 ──
_SEED_BUDGETS = [
    {"category": "餐饮", "limit": 2000, "month": "2026-05"},
    {"category": "交通", "limit": 300, "month": "2026-05"},
    {"category": "购物", "limit": 1500, "month": "2026-05"},
    {"category": "娱乐", "limit": 500, "month": "2026-05"},
    {"category": "住房", "limit": 3000, "month": "2026-05"},
]


def _show_progress(current: int, total: int, label: str = ""):
    """显示 ASCII 进度条"""
    bar_len = 30
    filled = int(bar_len * current / total)
    bar = "█" * filled + "░" * (bar_len - filled)
    pct = int(100 * current / total)
    print(f"\r  [{bar}] {pct}% {label}", end="")
    if current >= total:
        print()


def seed_if_empty(storage: Storage):
    """如果数据为空，生成示例数据"""
    existing = storage.get_all_transactions()
    if len(existing) > 5:
        return  # 已有数据，不覆盖

    import sys

    total_items = len(_SEED_TRANSACTIONS) + len(_SEED_BUDGETS)
    done = 0

    print("  [Seed] 正在生成示例数据...")

    # 生成交易
    for i, item in enumerate(_SEED_TRANSACTIONS):
        t_type = TransactionType(item["type"])
        t = Transaction(
            amount=item["amount"],
            category=item["category"],
            transaction_type=t_type,
            date=item["date"],
            note=item.get("note", "")
        )
        storage.save_transaction(t)
        done += 1
        _show_progress(done, total_items, f"交易 ({i+1}/{len(_SEED_TRANSACTIONS)})")

    # 生成预算
    for i, item in enumerate(_SEED_BUDGETS):
        budget = Budget(category=item["category"], limit=item["limit"], month=item["month"])
        storage.save_budget(budget)
        done += 1
        _show_progress(done, total_items, f"预算 ({i+1}/{len(_SEED_BUDGETS)})")

    print(f"  ✓ 已生成 {len(_SEED_TRANSACTIONS)} 条交易、{len(_SEED_BUDGETS)} 条预算")
