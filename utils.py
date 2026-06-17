"""
工具函数模块 - 提供通用的辅助功能
"""
import csv
import sys
from typing import List, Dict, Tuple
from models import Transaction, TransactionType


def safe_print(text: str):
    """
    安全打印，避免 Windows GBK 终端下 emoji 报错
    优先用终端编码，不行则用 UTF-8 再不行则去掉特殊字符
    """
    try:
        print(text)
    except UnicodeEncodeError:
        # 尝试用系统编码
        try:
            enc = sys.stdout.encoding or 'utf-8'
            safe_text = text.encode(enc, errors='replace').decode(enc)
            print(safe_text)
        except UnicodeEncodeError:
            # 终极降级：去掉非 ASCII
            safe_text = text.encode('ascii', errors='replace').decode('ascii')
            print(safe_text)


class Utils:
    """工具类"""

    @staticmethod
    def validate_date(date_str: str) -> bool:
        """
        验证日期格式是否为 YYYY-MM-DD
        """
        import re
        pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(pattern, date_str):
            return False

        try:
            from datetime import datetime
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    @staticmethod
    def validate_amount(amount_str: str) -> float:
        """
        验证并转换金额
        """
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("金额必须大于0")
            if amount > 999999999:
                raise ValueError("金额过大")
            return amount
        except ValueError as e:
            if "could not convert" in str(e):
                raise ValueError("请输入有效的数字")
            raise e

    @staticmethod
    def get_month_from_date(date_str: str) -> str:
        """从日期获取月份字符串"""
        return date_str[:7]

    @staticmethod
    def export_to_csv(transactions: List[Transaction], filename: str):
        """导出交易记录到CSV文件"""
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
                fieldnames = ['id', 'date', 'type', 'category', 'amount', 'note']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                writer.writeheader()
                for t in transactions:
                    writer.writerow({
                        'id': t.id,
                        'date': t.date,
                        'type': '收入' if t.type == TransactionType.INCOME else '支出',
                        'category': t.category,
                        'amount': t.amount,
                        'note': t.note
                    })
            safe_print(f"[OK] 成功导出到 {filename}")
            return True
        except Exception as e:
            safe_print(f"[失败] 导出失败: {e}")
            return False

    @staticmethod
    def import_from_csv(filename: str, storage) -> Tuple[int, List[str]]:
        """从CSV文件导入交易记录，返回 (数量, ID列表)"""
        imported_ids = []
        try:
            imported_count = 0
            with open(filename, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    try:
                        # 确定交易类型
                        type_str = row['type']
                        if type_str == '收入':
                            transaction_type = TransactionType.INCOME
                        elif type_str == '支出':
                            transaction_type = TransactionType.EXPENSE
                        else:
                            continue

                        # 创建交易记录
                        transaction = Transaction(
                            amount=float(row['amount']),
                            category=row['category'],
                            transaction_type=transaction_type,
                            date=row['date'],
                            note=row.get('note', '')
                        )
                        storage.save_transaction(transaction)
                        imported_count += 1
                        imported_ids.append(transaction.id)
                    except Exception as e:
                        safe_print(f"跳过错误行: {row}, 错误: {e}")

            safe_print(f"[OK] 成功导入 {imported_count} 条记录")
            return imported_count, imported_ids
        except Exception as e:
            safe_print(f"[失败] 导入失败: {e}")
            return 0, []

    @staticmethod
    def format_currency(amount: float) -> str:
        """格式化金额显示"""
        return f"¥{amount:,.2f}"

    @staticmethod
    def print_table(data: List[Dict], headers: Dict[str, str]):
        """打印表格（美化输出）"""
        if not data:
            print("暂无数据")
            return

        # 计算每列宽度
        col_widths = {}
        for key, header in headers.items():
            max_len = len(header)
            for row in data:
                val = str(row.get(key, ''))
                max_len = max(max_len, len(val))
            col_widths[key] = min(max_len, 30)  # 限制最大宽度

        # 打印表头
        header_line = " | ".join(headers[key].ljust(col_widths[key]) for key in headers)
        print(header_line)
        print("-" * len(header_line))

        # 打印数据行
        for row in data:
            line = " | ".join(str(row.get(key, '')).ljust(col_widths[key]) for key in headers)
            print(line)