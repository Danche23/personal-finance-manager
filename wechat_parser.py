"""
微信账单解析模块 - 将微信导出的 Excel 账单转换为系统交易记录
"""
import re
import openpyxl
from datetime import datetime
from typing import List, Tuple
from models import Transaction, TransactionType

# 关键词 → 分类映射
CATEGORY_KEYWORDS = {
    "餐饮": ["餐饮", "美食", "餐厅", "饭店", "食堂", "外卖", "咖啡", "奶茶",
             "茶", "面包", "蛋糕", "肯德基", "麦当劳", "汉堡", "披萨", "火锅",
             "美团", "饿了么", "夜宵", "早餐", "午餐", "晚餐", "小吃", "超市购物",
             "便利店", "生鲜", "水果", "买菜", "厨房"],
    "交通": ["地铁", "公交", "打车", "滴滴", "出租车", "加油", "停车", "高铁",
             "机票", "火车", "飞机", "共享单车", "过路费", "ETC", "交通"],
    "购物": ["购物", "超市", "商场", "京东", "淘宝", "天猫", "拼多多", "网购",
             "便利店", "百货", "服装", "鞋", "包", "数码", "家电", "日用",
             "化妆品", "饰品", "快递", "邮费"],
    "娱乐": ["电影", "游戏", "视频", "音乐", "健身", "旅游", "酒店", "KTV",
             "游乐", "景点", "门票", "娱乐", "棋牌", "运动"],
    "医疗": ["医疗", "医院", "药店", "药品", "体检", "牙科", "挂号", "诊疗",
             "医保", "中药", "西药"],
    "教育": ["教育", "培训", "课程", "学习", "书", "教材", "文具", "考试",
             "报名", "辅导", "网课", "瑜伽", "健身"],
    "住房": ["房租", "物业", "水电", "燃气", "暖气", "维修", "装修", "家具",
             "家居", "租房", "住房", "中介"],
    "通讯": ["话费", "流量", "宽带", "手机", "通讯", "联通", "移动", "电信"],
    "理财": ["理财", "基金", "股票", "保险", "投资", "利息", "收益"],
}

# 收入类关键词
INCOME_KEYWORDS = {
    "工资": ["工资", "薪酬", "奖金", "补贴", "薪资", "津贴", "代发"],
    "兼职": ["兼职", "劳务", "稿费", "打赏", "咨询费"],
    "投资": ["理财", "基金", "股票", "收益", "利息", "分红", "赎回"],
    "礼物": ["红包", "转账", "礼物", "收款"],
}


def _match_category(description: str, counterparty: str, amount: float) -> str:
    """根据商品描述和交易对方匹配分类"""
    text = f"{description} {counterparty}"

    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return category

    # 根据金额猜测：大额可能是购物或住房
    if amount > 5000:
        return "购物"
    if amount > 2000:
        return "购物"

    return "其他支出"


def _match_income_category(description: str, counterparty: str) -> str:
    """匹配收入分类"""
    text = f"{description} {counterparty}"

    for category, keywords in INCOME_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return category

    # 如果商品名包含"收款"或金额较整可能是工资
    if "收款" in text or "转入" in text:
        return "其他收入"

    return "其他收入"


def parse_wechat_excel(filepath: str) -> Tuple[List[Transaction], List[str]]:
    """
    解析微信导出的 Excel 账单文件
    返回: (交易列表, 错误信息列表)
    """
    transactions = []
    errors = []

    try:
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    except Exception as e:
        return [], [f"无法读取文件: {e}"]

    ws = wb.active

    # ---------- 探测表头行 ----------
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], ["文件为空"]

    header_row_idx = None
    header_map = {}
    for idx, row in enumerate(rows):
        if not row:
            continue
        cells = [str(c).strip() if c is not None else "" for c in row]
        joined = " ".join(cells)

        # 微信账单的特征关键词
        if "交易时间" in joined and ("收/支" in joined or "金额" in joined):
            header_row_idx = idx
            header_map = {
                "交易时间": _find_col(cells, "交易时间"),
                "交易类型": _find_col(cells, "交易类型"),
                "交易对方": _find_col(cells, "交易对方"),
                "商品": _find_col(cells, "商品"),
                "收/支": _find_col(cells, "收/支"),
                "金额": _find_col(cells, "金额"),
                "备注": _find_col(cells, "备注"),
            }
            break

    if header_row_idx is None:
        # 尝试更宽松的匹配
        for idx, row in enumerate(rows):
            if not row:
                continue
            cells = [str(c).strip() if c is not None else "" for c in row]
            joined = " ".join(cells)
            if "时间" in joined and "金额" in joined and ("收入" in joined or "支出" in joined):
                header_row_idx = idx
                header_map = {
                    "交易时间": _find_col(cells, "时间"),
                    "交易类型": _find_col(cells, "类型"),
                    "交易对方": _find_col(cells, "对方"),
                    "商品": _find_col(cells, "商品"),
                    "收/支": _find_col(cells, "收/支"),
                    "金额": _find_col(cells, "金额"),
                    "备注": _find_col(cells, "备注"),
                }
                break

    if header_row_idx is None:
        return [], ["无法识别微信账单格式，请确认是微信导出的 Excel 文件"]

    # ---------- 解析数据行 ----------
    col_time = header_map.get("交易时间")
    col_type = header_map.get("交易类型")
    col_party = header_map.get("交易对方")
    col_goods = header_map.get("商品")
    col_iope = header_map.get("收/支")  # 收入/支出列
    col_amount = header_map.get("金额")
    col_note = header_map.get("备注")

    required = [col_time, col_amount]
    if any(c is None for c in required):
        return [], ["缺少必要的列（交易时间、金额）"]

    for row in rows[header_row_idx + 1:]:
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue

        cells = [str(c).strip() if c is not None else "" for c in row]

        # 跳过汇总行（微信账单末尾有汇总）
        if "合计" in cells[0] or "总额" in cells[0] or "收入" == cells[0] or "支出" == cells[0]:
            continue
        if not cells[col_time]:
            continue

        try:
            # 1. 解析金额
            amount_str = cells[col_amount].replace("¥", "").replace("￥", "").replace(",", "").strip()
            if not amount_str:
                continue
            amount = abs(float(amount_str))
            if amount <= 0:
                continue

            # 2. 判断收支类型
            transaction_type = TransactionType.EXPENSE
            if col_iope is not None and cells[col_iope]:
                if "收入" in cells[col_iope] or "存入" in cells[col_iope]:
                    transaction_type = TransactionType.INCOME

            # 3. 解析日期
            date_str = cells[col_time][:10]  # "2024-01-15 12:30:00" → "2024-01-15"
            # 验证日期格式
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                # 尝试其他格式
                try:
                    dt = datetime.strptime(cells[col_time], "%Y/%m/%d %H:%M:%S")
                    date_str = dt.strftime("%Y-%m-%d")
                except ValueError:
                    date_str = datetime.now().strftime("%Y-%m-%d")

            # 4. 匹配分类
            description = cells[col_goods] if col_goods is not None and cells[col_goods] else ""
            counterparty = cells[col_party] if col_party is not None and cells[col_party] else ""

            if transaction_type == TransactionType.INCOME:
                category = _match_income_category(description, counterparty)
            else:
                category = _match_category(description, counterparty, amount)

            # 5. 备注
            note_parts = []
            if description:
                note_parts.append(description)
            if counterparty and counterparty not in description:
                note_parts.append(counterparty)
            note = " · ".join(note_parts)
            if len(note) > 50:
                note = note[:50] + "..."

            # 如果已有备注列且不为空，追加到末尾
            if col_note is not None and cells[col_note]:
                if note:
                    note += " | " + cells[col_note][:20]
                else:
                    note = cells[col_note][:50]

            transaction = Transaction(
                amount=amount,
                category=category,
                transaction_type=transaction_type,
                date=date_str,
                note=note
            )
            transactions.append(transaction)

        except (ValueError, IndexError) as e:
            errors.append(f"第 {header_row_idx + 2 + len(transactions)} 行解析失败: {e}")
            continue

    wb.close()
    return transactions, errors


def _find_col(cells: List[str], keyword: str) -> int:
    """在表头行中查找包含关键词的列索引"""
    for i, cell in enumerate(cells):
        if keyword in cell:
            return i
    return -1
