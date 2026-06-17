"""
Flask Web 应用 - 个人财务管理系统的 Web 界面
打包版：双击启动，自动打开浏览器
"""
import os
import sys
import json
import webbrowser
from datetime import datetime
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, jsonify, send_file)

from storage import Storage, _save_last_import_ids, _load_last_import_ids, _set_last_import_dir
from models import Transaction, TransactionType, Budget, Category
from analyzer import Analyzer
from utils import Utils
from wechat_parser import parse_wechat_excel
import ai_advisor
import seed_data

# ── 获取资源目录（兼容 PyInstaller 打包） ──
if getattr(sys, 'frozen', False):
    # 单文件 exe 模式：资源在 sys._MEIPASS 下
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.join(os.path.dirname(sys.executable), "data")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, "data")

TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.secret_key = "finance-manager-secret-key-2026"

os.makedirs(DATA_DIR, exist_ok=True)
storage = Storage(data_dir=DATA_DIR)
_set_last_import_dir(DATA_DIR)
ai_advisor.init(DATA_DIR)

# 自动生成示例数据（仅首次空数据时）
seed_data.seed_if_empty(storage)

# 调试：记录所有错误
import traceback, logging
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(levelname)s %(message)s')

@app.errorhandler(500)
def handle_500(e):
    logging.error("500 ERROR", exc_info=e)
    return "服务器内部错误，请查看控制台日志", 500

# ── 辅助函数 ──────────────────────────────────────────────

def get_month_options():
    """获取近12个月的选项"""
    today = datetime.now()
    options = []
    for i in range(12):
        year = today.year
        month = today.month - i
        if month <= 0:
            year -= 1
            month += 12
        options.append(f"{year}-{month:02d}")
    return options


def get_analyzer():
    """获取分析器实例"""
    transactions = storage.get_all_transactions()
    return Analyzer(transactions)


# ── 仪表盘 ────────────────────────────────────────────────

@app.route("/ping")
def ping():
    return "pong"

@app.route("/debug-env")
def debug_env():
    import sys
    lines = []
    lines.append(f"frozen: {getattr(sys, 'frozen', False)}")
    lines.append(f"MEIPASS: {getattr(sys, '_MEIPASS', 'N/A')}")
    lines.append(f"executable: {sys.executable}")
    lines.append(f"BASE_DIR: {BASE_DIR}")
    lines.append(f"TEMPLATE_DIR: {TEMPLATE_DIR}")
    lines.append(f"DATA_DIR: {DATA_DIR}")
    import os
    lines.append(f"templates exists: {os.path.exists(TEMPLATE_DIR)}")
    if os.path.exists(TEMPLATE_DIR):
        lines.append(f"templates: {os.listdir(TEMPLATE_DIR)}")
    lines.append(f"data exists: {os.path.exists(DATA_DIR)}")
    if os.path.exists(DATA_DIR):
        lines.append(f"data: {os.listdir(DATA_DIR)}")
    return "<br>".join(lines)

@app.route("/")
def index():
    """仪表盘首页"""
    try:
        return _index()
    except Exception as e:
        import traceback, os
        tb = traceback.format_exc()
        # 写日志文件
        log_path = os.path.join(DATA_DIR, "_error.log")
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(tb)
        except:
            pass
        return f"<h1>500 Error</h1><pre>{tb}</pre>", 500

def _index():
    """仪表盘首页（实际逻辑）"""
    transactions = storage.get_all_transactions()
    analyzer = get_analyzer()

    # 财务摘要
    summary = analyzer.get_summary()

    # 最近5笔交易
    recent = sorted(transactions, key=lambda t: t.date, reverse=True)[:5]

    # 预算状态
    budgets = storage.get_budgets()
    budget_status = []
    if budgets:
        budget_status = analyzer.check_budget_status(budgets)

    # 上月 vs 本月趋势
    trends = analyzer.get_trends()

    # 支出分类数据（饼图用）
    expense_breakdown = analyzer.get_category_breakdown(TransactionType.EXPENSE)
    income_breakdown = analyzer.get_category_breakdown(TransactionType.INCOME)

    # 近日支出数据（趋势图用）
    daily_expense = analyzer.get_daily_expense(days=14)

    # ── 方案一：本地智能分析 ──
    score = analyzer.calculate_financial_score(budgets)
    trends_data = analyzer.detect_trends()
    anomalies = analyzer.detect_anomalies()
    periodic = analyzer.detect_periodic_payments()
    prediction = analyzer.predict_next_month()
    suggestions = analyzer.get_smart_suggestions(budgets)

    return render_template("index.html",
                           summary=summary,
                           recent=recent,
                           suggestions=suggestions,
                           ai_suggestions=[],  # 异步加载
                           ai_configured=ai_advisor.is_configured(),
                           budget_status=budget_status,
                           trends=trends,
                           expense_breakdown=expense_breakdown,
                           daily_expense=daily_expense,
                           score=score,
                           trends_data=trends_data,
                           anomalies=anomalies,
                           periodic=periodic,
                           prediction=prediction,
                           now=datetime.now())


# ── 交易管理 ──────────────────────────────────────────────

@app.route("/transactions")
def transactions():
    """交易记录列表（分页）"""
    all_transactions = storage.get_all_transactions()

    # 筛选
    t_type = request.args.get("type", "")
    category = request.args.get("category", "")
    page = request.args.get("page", 1, type=int)

    if t_type:
        all_transactions = [t for t in all_transactions if t.type.value == t_type]
    if category:
        all_transactions = [t for t in all_transactions if t.category == category]

    # 按日期倒序
    all_transactions.sort(key=lambda t: t.date, reverse=True)

    # 分页（每页条数尽量填满右侧空间）
    per_page = 16
    total = len(all_transactions)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    end = start + per_page
    page_transactions = all_transactions[start:end]

    return render_template("transactions.html",
                           transactions=page_transactions,
                           categories=Category,
                           filter_type=t_type,
                           filter_category=category,
                           page=page,
                           total_pages=total_pages,
                           total=total,
                           now=datetime.now(),
                           has_recent_import=len(_load_last_import_ids()) > 0)


@app.route("/transactions/add", methods=["POST"])
def add_transaction():
    """添加交易记录"""
    try:
        amount = Utils.validate_amount(request.form.get("amount", ""))
        category_name = request.form.get("category", "")
        t_type_str = request.form.get("type", "expense")
        date = request.form.get("date", "")
        note = request.form.get("note", "")

        if not category_name:
            flash("请选择分类", "danger")
            return redirect(url_for("transactions"))

        if date and not Utils.validate_date(date):
            flash("日期格式无效，使用今天的日期", "warning")
            date = datetime.now().strftime("%Y-%m-%d")

        transaction_type = TransactionType(t_type_str)
        transaction = Transaction(
            amount=amount,
            category=category_name,
            transaction_type=transaction_type,
            date=date or None,
            note=note
        )
        storage.save_transaction(transaction)
        flash(f"✅ 成功添加{'收入' if t_type_str == 'income' else '支出'}：¥{amount:.2f}", "success")
    except ValueError as e:
        flash(f"❌ {e}", "danger")

    return redirect(url_for("transactions"))


@app.route("/transactions/delete/<transaction_id>")
def delete_transaction(transaction_id):
    """删除交易记录"""
    if storage.delete_transaction(transaction_id):
        flash("✅ 交易记录已删除", "success")
    else:
        flash("❌ 未找到该交易记录", "danger")
    return redirect(url_for("transactions"))


# ── 预算管理 ──────────────────────────────────────────────

@app.route("/budgets")
def budgets():
    """预算管理页面"""
    all_budgets = storage.get_budgets()
    analyzer = get_analyzer()
    budget_status = analyzer.check_budget_status(all_budgets) if all_budgets else []

    # 获取当前月份
    current_month = datetime.now().strftime("%Y-%m")

    return render_template("budgets.html",
                           budget_status=budget_status,
                           categories=Category.EXPENSE_CATEGORIES,
                           month_options=get_month_options(),
                           current_month=current_month,
                           now=datetime.now())


@app.route("/budgets/add", methods=["POST"])
def add_budget():
    """添加预算"""
    try:
        category = request.form.get("category", "")
        limit = float(request.form.get("limit", 0))
        month = request.form.get("month", datetime.now().strftime("%Y-%m"))

        if limit <= 0:
            flash("❌ 预算金额必须大于0", "danger")
            return redirect(url_for("budgets"))

        if not category:
            flash("❌ 请选择分类", "danger")
            return redirect(url_for("budgets"))

        budget = Budget(category=category, limit=limit, month=month)
        storage.save_budget(budget)
        flash(f"✅ {month} {category} 预算设置成功：¥{limit:.2f}", "success")
    except ValueError:
        flash("❌ 请输入有效的金额", "danger")

    return redirect(url_for("budgets"))


@app.route("/budgets/delete", methods=["POST"])
def delete_budget():
    """删除预算"""
    category = request.form.get("category", "")
    month = request.form.get("month", "")
    if storage.delete_budget(category, month):
        flash("✅ 预算已删除", "success")
    else:
        flash("❌ 未找到该预算", "danger")
    return redirect(url_for("budgets"))


# ── 月度报表 ──────────────────────────────────────────────

@app.route("/reports")
def reports():
    """月度报表页面"""
    selected_month = request.args.get("month", datetime.now().strftime("%Y-%m"))

    try:
        year, month = map(int, selected_month.split("-"))
    except ValueError:
        flash("❌ 月份格式无效", "danger")
        return redirect(url_for("index"))

    analyzer = get_analyzer()
    report = analyzer.get_monthly_report(year, month)

    # 获取当月预算状态
    budgets_for_month = storage.get_budgets(selected_month)
    budget_status = analyzer.check_budget_status(budgets_for_month) if budgets_for_month else []

    return render_template("reports.html",
                           report=report,
                           budget_status=budget_status,
                           month_options=get_month_options(),
                           selected_month=selected_month,
                           now=datetime.now())


# ── CSV 导入导出 ──────────────────────────────────────────

@app.route("/export")
def export_csv():
    """导出交易记录到 CSV"""
    transactions = storage.get_all_transactions()
    if not transactions:
        flash("⚠️ 没有交易记录可导出", "warning")
        return redirect(url_for("transactions"))

    # 生成临时 CSV
    csv_path = os.path.join(storage.data_dir, "export.csv")
    if not Utils.export_to_csv(transactions, csv_path):
        flash("❌ 导出 CSV 文件失败", "danger")
        return redirect(url_for("transactions"))

    return send_file(
        os.path.abspath(csv_path),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"finance_{datetime.now().strftime('%Y%m%d')}.csv"
    )


@app.route("/import", methods=["POST"])
def import_csv():
    """导入交易记录"""
    if "csv_file" not in request.files:
        flash("❌ 请选择 CSV 文件", "danger")
        return redirect(url_for("transactions"))

    file = request.files["csv_file"]
    if file.filename == "":
        flash("❌ 请选择文件", "danger")
        return redirect(url_for("transactions"))

    if not file.filename.endswith(".csv"):
        flash("❌ 请上传 CSV 文件", "danger")
        return redirect(url_for("transactions"))

    temp_path = os.path.join(storage.data_dir, "_import_temp.csv")
    file.save(temp_path)

    count, ids = Utils.import_from_csv(temp_path, storage)

    try:
        os.remove(temp_path)
    except OSError:
        pass

    if count > 0:
        _save_last_import_ids(ids)
        flash(f"✅ 成功导入 {count} 条记录，可撤销", "success")
    else:
        flash("⚠️ 未导入任何记录，请检查文件格式", "warning")

    return redirect(url_for("transactions"))


# ── 微信账单导入 ─────────────────────────────────────────

@app.route("/import/wechat", methods=["POST"])
def import_wechat():
    """导入微信账单 Excel 文件"""
    if "wechat_file" not in request.files:
        flash("❌ 请选择微信账单 Excel 文件", "danger")
        return redirect(url_for("transactions"))

    file = request.files["wechat_file"]
    if file.filename == "":
        flash("❌ 请选择文件", "danger")
        return redirect(url_for("transactions"))

    if not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        flash("❌ 请上传 Excel 文件（.xlsx 或 .xls）", "danger")
        return redirect(url_for("transactions"))

    temp_path = os.path.join(storage.data_dir, "_wechat_import.xlsx")
    file.save(temp_path)

    try:
        transactions, errors = parse_wechat_excel(temp_path)

        if not transactions and not errors:
            flash("⚠️ 未识别到有效交易记录，请确认是微信导出的账单文件", "warning")
            return redirect(url_for("transactions"))

        saved_ids = []
        for t in transactions:
            storage.save_transaction(t)
            saved_ids.append(t.id)

        if saved_ids:
            _save_last_import_ids(saved_ids)
            flash(f"✅ 成功导入 {len(saved_ids)} 条微信账单记录，可撤销", "success")
        else:
            flash("⚠️ 未能解析出有效记录，请检查文件格式", "warning")

        if errors:
            for err in errors[:3]:
                flash(f"⚠️ {err}", "warning")

    except Exception as e:
        flash(f"❌ 导入失败: {e}", "danger")
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

    return redirect(url_for("transactions"))


# ── 撤销导入 ────────────────────────────────────────────

@app.route("/import/undo")
def undo_import():
    """撤销最近一次导入"""
    ids = _load_last_import_ids()
    if not ids:
        flash("⚠️ 没有可撤销的导入记录", "warning")
        return redirect(url_for("transactions"))

    deleted = 0
    for tid in ids:
        if storage.delete_transaction(tid):
            deleted += 1

    if deleted > 0:
        flash(f"✅ 已撤销导入，删除了 {deleted} 条记录", "success")
    else:
        flash("⚠️ 未找到可删除的记录（可能已手动删除）", "warning")

    # 清空记录防止重复撤销
    _save_last_import_ids([])

    return redirect(url_for("transactions"))


# ── AI 聊天 ──────────────────────────────────────────────

@app.route("/chat")
def chat_page():
    """AI 聊天页面"""
    return render_template("chat.html", now=datetime.now())


@app.route("/api/chat/send", methods=["POST"])
def chat_send():
    """发送聊天消息"""
    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"reply": "消息不能为空"})

    user_msg = data["message"].strip()
    if not user_msg:
        return jsonify({"reply": "消息不能为空"})

    # 从请求中获取对话历史
    history = data.get("history", "")
    messages = []
    if history:
        try:
            messages = json.loads(history)
        except Exception:
            messages = []

    messages.append({"role": "user", "content": user_msg})

    # 控制上下文长度（保留最近 20 条）
    if len(messages) > 20:
        messages = messages[-20:]

    system_prompt = (
        "你是一个专业的个人财务顾问。你可以回答关于理财、投资、储蓄、预算、税务等方面的问题。"
        "请用中文回答，语言亲切专业，回答简洁有条理。如果不是财务相关问题，礼貌告知用户你的专注领域。"
    )

    reply = ai_advisor.chat_send(messages, system_prompt)
    messages.append({"role": "assistant", "content": reply})

    return jsonify({
        "reply": reply,
        "history": json.dumps(messages, ensure_ascii=False)
    })


# ── API：AI 配置 ─────────────────────────────────────────

@app.route("/api/ai-config", methods=["POST"])
def save_ai_config():
    """保存 AI API Key"""
    key = request.form.get("api_key", "").strip()
    if not key:
        flash("❌ API Key 不能为空", "danger")
        return redirect(url_for("index"))
    if ai_advisor.save_key(key):
        flash("✅ API Key 已保存，AI 建议已启用", "success")
    else:
        flash("❌ 保存失败，请检查权限", "danger")
    return redirect(url_for("index"))


@app.route("/api/ai-config/clear", methods=["POST"])
def clear_ai_config():
    """清除 AI API Key"""
    ai_advisor.clear_config()
    flash("✅ 已清除 API Key，AI 建议已关闭", "success")
    return redirect(url_for("index"))


# ── API：图表数据 ─────────────────────────────────────────

@app.route("/api/chart-data")
def chart_data():
    """返回 Chart.js 图表数据（JSON）"""
    analyzer = get_analyzer()

    # 支出分类
    expense_breakdown = analyzer.get_category_breakdown(TransactionType.EXPENSE)

    # 收入分类
    income_breakdown = analyzer.get_category_breakdown(TransactionType.INCOME)

    # 近日支出趋势
    daily_expense = analyzer.get_daily_expense(days=30)

    # 月度数据（近6个月）
    today = datetime.now()
    monthly_data = {}
    for i in range(5, -1, -1):
        year = today.year
        month = today.month - i
        if month <= 0:
            year -= 1
            month += 12
        report = analyzer.get_monthly_report(year, month)
        monthly_data[f"{year}-{month:02d}"] = {
            "income": report["summary"]["total_income"],
            "expense": report["summary"]["total_expense"],
            "balance": report["summary"]["balance"]
        }

    return jsonify({
        "expense_breakdown": expense_breakdown,
        "income_breakdown": income_breakdown,
        "daily_expense": daily_expense,
        "monthly_data": monthly_data
    })


@app.route("/api/ai-suggestions")
def api_ai_suggestions():
    """异步获取 AI 建议（不阻塞页面加载）"""
    transactions = storage.get_all_transactions()
    analyzer = Analyzer(transactions)

    summary = analyzer.get_summary()
    expense_breakdown = analyzer.get_category_breakdown(TransactionType.EXPENSE)
    income_breakdown = analyzer.get_category_breakdown(TransactionType.INCOME)
    trends = analyzer.get_trends()
    budgets = storage.get_budgets()
    budget_status = analyzer.check_budget_status(budgets) if budgets else []
    anomalies = analyzer.detect_anomalies()
    periodic = analyzer.detect_periodic_payments()
    prediction = analyzer.predict_next_month()
    score = analyzer.calculate_financial_score(budgets)

    if ai_advisor.is_configured():
        suggestions = ai_advisor.get_ai_suggestions(
            summary, expense_breakdown, income_breakdown,
            trends, budget_status, anomalies, periodic, prediction, score
        )
    else:
        suggestions = []

    return jsonify({
        "suggestions": suggestions,
        "configured": ai_advisor.is_configured()
    })


# ── 启动 ──────────────────────────────────────────────────

@app.errorhandler(404)
def page_not_found(e):
    """404 页面"""
    return f'''
<!DOCTYPE html><html lang="zh-CN"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>404 - 页面未找到</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
<style>body{{display:flex;align-items:center;justify-content:center;min-height:100vh;background:#f8f9fc;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}}</style>
</head><body>
<div class="text-center px-3">
    <i class="bi bi-emoji-frown" style="font-size:5rem;color:#ccc;"></i>
    <h2 class="mt-3 fw-bold" style="color:#5a5c69;">404</h2>
    <p class="text-muted mb-4">您访问的页面不存在</p>
    <a href="/" class="btn btn-primary btn-lg"><i class="bi bi-house-door me-1"></i>返回首页</a>
</div>
</body></html>
''', 404


def open_browser(url="http://127.0.0.1:5000"):
    """延迟打开浏览器"""
    import threading
    def _open():
        import time
        time.sleep(1.5)
        try:
            webbrowser.open(url)
        except Exception:
            pass
    threading.Thread(target=_open, daemon=True).start()


if __name__ == "__main__":
    # 找一个可用端口
    import socket
    port = 5000
    for p in range(5000, 5010):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(("127.0.0.1", p))
            s.close()
            port = p
            break
        except OSError:
            continue

    print()
    print("=" * 54)
    print("      个人财务管理系统 (开发模式)")
    print("=" * 54)
    print("  访问地址: http://127.0.0.1:%d" % port)
    print("  数据目录: %s" % DATA_DIR)
    print("  关闭方式: 按 Ctrl+C 停止")
    print("=" * 54)
    print()

    open_browser(f"http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
