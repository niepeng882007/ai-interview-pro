# AI 专属面试官需求与架构文档 (PRD)

## 1. 项目概述

本项目旨在打造一个高度真实、严厉且具备教学辅导能力的专属 AI 面试官系统。该系统基于真实简历上下文，具备"面试与求助双模式"，并能严格按照设定的 A-B-C 三阶段流程控制面试进度。

## 2. 核心模块设计

### 2.1 角色与 Agent 模块

* **严厉面试官 (Agent A)：**
  * **职责：** 提问、追问、打断、推进面试进度。
  * **人设：** 严厉、专业、反"假大空"、逻辑缜密。
  * **模型：** Claude Sonnet 4（生产）/ DeepSeek Chat（测试），Temperature 0.8。
* **专业求职者 (Agent B / 求助机制)：**
  * **职责：** 在用户主动触发（按钮/指令）时提供"完美回答"与"破题心法"。
  * **输出格式：** 结构化 JSON。包含 `perfect_answer`（中文）和 `analysis`（中文，解析面试官意图和答题思路）和 `key_points`（要点列表）。
  * **模型：** Claude Opus 4（生产）/ DeepSeek Chat（测试），Temperature 0.4。
  * **隔离性：** 求助结果为侧通道输出，面试官 Agent 不可见。
* **幕后调度与总结 (Agent C)：**
  * **职责：** 评估对话深度与覆盖广度，判断阶段流转条件；生成阶段摘要和评分；生成最终评估报告。
  * **模型：** GPT-4o（生产）/ DeepSeek Chat（测试），Temperature 0.2。

### 2.2 上下文与记忆管理模块

* **滑动窗口 (Sliding Window)：** 仅携带最近 N 轮对话（默认 N=5）。
* **阶段摘要 (Stage Summary)：** 每次阶段流转时，Agent C 总结上一阶段的表现，注入到下一阶段的系统 Prompt 中作为"前序简报"。
* **全局静态区 (Static Context)：** 用户简历 JSON，以切入项目为焦点构建的简历摘要。
* **跨场次防重复 (Cross-Session Memory)：** SQLite 记录历史已考察过的知识点，新面试初始化时注入 Prompt 强制避开雷同问题。

### 2.3 面试流程状态机 (A → B → C)

* **初始化：** 随机抽取简历中的 1 个项目作为切入点 + 随机选取 1 个侧重点（架构/源码/工程落地）。
* **Stage A (深挖验证)：** 针对项目深度"剥洋葱"式追问，验证候选人真实理解程度。
* **Stage B (场景考察)：** 引入具体场景（如高并发突发、系统崩溃），考察工程应对能力。
* **Stage C (难点与反思)：** 引导总结、项目重构思考、最大亮点挖掘。

**阶段流转条件：**
* 最低 3 轮才允许流转（hard floor）
* 最高 10 轮强制流转（hard ceiling）
* 中间区间：综合评估 depth_saturation(0.4) + coverage_breadth(0.3) + diminishing_returns(0.3) >= 7.0

### 2.4 评分体系

每阶段从四个维度评分（1-10 分）：
* **技术深度 (technical_depth)**
* **表达清晰度 (communication_clarity)**
* **逻辑性 (logical_reasoning)**
* **实践经验 (practical_experience)**

最终推荐等级：STRONG_HIRE / HIRE / LEAN_HIRE / LEAN_NO_HIRE / NO_HIRE

### 2.5 技术栈

* **核心框架：** Python 3.11
* **多 Agent 编排：** LangGraph（手动节点编排模式，非 graph.invoke）
* **大模型网关：** LiteLLM（统一接口，支持 DeepSeek / Anthropic / OpenAI）
* **数据模型：** Pydantic v2
* **Prompt 管理：** Jinja2 模板（8 个模板文件）
* **数据库：** SQLite（面试历史、跨场次防重复、对话日志）
* **API 层：** FastAPI + Uvicorn（`api.py`，REST 端点，snake_case→camelCase 自动转换）
* **前端（主）：** React 19 + TypeScript + TailwindCSS 3.4 + Framer Motion（明暗主题，`frontend/`）
* **前端（旧）：** Streamlit（保留兼容，`app.py` + `src/ui/`）

### 2.6 交互设计

#### 2.6.1 双区对立布局

主界面采用双区布局，通过空间和色彩对比营造面试压迫感与教练安全感：

* **React 实现：** `flex` 布局 + Framer Motion 动画，支持明暗主题切换。字体：Outfit（标题）+ Figtree（正文）。
* **Streamlit 实现：** `st.columns([7, 3])` + 自定义 HTML/CSS 注入。
* **Interview Zone（左侧 ~70%）：** 冷色系（Indigo → Violet → Rose 三阶段递进）。面试官消息使用自定义气泡 + 左侧彩色竖条。
* **Coach Zone（右侧 ~30%）：** 暖色系（Emerald 强调色），始终可见，圆角玻璃态卡片，非隐藏 expander。

#### 2.6.2 面试官压迫感机制

* **消息视觉递进：** 面试官气泡左竖条颜色随阶段升级（深蓝 → 深紫 → 近黑红），追问时变暗红。
* **响应计时器：** 输入框上方细条随等待时间变色（灰 → 琥珀 → 暗红），阈值跨阶段收紧。
  * Stage A: 60s / 120s / 180s
  * Stage B: 45s / 90s / 150s
  * Stage C: 30s / 60s / 120s
* **思考指示器：** 面试官回复前显示脉冲 `...`，速度随阶段加快（1.5s → 1.0s → 0.7s）。

#### 2.6.3 教练安全感机制

* **始终可见：** Coach Zone 在未求助时显示阶段感知的待机文案（安抚/策略/鼓励）。
* **三 tab 结构：** 完美回答 | 破题心法 | 要点速览。
* **四重隐私保障：** 空间隔离 + 显式 🔒 标签 + 聊天区零痕迹 + 每次底部提醒"面试官无法看到此内容"。
* **按钮重命名：** "求助" → "教练分析"，放置于 Coach Zone 内。

#### 2.6.4 流程透明组件

* **Stage Pipeline Bar：** 主区域顶部三阶段流转可视化（✓ 已完成 / ● 进行中 / ○ 待进行）。
* **Sidebar 增强：** 轮次进度条（0-10 可视化） + 话题标签 + 转场就绪提示 + 已完成阶段可展开评分。
* **阶段转场卡片：** 分隔线 + 四维评分 + 关键发现 + 可展开的调度系统分析（`depth_saturation` 等维度）。
* **最终报告：** 色彩编码结论横幅 + 分阶段 tabs + 优势/不足双列 + 导出 JSON。

#### 2.6.5 设计原则

* **不显示实时评分**：真实面试无计分板，防止用户追数字而非练习表达。
* **转场卡片仅注入 display_messages**：不污染 LLM context。
* **不显示求助计数**：教练区是无评判空间。

### 2.7 V1 范围决策

* **包含：** 三 Agent 全功能、三阶段状态机、量化评分、跨场次防重复、Streamlit UI
* **不包含：** 语言切换功能（全程中文，英文模式留 V2）、语音/WebRTC、自动检测卡壳

### 2.7 简历输入

* **格式：** 用户手动粘贴 JSON，系统通过 Pydantic Schema 验证
* **Schema 定义：** `src/models/resume.py`（ResumeSchema）
* **示例：** `data/sample_resume.json`
