"""
数据存储模块 - 负责数据的保存和读取
"""
import json
import os
from typing import List, Dict, Optional
from models import Transaction, Budget, TransactionType

_last_import_file = None


def _set_last_import_dir(data_dir: str):
    """设置撤销记录的存储路径（由 app.py 调用）"""
    global _last_import_file
    _last_import_file = os.path.join(data_dir, "_last_import.json")


def _get_last_import_file() -> str:
    """获取撤销记录文件路径"""
    global _last_import_file
    if _last_import_file is None:
        # 默认路径（兼容未调用初始化的情况）
        _last_import_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "data", "_last_import.json"
        )
    return _last_import_file


def _save_last_import_ids(ids: List[str]):
    """记录最近一次导入的交易 ID"""
    path = _get_last_import_file()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"ids": ids}, f)


def _load_last_import_ids() -> List[str]:
    """获取最近一次导入的交易 ID"""
    try:
        with open(_get_last_import_file(), "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("ids", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


class Storage:
    """数据存储管理类"""

    def __init__(self, data_dir: str = "data"):
        """
        初始化存储
        :param data_dir: 数据文件夹路径
        """
        self.data_dir = data_dir
        self.transactions_file = os.path.join(data_dir, "transactions.json")
        self.budgets_file = os.path.join(data_dir, "budgets.json")

        # 创建数据目录
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)

        # 初始化文件
        self._init_files()

    def _init_files(self):
        """初始化数据文件"""
        if not os.path.exists(self.transactions_file):
            self._save_json(self.transactions_file, [])
        if not os.path.exists(self.budgets_file):
            self._save_json(self.budgets_file, [])

    def _save_json(self, filepath: str, data: List):
        """保存数据到JSON文件"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存文件失败 {filepath}: {e}")

    def _load_json(self, filepath: str) -> List:
        """从JSON文件加载数据"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            # 文件损坏时自动重置为空数据
            print(f"⚠️ 数据文件损坏，已自动重置: {filepath}")
            self._save_json(filepath, [])
            return []
        except Exception as e:
            print(f"加载文件失败 {filepath}: {e}")
            return []

    # 交易记录操作
    def save_transaction(self, transaction: Transaction):
        """保存单条交易记录"""
        transactions = self.get_all_transactions()
        transactions.append(transaction)
        self._save_json(self.transactions_file, [t.to_dict() for t in transactions])

    def get_all_transactions(self) -> List[Transaction]:
        """获取所有交易记录"""
        data = self._load_json(self.transactions_file)
        return [Transaction.from_dict(item) for item in data]

    def update_transactions(self, transactions: List[Transaction]):
        """更新所有交易记录"""
        data = [t.to_dict() for t in transactions]
        self._save_json(self.transactions_file, data)

    def delete_transaction(self, transaction_id: str) -> bool:
        """删除指定ID的交易记录"""
        transactions = self.get_all_transactions()
        filtered = [t for t in transactions if t.id != transaction_id]
        if len(filtered) == len(transactions):
            return False
        self.update_transactions(filtered)
        return True

    def get_transactions_by_date(self, start_date: str, end_date: str) -> List[Transaction]:
        """根据日期范围获取交易记录"""
        transactions = self.get_all_transactions()
        filtered = [t for t in transactions if start_date <= t.date <= end_date]
        return filtered

    # 预算操作
    def save_budget(self, budget: Budget):
        """保存预算"""
        budgets = self._load_json(self.budgets_file)
        # 如果已存在相同分类和月份的预算，则更新
        budgets = [b for b in budgets if not (b["category"] == budget.category and b["month"] == budget.month)]
        budgets.append(budget.to_dict())
        self._save_json(self.budgets_file, budgets)

    def get_budgets(self, month: Optional[str] = None) -> List[Budget]:
        """获取预算，可指定月份"""
        data = self._load_json(self.budgets_file)
        budgets = [Budget.from_dict(item) for item in data]
        if month:
            budgets = [b for b in budgets if b.month == month]
        return budgets

    def get_budget_for_category(self, category: str, month: str) -> Optional[Budget]:
        """获取指定分类和月份的预算"""
        budgets = self.get_budgets(month)
        for budget in budgets:
            if budget.category == category:
                return budget
        return None