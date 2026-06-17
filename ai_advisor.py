"""
AI 财务建议模块 - 支持 DeepSeek / Gemini 等 AI API
0 额外依赖：使用 Python 内置 urllib 直接调用 HTTP API
"""
import json
import os
import urllib.request
import urllib.error

# ═══════════════════════════════════════════════════════════════
#  🔑 AI API Key（重要）
#  Key 定义在 _secret.py 中，请按指引填入你自己的 Key。
#  也可以在软件界面中直接配置（保存到 data/_ai_config.json）。
# ═══════════════════════════════════════════════════════════════
try:
    from _secret import BUILTIN_KEY as _BUILTIN_KEY
except ImportError:
    _BUILTIN_KEY = ""

# ── 配置文件路径 ──
_CONFIG_FILE = None  # 由 init() 初始化


def init(data_dir: str):
    """初始化配置路径"""
    global _CONFIG_FILE
    _CONFIG_FILE = os.path.join(data_dir, "_ai_config.json")


def _load_config() -> dict:
    """读取已保存的配置"""
    if not _CONFIG_FILE or not os.path.exists(_CONFIG_FILE):
        return {}
    try:
        with open(_CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_config(cfg: dict) -> bool:
    """保存配置到本地"""
    if not _CONFIG_FILE:
        return False
    try:
        os.makedirs(os.path.dirname(_CONFIG_FILE), exist_ok=True)
        with open(_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False)
        return True
    except Exception:
        return False


def _detect_provider(api_key: str) -> str:
    """根据 Key 前缀自动判断 AI 提供商"""
    key = api_key.strip()
    if key.startswith("sk-"):
        return "deepseek"
    else:
        return "gemini"  # 兜底


def save_key(api_key: str) -> bool:
    """保存 API Key（自动识别提供商）"""
    provider = _detect_provider(api_key)
    return _save_config({
        "api_key": api_key.strip(),
        "provider": provider
    })


def clear_config() -> bool:
    """清除配置"""
    return _save_config({})


def is_configured() -> bool:
    """是否有可用的 Key（用户配置或内置默认）"""
    cfg = _load_config()
    return bool(cfg.get("api_key", "") or _BUILTIN_KEY)


def _build_prompt(summary: dict, expense_breakdown: dict, income_breakdown: dict,
                  trends: dict, budget_status: list, anomalies: list,
                  periodic: list, prediction: dict, score: dict) -> str:
    """构建发送给 AI 的 prompt"""
    lines = [
        "你是一个专业的个人财务顾问，请根据以下用户的财务数据给出 3~5 条具体的财务建议。",
        "要求：用中文，语气亲切但专业，每条建议独立成行，以 - 开头。",
        "如果数据很少（不足5笔），请说明数据不足以给出深度分析，并给出通用建议。",
        "",
        "【财务摘要】",
        f"总收入: ¥{summary.get('total_income', 0):.2f}",
        f"总支出: ¥{summary.get('total_expense', 0):.2f}",
        f"结余: ¥{summary.get('balance', 0):.2f}",
        f"交易笔数: {summary.get('transaction_count', 0)}",
        "",
    ]

    if expense_breakdown:
        lines.append("【支出分类明细】")
        for cat, amount in sorted(expense_breakdown.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {cat}: ¥{amount:.2f}")
        lines.append("")

    if income_breakdown:
        lines.append("【收入来源】")
        for cat, amount in sorted(income_breakdown.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {cat}: ¥{amount:.2f}")
        lines.append("")

    if trends:
        lines.append("【消费趋势】")
        lines.append(f"  近7天总支出: ¥{trends.get('recent_week_total', 0):.2f}")
        lines.append(f"  前7天总支出: ¥{trends.get('previous_week_total', 0):.2f}")
        lines.append(f"  变化: {trends.get('trend', '持平')} ({trends.get('change_percentage', 0):.1f}%)")
        lines.append("")

    if budget_status:
        lines.append("【预算执行】")
        for bs in budget_status:
            lines.append(f"  {bs['category']}: ¥{bs['actual']:.0f}/¥{bs['limit']:.0f} ({bs['percentage']:.0f}%) - {bs['status']}")
        lines.append("")

    if anomalies:
        lines.append("【异常支出】")
        for a in anomalies[:3]:
            lines.append(f"  {a.get('date', '')} {a.get('category', '')} ¥{a.get('amount', 0):.2f} (比平时高 {a.get('deviation_pct', 0):.0f}%)")
        lines.append("")

    if periodic:
        lines.append("【周期性支出】")
        for p in periodic[:3]:
            lines.append(f"  每月约 ¥{p['amount']:.0f} - {p['category']}")
        lines.append("")

    if prediction:
        lines.append("【下月预测】")
        lines.append(f"  预计支出: ¥{prediction.get('predicted_expense', 0):.2f}")
        lines.append(f"  预计结余: ¥{prediction.get('predicted_balance', 0):.2f}")
        if prediction.get('warning'):
            lines.append(f"  警告: {prediction['warning']}")
        lines.append("")

    if score:
        lines.append("【理财评分】")
        lines.append(f"  得分: {score.get('total', 0)}/100 ({score.get('level', 'N/A')})")
        lines.append("")

    lines.append("请给出具体、可操作的建议。")

    return "\n".join(lines)


def _parse_response(text: str) -> list:
    """解析 AI 返回的文本为建议列表"""
    if not text:
        return []
    suggestions = []
    for line in text.strip().split("\n"):
        line = line.strip()
        if line.startswith("- "):
            suggestions.append(line[2:])
        elif line.startswith("-"):
            suggestions.append(line[1:])
        elif line and not line.startswith("(") and len(line) > 10:
            suggestions.append(line)
    return suggestions[:5]


def _call_deepseek(api_key: str, prompt: str) -> list:
    """调用 DeepSeek API（OpenAI 兼容格式）"""
    url = "https://api.deepseek.com/chat/completions"
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一个专业的个人财务顾问。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 800
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    choices = result.get("choices", [])
    if not choices:
        return []
    text = choices[0].get("message", {}).get("content", "")
    return _parse_response(text)


def _call_gemini(api_key: str, prompt: str) -> list:
    """调用 Google Gemini API"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 800
        }
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    candidates = result.get("candidates", [])
    if not candidates:
        return []
    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    return _parse_response(text)


# ── 已支持的 AI 提供商路由表 ──
_PROVIDERS = {
    "deepseek": _call_deepseek,
    "gemini": _call_gemini,
}


def get_supported_providers() -> list:
    """返回支持的提供商列表"""
    return list(_PROVIDERS.keys())


def get_ai_suggestions(summary: dict, expense_breakdown: dict, income_breakdown: dict,
                       trends: dict, budget_status: list, anomalies: list,
                       periodic: list, prediction: dict, score: dict) -> list:
    """获取 AI 建议（自动根据配置选择提供商）"""
    cfg = _load_config()
    api_key = cfg.get("api_key", "")
    provider = cfg.get("provider", "")

    # 🔑 如果没有用户配置的 Key，尝试使用内置 Key（见 _secret.py）
    if not api_key:
        api_key = _BUILTIN_KEY
        provider = _detect_provider(_BUILTIN_KEY)

    if not api_key or not provider:
        return []

    prompt = _build_prompt(summary, expense_breakdown, income_breakdown,
                           trends, budget_status, anomalies, periodic, prediction, score)

    caller = _PROVIDERS.get(provider)
    if not caller:
        return [f"⚠️ 不支持的 AI 提供商: {provider}"]

    try:
        return caller(api_key, prompt)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if e.code == 401 or e.code == 403:
            return ["❌ API Key 无效或已过期，请检查后重新保存"]
        elif e.code == 429:
            return ["⚠️ API 请求过于频繁，请稍后再试"]
        return [f"⚠️ AI 服务暂时不可用（{e.code}），请稍后重试"]
    except urllib.error.URLError:
        return ["⚠️ 网络连接失败，AI 建议暂时不可用"]
    except Exception as e:
        return [f"⚠️ AI 建议获取失败: {str(e)[:50]}"]


# ── AI 聊天问答 ───────────────────────────────────────────

def chat_send(messages: list, system_prompt: str = "") -> str:
    """发送聊天消息，返回 AI 回复文本

    messages: [{"role": "user"|"assistant", "content": "..."}, ...]
    system_prompt: 可选系统提示词
    """
    cfg = _load_config()
    api_key = cfg.get("api_key", "")
    provider = cfg.get("provider", "")

    # 🔑 如果没有用户配置的 Key，尝试使用内置 Key（见 _secret.py）
    if not api_key:
        api_key = _BUILTIN_KEY
        provider = _detect_provider(_BUILTIN_KEY)

    if not api_key or not provider:
        return "请先配置 API Key"

    # 只支持 DeepSeek（OpenAI 兼容格式）
    if provider != "deepseek":
        return "聊天功能暂只支持 DeepSeek"

    url = "https://api.deepseek.com/chat/completions"
    payload = {
        "model": "deepseek-chat",
        "messages": [],
        "temperature": 0.8,
        "max_tokens": 2000,
    }

    if system_prompt:
        payload["messages"].append({"role": "system", "content": system_prompt})

    payload["messages"].extend(messages)

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        choices = result.get("choices", [])
        if not choices:
            return "AI 返回为空"
        return choices[0].get("message", {}).get("content", "")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if e.code == 401 or e.code == 403:
            return "❌ API Key 无效或已过期"
        elif e.code == 429:
            return "⚠️ 请求过于频繁，请稍后再试"
        return f"⚠️ 服务暂时不可用（{e.code}）"
    except urllib.error.URLError:
        return "⚠️ 网络连接失败，请检查网络"
    except Exception as e:
        return f"⚠️ 请求失败: {str(e)[:80]}"
