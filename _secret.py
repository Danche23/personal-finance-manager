"""
==============================================================
  🔑 AI API Key 配置
==============================================================

⚠️  重要说明 ⚠️
  本项目内置的演示 API Key 已被移除。

  如需使用 AI 财务建议功能，请自行申请 Key：
  方式一：在软件界面中点击"设置 API Key"按钮直接配置
  方式二：取消下方注释，填入你自己的 Key

  支持的 AI 提供商：
  - DeepSeek：https://platform.deepseek.com/ （推荐，兼容 OpenAI 格式）
  - Google Gemini：https://aistudio.google.com/

  API Key 格式：
  - DeepSeek：sk- 开头
  - Gemini：较长字符串，无固定前缀

  配置后 Key 会保存在本地 data/_ai_config.json 中。
==============================================================
"""

# ── 自行填入你的 API Key（取消下面注释，替换为你自己的 Key） ──
# 示例：BUILTIN_KEY = "sk-your-key-here"
BUILTIN_KEY = ""
