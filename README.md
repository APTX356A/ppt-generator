# 🎯 智能PPT生成系统
> 基于大模型的多模态PPT自动生成Agent · 华北电力大学毕业设计

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://reactjs.org)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek--V3-4f46e5.svg)](https://platform.deepseek.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 📖 项目简介

本系统基于**多Agent协同架构**，实现从用户输入主题到生成专业PPT文件的端到端自动化流程。
系统采用DeepSeek大语言模型驱动内容生成，结合语义图文匹配、质量评估与自反思机制，
输出具有合理逻辑结构和美观视觉效果的演示文稿。

### 核心创新点

- **多Agent协同工作流**：PlannerAgent → ContentAgent → VisualAgent → ReviewAgent 四阶段协同
- **质量自反思机制**：ReviewAgent自动评估内容质量，低于阈值触发重试，实现"感知—决策—反馈"闭环
- **语义图文匹配**：基于sentence-transformers多语言语义向量替代CLIP，实现图文语义匹配
- **多维度评估体系**：ROUGE、BLEU指标 + 结构质量评分 + 用户主观问卷

---

## 🏗️ 系统架构

```
用户输入主题
      │
      ▼
┌─────────────┐
│ PlannerAgent │  需求理解 + 大纲规划
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ ContentAgent │  LLM驱动详细内容生成（DeepSeek-V3）
└──────┬──────┘
       │
       ▼
┌─────────────┐    ┌──────────────┐
│ VisualAgent  │───▶│ ClipMatcher  │  语义图文匹配
└──────┬──────┘    └──────────────┘
       │                   │
       │            ┌──────────────┐
       │            │  ImageAgent  │  Unsplash图片获取
       │            └──────────────┘
       ▼
┌─────────────┐
│ ReviewAgent  │  质量评估（ROUGE/BLEU/结构分）
└──────┬──────┘
       │ 不合格 → 重试（最多2次）
       │ 合格 ↓
       ▼
┌─────────────┐
│  PPTBuilder  │  python-pptx生成专业PPT
└─────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Node.js 16+
- DeepSeek API Key（[申请地址](https://platform.deepseek.com)）

### 安装依赖

```bash
# 后端
cd backend
pip install -r requirements.txt

# 可选：启用语义图文匹配（推荐）
pip install sentence-transformers

# 前端
cd frontend
npm install
```

### 配置

编辑 `backend/config.py`：

```python
API_PROVIDER     = "deepseek"
DEEPSEEK_API_KEY = "your-api-key-here"
```

### 启动

```bash
# 终端1：启动后端
cd backend
python app.py

# 终端2：启动前端
cd frontend
npm start
```

浏览器访问 `http://localhost:3000` 即可使用。

---

## 📁 项目结构

```
ppt-generator/
├── backend/
│   ├── app.py                 # FastAPI主程序
│   ├── config.py              # 配置文件（API Key等）
│   ├── agent_workflow.py      # 多Agent工作流核心
│   ├── clip_matcher.py        # 语义图文匹配模块
│   ├── content_generator.py   # 内容生成路由
│   ├── image_agent.py         # 图片获取Agent
│   ├── ppt_builder.py         # PPT构建模块
│   ├── evaluator.py           # ROUGE/BLEU评估模块
│   ├── run_eval.py            # 一键评估实验脚本
│   ├── boundary_test.py       # 边界情况测试脚本
│   ├── requirements.txt       # Python依赖
│   ├── data/
│   │   └── content_database.py  # 预设主题内容库（12个主题）
│   ├── output/                # 生成的PPT文件
│   ├── image_cache/           # 图片缓存目录
│   └── eval_output/           # 评估结果输出
│       ├── eval_summary.json      # 实验评估数据
│       └── boundary_test_report.json  # 边界测试报告
├── frontend/
│   ├── src/
│   │   ├── App.js             # 主界面组件
│   │   └── App.css            # Ocean Gradient主题样式
│   └── package.json
└── README.md
```

---

## 📊 实验结果

### 结构质量评估（3个主题）

| 主题 | 结构分 | 等级 | ReviewAgent评分 | 耗时 |
|------|--------|------|----------------|------|
| 量子计算 | 100/100 | 优秀 | 8.0/10 | 56.1s |
| 碳中和与绿色能源 | 100/100 | 优秀 | 7.5/10 | 47.6s |
| 元宇宙技术架构 | 100/100 | 优秀 | 7.5/10 | 45.1s |
| **平均** | **100/100** | **优秀** | **7.67/10** | **49.6s** |

### 文本质量评估（ROUGE/BLEU）

| 指标 | 数值 |
|------|------|
| ROUGE-1 F1 | 0.5847 |
| ROUGE-2 F1 | 0.3398 |

### 用户主观评分

| 维度 | 得分 |
|------|------|
| 内容质量 | 4.0/5.0 |
| 逻辑结构 | 3.0/5.0 |
| 视觉设计 | 5.0/5.0 |
| 实用价值 | 5.0/5.0 |
| 整体满意度 | 4.0/5.0 |
| **综合平均** | **4.2/5.0（84分）** |

### 边界测试

15个测试用例，覆盖正常输入、超长输入、特殊字符、奇怪主题、安全注入五类场景。

**通过率：15/15（100%）**

---

## 🛠️ 技术栈

| 层次 | 技术 |
|------|------|
| 前端 | React 18 · Axios |
| 后端 | Python · FastAPI · Uvicorn |
| LLM | DeepSeek-V3（兼容OpenAI SDK） |
| PPT生成 | python-pptx |
| 图文匹配 | sentence-transformers |
| 图片来源 | Unsplash API · picsum.photos |
| 评估指标 | ROUGE-1/2 · BLEU-1/2/4（手动实现） |

---

## 📝 运行评估实验

```bash
cd backend

# 完整评估实验（ROUGE/BLEU/用户问卷）
python run_eval.py

# 边界情况测试
python boundary_test.py
```

---

## 📄 许可证

MIT License · 仅供学术研究使用