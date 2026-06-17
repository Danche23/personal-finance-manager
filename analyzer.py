"""
数据分析模块 - 提供统计和分析功能
"""
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
from models import Transaction, TransactionType, Budget


class Analyzer:
    """财务分析器"""

    def __init__(self, transactions: List[Transaction]):
        """
        初始化分析器
        :param transactions: 交易记录列表
        """
        self.transactions = transactions

    def get_summary(self) -> Dict:
        """获取财务摘要"""
        total_income = sum(t.amount for t in self.transactions if t.type == TransactionType.INCOME)
        total_expense = sum(t.amount for t in self.transactions if t.type == TransactionType.EXPENSE)
        balance = total_income - total_expense

        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "balance": balance,
            "transaction_count": len(self.transactions),
            "avg_daily_expense": self._get_avg_daily_expense()
        }

    def _get_avg_daily_expense(self) -> float:
        """获取日均支出"""
        if not self.transactions:
            return 0.0

        # 获取日期范围
        dates = [datetime.strptime(t.date, "%Y-%m-%d") for t in self.transactions]
        if not dates:
            return 0.0

        min_date = min(dates)
        max_date = max(dates)
        days = (max_date - min_date).days + 1

        total_expense = sum(t.amount for t in self.transactions if t.type == TransactionType.EXPENSE)
        return total_expense / days if days > 0 else 0.0

    def get_category_breakdown(self, transaction_type: TransactionType) -> Dict[str, float]:
        """获取分类统计"""
        breakdown = defaultdict(float)
        for t in self.transactions:
            if t.type == transaction_type:
                breakdown[t.category] += t.amount
        return dict(breakdown)

    def get_monthly_report(self, year: int, month: int) -> Dict:
        """获取月度报告"""
        month_str = f"{year}-{month:02d}"
        month_transactions = [t for t in self.transactions if t.date.startswith(month_str)]

        analyzer = Analyzer(month_transactions)
        summary = analyzer.get_summary()

        # 获取支出分类详情
        expense_breakdown = analyzer.get_category_breakdown(TransactionType.EXPENSE)
        income_breakdown = analyzer.get_category_breakdown(TransactionType.INCOME)

        # 找出主要支出类别（前5）
        top_expenses = sorted(expense_breakdown.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "month": f"{year}-{month:02d}",
            "summary": summary,
            "expense_breakdown": expense_breakdown,
            "income_breakdown": income_breakdown,
            "top_expenses": top_expenses
        }

    def check_budget_status(self, budgets: List[Budget]) -> List[Dict]:
        """检查预算执行情况"""
        budget_status = []

        for budget in budgets:
            # 获取该月份该分类的支出
            month_transactions = [t for t in self.transactions if t.date.startswith(budget.month)]
            category_expense = sum(t.amount for t in month_transactions
                                   if t.type == TransactionType.EXPENSE and t.category == budget.category)

            percentage = (category_expense / budget.limit * 100) if budget.limit > 0 else 0
            status = "正常" if percentage < 80 else "警告" if percentage < 100 else "超支"

            budget_status.append({
                "category": budget.category,
                "limit": budget.limit,
                "actual": category_expense,
                "remaining": budget.limit - category_expense,
                "percentage": percentage,
                "status": status
            })

        return budget_status

    def get_trends(self) -> Dict:
        """获取消费趋势（最近7天 vs 前7天）"""
        today = datetime.now()

        # 最近7天
        last_7_days = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7, 0, -1)]
        # 前7天
        previous_7_days = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14, 7, -1)]

        def get_total_for_days(date_list):
            total = 0
            for date in date_list:
                daily_total = sum(t.amount for t in self.transactions
                                  if t.date == date and t.type == TransactionType.EXPENSE)
                total += daily_total
            return total

        recent = get_total_for_days(last_7_days)
        previous = get_total_for_days(previous_7_days)

        change = ((recent - previous) / previous * 100) if previous > 0 else 0

        return {
            "recent_week_total": recent,
            "previous_week_total": previous,
            "change_percentage": change,
            "trend": "上升" if change > 0 else "下降" if change < 0 else "持平"
        }

    def get_smart_suggestions(self, budgets: List[Budget] = None) -> List[str]:
        """智能建议（基于规则）"""
        suggestions = []
        summary = self.get_summary()

        # 收支平衡建议
        if summary["balance"] < 0:
            suggestions.append("⚠️ 本月支出超过收入，建议减少不必要的开支")
        elif summary["balance"] < summary["total_income"] * 0.2:
            suggestions.append("💡 储蓄率较低，建议将收入的20%以上用于储蓄")

        # 预算超支建议
        if budgets:
            budget_status = self.check_budget_status(budgets)
            for status in budget_status:
                if status["status"] == "超支":
                    suggestions.append(f"⚠️ {status['category']} 已超支 {abs(status['remaining']):.2f} 元")
                elif status["status"] == "警告":
                    suggestions.append(f"💡 {status['category']} 预算已使用 {status['percentage']:.0f}%，请注意控制")

        # 餐饮支出建议（常见的超支项）
        expense_breakdown = self.get_category_breakdown(TransactionType.EXPENSE)
        food_expense = expense_breakdown.get("餐饮", 0)
        if food_expense > summary["total_expense"] * 0.4:
            suggestions.append("🍜 餐饮支出占比较高，可以考虑减少外卖，增加自己做饭")

        # 如果没有建议，给个鼓励
        if not suggestions:
            suggestions.append("🎉 财务状况良好，继续保持！")

        return suggestions

    # ── 以下 5 个方法为本地智能分析（方案一） ──────────────────

    def detect_trends(self) -> List[Dict]:
        """检测各分类支出趋势（环比变化），发现连续上涨/下降的类别"""
        today = datetime.now()
        # 取最近 3 个月的月份
        months = []
        for i in range(3):
            y, m = today.year, today.month - i
            while m <= 0:
                y -= 1
                m += 12
            months.append(f"{y}-{m:02d}")

        trends = []
        # 获取所有支出分类
        categories = set(
            t.category for t in self.transactions
            if t.type == TransactionType.EXPENSE
        )

        for cat in categories:
            monthly = []
            for m in months:
                total = sum(
                    t.amount for t in self.transactions
                    if t.type == TransactionType.EXPENSE
                    and t.category == cat and t.date.startswith(m)
                )
                monthly.append(total)

            # 至少有两个月数据才判断趋势
            if len([v for v in monthly if v > 0]) < 2:
                continue

            # 计算环比变化
            changes = []
            for i in range(len(monthly) - 1):
                if monthly[i + 1] > 0:  # 分母不为 0
                    chg = (monthly[i] - monthly[i + 1]) / monthly[i + 1] * 100
                    changes.append(chg)

            # 连续上涨（变化量都 > 5%）
            if all(c > 5 for c in changes):
                trends.append({
                    "category": cat,
                    "direction": "上升",
                    "changes": [f"{c:.0f}%" for c in changes],
                    "monthly": monthly,
                    "severity": "warning" if max(changes) > 20 else "info"
                })
            # 连续下降（变化量都 < -5%）
            elif all(c < -5 for c in changes):
                trends.append({
                    "category": cat,
                    "direction": "下降",
                    "changes": [f"{abs(c):.0f}%" for c in changes],
                    "monthly": monthly,
                    "severity": "success"
                })

        return sorted(trends, key=lambda x: max(x["monthly"]), reverse=True)

    def detect_anomalies(self) -> List[Dict]:
        """检测异常支出：单笔金额远超该分类平均水平"""
        anomalies = []

        # 按分类分组计算平均值和标准差
        cat_amounts: Dict[str, List[float]] = defaultdict(list)
        for t in self.transactions:
            if t.type == TransactionType.EXPENSE:
                cat_amounts[t.category].append(t.amount)

        cat_stats = {}
        for cat, amounts in cat_amounts.items():
            if len(amounts) < 3:  # 数据太少无法计算
                continue
            mean = sum(amounts) / len(amounts)
            variance = sum((a - mean) ** 2 for a in amounts) / len(amounts)
            std = variance ** 0.5
            cat_stats[cat] = {"mean": mean, "std": std}

        # 查找异常交易
        for t in self.transactions:
            if t.type != TransactionType.EXPENSE:
                continue
            stats = cat_stats.get(t.category)
            if not stats or stats["std"] == 0:
                continue

            if t.amount > stats["mean"] + 2 * stats["std"]:
                deviation_pct = ((t.amount - stats["mean"]) / stats["mean"]) * 100
                anomalies.append({
                    "id": t.id,
                    "date": t.date,
                    "category": t.category,
                    "amount": t.amount,
                    "note": t.note or "",
                    "average": round(stats["mean"], 2),
                    "deviation_pct": round(deviation_pct)
                })

        return sorted(anomalies, key=lambda x: x["deviation_pct"], reverse=True)[:10]

    def detect_periodic_payments(self) -> List[Dict]:
        """检测周期性支出（同一金额、同一分类每月出现）"""
        # 按 (分类, 金额) 分组
        groups: Dict[str, List[Transaction]] = defaultdict(list)
        for t in self.transactions:
            if t.type == TransactionType.EXPENSE:
                key = f"{t.category}|{t.amount}"
                groups[key].append(t)

        periodic = []
        for key, txns in groups.items():
            if len(txns) < 2:
                continue

            # 提取月份
            months = sorted(set(t.date[:7] for t in txns))
            if len(months) < 2:
                continue

            # 检查是否在不同月份出现（周期性的标志）
            cat, amount = key.split("|")
            # 计算平均间隔（按月）
            if len(months) >= 2:
                periodic.append({
                    "category": cat,
                    "amount": round(float(amount), 2),
                    "occurrences": len(months),
                    "months": months,
                    "note": txns[0].note or ""
                })

        return sorted(periodic, key=lambda x: x["occurrences"], reverse=True)[:5]

    def predict_next_month(self) -> Dict:
        """预测下月支出（基于加权移动平均 + 趋势修正）"""
        today = datetime.now()
        # 取最近 3 个月
        months_data = []
        for i in range(3):
            y, m = today.year, today.month - i
            while m <= 0:
                y -= 1
                m += 12
            month_str = f"{y}-{m:02d}"
            total = sum(
                t.amount for t in self.transactions
                if t.type == TransactionType.EXPENSE and t.date.startswith(month_str)
            )
            months_data.append({"month": month_str, "total": total})

        if not months_data or sum(m["total"] for m in months_data) == 0:
            return {"predicted_expense": 0, "predicted_balance": 0, "confidence": "low", "warning": ""}

        # 加权移动平均（越近权重越大）
        weights = [0.5, 0.3, 0.2]
        weighted_avg = sum(
            m["total"] * weights[i] if i < len(weights) else 0
            for i, m in enumerate(months_data)
        )

        # 趋势修正
        if months_data[0]["total"] > 0 and months_data[1]["total"] > 0:
            trend = (months_data[0]["total"] - months_data[1]["total"]) / months_data[1]["total"]
        else:
            trend = 0

        predicted = weighted_avg * (1 + max(trend, 0))  # 仅上涨趋势修正

        # 预测结余
        total_income = sum(
            t.amount for t in self.transactions
            if t.type == TransactionType.INCOME
        )
        monthly_income = total_income / max(len(set(t.date[:7] for t in self.transactions)), 1)

        summary = self.get_summary()
        predicted_balance = summary["balance"] + monthly_income - predicted

        warning = ""
        if predicted > summary["total_income"] * 0.9:
            warning = "⚠️ 预测支出接近总收入，请注意控制"

        return {
            "predicted_expense": round(predicted, 2),
            "predicted_balance": round(predicted_balance, 2),
            "confidence": "medium" if len(months_data) >= 2 else "low",
            "warning": warning
        }

    def calculate_financial_score(self, budgets: List[Budget] = None) -> Dict:
        """计算理财健康评分（0-100）"""
        summary = self.get_summary()
        score = 0
        reasons = []

        # 1. 储蓄率评分（40分）
        if summary["total_income"] > 0:
            savings_rate = summary["balance"] / summary["total_income"]
            if savings_rate >= 0.3:
                score += 40
                reasons.append("储蓄率优秀 ✓")
            elif savings_rate >= 0.2:
                score += 30
                reasons.append("储蓄率达标 ✓")
            elif savings_rate >= 0.1:
                score += 20
                reasons.append("储蓄率偏低，建议提高")
            else:
                score += 10
                reasons.append("储蓄率过低，需注意")
        else:
            score += 20
            reasons.append("无收入记录")

        # 2. 预算执行评分（30分）
        if budgets:
            budget_status = self.check_budget_status(budgets)
            overspent = sum(1 for b in budget_status if b["status"] == "超支")
            warned = sum(1 for b in budget_status if b["status"] == "警告")

            if overspent == 0 and warned == 0:
                score += 30
                reasons.append("预算控制优秀 ✓")
            elif overspent == 0:
                score += 20
                reasons.append("预算基本可控")
            else:
                score += 10
                reasons.append("存在超支分类，需调整预算")
        else:
            score += 15
            reasons.append("未设置预算，建议设置")

        # 3. 消费稳定性评分（30分）
        anomalies = self.detect_anomalies()
        if len(anomalies) == 0:
            score += 30
            reasons.append("消费稳定 ✓")
        elif len(anomalies) <= 2:
            score += 20
            reasons.append("偶有异常支出")
        else:
            score += 10
            reasons.append("异常支出较多，建议关注")

        # 确定等级
        if score >= 80:
            level = "A - 优秀 🎉"
        elif score >= 60:
            level = "B - 良好 👍"
        elif score >= 40:
            level = "C - 一般 ⚠️"
        else:
            level = "D - 需改进 ❌"

        return {
            "total": score,
            "level": level,
            "reasons": reasons,
            "savings_rate": round(savings_rate * 100, 1) if summary["total_income"] > 0 else 0
        }

    def get_daily_expense(self, days: int = 30) -> Dict[str, float]:
        """获取每日支出（用于可视化）"""
        daily = defaultdict(float)

        # 获取最近 days 天的数据
        today = datetime.now()
        for i in range(days):
            date = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            daily_expense = sum(t.amount for t in self.transactions
                                if t.date == date and t.type == TransactionType.EXPENSE)
            daily[date] = daily_expense

        return dict(sorted(daily.items()))