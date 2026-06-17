# 智能财务管理系统 💰

> **个人学习项目 · AI 辅助开发**  
> 本项目全程借助 AI（Claude）完成代码编写，**思路和产品设计由本人提供**，仅用于个人学习、练习用途。

---

## 📋 项目简介

一个基于 Python Flask 的个人财务管理系统，支持：

- 📊 **仪表盘** — 财务总览、收支统计、图表可视化
- 💳 **交易管理** — 添加/删除/筛选收入支出记录
- 🎯 **预算管理** — 按月按分类设定预算，实时监控执行情况
- 📈 **月度报表** — 月度收支报告，分类明细
- 🤖 **AI 财务顾问** — 接入 DeepSeek / Gemini API，获取智能财务建议（可选）
- 📥 **数据导入导出** — 支持 CSV 导入导出、微信账单 Excel 解析
- 📦 **可打包为单文件 EXE** — 双击即用，无需配置 Python 环境

---

## 🚀 快速开始

### 方式一：直接运行（需要 Python 3.8+）

```bash
# 1. 克隆项目
git clone https://github.com/你的用户名/你的仓库名.git
cd 你的仓库名

# 2. 创建虚拟环境（推荐）
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
# source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动
python app.py
```

启动后浏览器会自动打开 `http://127.0.0.1:5000`，首次运行会自动生成示例数据。

### 方式二：打包为 EXE（无需 Python）

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller 财务管家.spec

# 打包后的 exe 在 dist/ 目录下
```

---

## 🗂️ 文件结构说明

| 文件 | 说明 |
|------|------|
| `app.py` | **Flask Web 主程序** — 路由、页面渲染、API 接口 |
| `_entry.py` | **PyInstaller 打包入口** — 双击 exe 时从此启动 |
| `models.py` | **数据模型** — Transaction（交易记录）、Budget（预算）、Category（分类） |
| `storage.py` | **数据存储** — 基于 JSON 文件的增删改查 |
| `analyzer.py` | **数据分析引擎** — 收支统计、趋势分析、异常检测、预算监控、月度预测、理财评分 |
| `utils.py` | **工具函数** — 金额/日期校验、CSV 导入导出、表格打印 |
| `wechat_parser.py` | **微信账单解析器** — 解析微信导出的 Excel 账单文件 |
| `ai_advisor.py` | **AI 财务顾问** — 调用 DeepSeek/Gemini API 获取智能建议和聊天问答 |
| `_secret.py` | **API Key 配置** — 填写自己的 AI API Key（见下方说明） |
| `seed_data.py` | **示例数据生成器** — 首次运行时自动生成演示数据 |
| `requirements.txt` | **Python 依赖** — Flask, openpyxl |
| `templates/` | **HTML 模板目录** — base.html, index.html, transactions.html 等 |

### 数据文件（运行时自动生成，位于 `data/` 目录）

| 文件 | 说明 |
|------|------|
| `data/transactions.json` | 交易记录数据 |
| `data/budgets.json` | 预算数据 |
| `data/_ai_config.json` | AI API Key 配置（通过界面保存时生成） |
| `data/_last_import.json` | 最近导入记录 ID（用于撤销导入） |

---

## 🔑 AI API Key 说明

> ⚠️ **本项目原内置的演示 API Key 已被移除。** 如需要使用 AI 财务建议功能，请自行申请 Key。

### 支持的 AI 提供商

| 提供商 | 申请地址 | Key 格式 |
|--------|----------|----------|
| **DeepSeek**（推荐） | https://platform.deepseek.com/ | `sk-` 开头 |
| **Google Gemini** | https://aistudio.google.com/ | 较长字符串，无固定前缀 |

### 配置方式

**方式一（推荐）：在软件界面中配置**
1. 启动系统后，在首页点击「设置 API Key」
2. 填入你的 Key，系统会自动识别提供商
3. 配置后 Key 会加密保存在本地，不会上传

**方式二：修改 `_secret.py` 文件**
```python
# 打开 _secret.py，取消注释并填入你的 Key：
BUILTIN_KEY = "sk-your-key-here"
```

> 🔒 Key 仅保存在本地，不会上传或泄露。  
> 💡 不配置 Key 不影响其他功能使用，仅 AI 建议和 AI 聊天不可用。

---

## ✨ 主要功能

### 仪表盘
- 财务摘要（总收入/支出/结余）
- 支出分类饼图 & 收入分类饼图
- 近 14 日支出趋势折线图
- 月度收支对比柱状图
- 理财健康评分
- 智能建议（本地规则 + AI 建议）

### 交易管理
- 添加收入/支出记录（选择分类、填写金额、日期、备注）
- 按类型/分类筛选
- 分页查看，按日期倒序
- 删除不需要的记录

### 预算管理
- 按分类、月份设置预算限额
- 实时监控执行进度（百分比进度条）
- 正常 / 警告 / 超支 三级状态提示

### 月度报表
- 月度收支汇总
- 各分类支出/收入明细
- Top 5 支出类别
- 预算执行情况对比

### AI 财务顾问
- 智能财务建议（基于你的真实财务数据）
- AI 聊天问答（财务相关咨询）
- 支持 DeepSeek 和 Gemini 两种 AI 模型

### 数据导入导出
- CSV 导出（可备份或导入其它工具）
- CSV 导入（批量添加记录）
- **微信账单导入** — 直接解析微信导出的 Excel 账单
- 导入撤销（误导入可一键回滚）

---

## 📦 技术栈

- **后端**: Python 3.8+, Flask
- **前端**: HTML, CSS (Bootstrap 5), JavaScript (Chart.js)
- **存储**: JSON 文件（无需数据库）
- **AI**: DeepSeek API / Google Gemini API（可选）
- **打包**: PyInstaller（可选，可打包为单文件 exe）
- **依赖极少**: 仅 Flask + openpyxl 两个第三方库

---

## 📝 学习说明

本项目是个人学习 Python Web 开发、数据分析、AI 接口集成的练习项目：

- 💡 **思路与设计**：本人提供产品思路、功能规划、UI 设计
- 🤖 **代码实现**：借助 AI（Claude）辅助编写代码
- 🎯 **目的**：学习 Flask 框架、数据分析、API 集成、项目打包等技能
- ⚠️ **注意**：项目使用 JSON 文件存储数据，适合个人/小规模使用，不适合生产环境

---

## 📄 License

MIT License — 仅供学习参考，禁止用于商业用途。
