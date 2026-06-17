"""
数据模型模块 - 定义交易记录和预算的数据结构
"""
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum
import uuid


class TransactionType(Enum):
    """交易类型枚举"""
    INCOME = "income"  # 收入
    EXPENSE = "expense"  # 支出


class Category:
    """预定义分类"""
    INCOME_CATEGORIES = ["工资", "兼职", "投资", "礼物", "其他收入"]
    EXPENSE_CATEGORIES = [
        "餐饮", "交通", "购物", "娱乐", "医疗",
        "教育", "住房", "通讯", "理财", "其他支出"
    ]

    @classmethod
    def get_all_categories(cls) -> Dict[str, List[str]]:
        return {"income": cls.INCOME_CATEGORIES, "expense": cls.EXPENSE_CATEGORIES}


class Transaction:
    """交易记录类"""

    def __init__(self, amount: float, category: str, transaction_type: TransactionType,
                 date: Optional[str] = None, note: str = "", transaction_id: Optional[str] = None):
        """
        初始化交易记录
        :param amount: 金额
        :param category: 分类
        :param transaction_type: 交易类型（收入/支出）
        :param date: 日期（YYYY-MM-DD格式），默认今天
        :param note: 备注
        :param transaction_id: 交易ID，自动生成
        """
        self.amount = abs(amount)  # 确保金额为正数
        self.category = category
        self.type = transaction_type
        self.date = date or datetime.now().strftime("%Y-%m-%d")
        self.note = note
        self.id = transaction_id or str(uuid.uuid4())[:8]

    def to_dict(self) -> Dict:
        """转换为字典，用于存储"""
        return {
            "id": self.id,
            "amount": self.amount,
            "category": self.category,
            "type": self.type.value,
            "date": self.date,
            "note": self.note
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Transaction':
        """从字典创建Transaction对象"""
        return cls(
            amount=data["amount"],
            category=data["category"],
            transaction_type=TransactionType(data["type"]),
            date=data["date"],
            note=data.get("note", ""),
            transaction_id=data["id"]
        )

    def __str__(self) -> str:
        type_symbol = "+" if self.type == TransactionType.INCOME else "-"
        return f"[{self.date}] {type_symbol}¥{self.amount:.2f} | {self.category} | {self.note}"


class Budget:
    """预算类"""

    def __init__(self, category: str, limit: float, month: str):
        """
        设置某月某分类的预算
        :param category: 分类名称
        :param limit: 预算限额
        :param month: 月份（YYYY-MM格式）
        """
        self.category = category
        self.limit = limit
        self.month = month

    def to_dict(self) -> Dict:
        return {
            "category": self.category,
            "limit": self.limit,
            "month": self.month
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Budget':
        return cls(data["category"], data["limit"], data["month"])