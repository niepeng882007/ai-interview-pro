# AI Interview Pro

基于多 Agent 协作的 AI 技术面试官系统。通过严厉面试官 + 求助教练 + 智能调度三个 Agent 的配合，模拟真实技术面试场景，帮助候选人进行面试练习。

## 核心特性

- **三 Agent 协作**：面试官（提问追问）、求助教练（参考答案）、调度系统（流程控制 + 评分）
- **三阶段面试流程**：深挖验证 → 场景考察 → 难点反思，逐步递进
- **智能阶段流转**：基于对话深度、覆盖广度、递减收益的复合评分自动判断
- **量化评分体系**：技术深度、表达清晰度、逻辑性、实践经验四维评估
- **求助模式**：面试中随时求助，获取完美回答 + 破题心法，面试官不感知
- **双区对立布局**：冷色面试区（压迫感）+ 暖色教练区（安全感），空间隔离 + 色彩对比
- **流程透明**：阶段 Pipeline Bar、轮次进度条、转场评估卡片，A→B→C 流转全程可见
- **跨场次防重复**：记录历史已考察话题，新面试自动避开
- **灵活模型配置**：支持 DeepSeek / Anthropic / OpenAI 等多家模型一键切换

## 技术栈

| 组件 | 技术 |
|------|------|
| 核心框架 | Python 3.11 |
| 多 Agent 编排 | LangGraph |
| 大模型网关 | LiteLLM |
| 前端 (新) | React 19 + TypeScript + TailwindCSS + Framer Motion |
| 前端 (旧) | Streamlit（保留兼容） |
| Prompt 管理 | Jinja2 模板 |
| 数据库 | SQLite |
| 数据模型 | Pydantic v2 |

## 快速开始

### 1. 安装依赖

```bash
pip install -e .
```

### 2. 配置 API Key

复制并编辑环境变量文件：

```bash
cp .env.example .env
```

编辑 `.env`，填入 API Key：

```env
# 使用 DeepSeek（默认）
LLM_PROFILE=deepseek
DEEPSEEK_API_KEY=sk-your-key

# 或使用生产配置（Anthropic + OpenAI）
# LLM_PROFILE=production
# ANTHROPIC_API_KEY=sk-ant-your-key
# OPENAI_API_KEY=sk-your-key
```

### 3. 启动

**推荐方式（FastAPI + React）：**

```bash
# 终端 1：启动 API 服务
uvicorn api:app --reload --port 8000

# 终端 2：启动前端开发服务器
cd frontend && npm install && npm run dev
```

访问 `http://localhost:5173`，前端自动代理 `/api` 请求到后端。支持明暗主题切换。

**生产部署：**

```bash
cd frontend && npm run build  # 构建前端到 frontend/dist/
uvicorn api:app --port 8000   # FastAPI 自动 serve 静态文件
```

**Streamlit 前端（旧版兼容）：**

```bash
streamlit run app.py
```

### 4. 使用流程

1. 在左侧边栏粘贴 JSON 格式简历 → 点击「验证简历」
2. 点击「开始面试」，顶部 Pipeline Bar 显示当前阶段
3. 面试官在左侧 Interview Zone 提问（冷色气泡），输入框上方计时器提示答题时间
4. 右侧 Coach Zone 始终可见，点击「教练分析」获取参考答案（三 tab：完美回答 / 破题心法 / 要点速览）
5. 阶段切换时显示转场卡片（四维评分 + 关键发现 + 调度分析）
6. 三阶段完成后生成色彩编码的评估报告，支持 JSON 导出

## 简历 JSON 格式

```json
{
  "name": "姓名",
  "target_role": "目标岗位",
  "years_of_experience": 5,
  "skills": [
    {"name": "Java", "proficiency": "expert"}
  ],
  "work_experience": [
    {
      "company": "公司名",
      "title": "职位",
      "duration": "2021-至今",
      "projects": [
        {
          "name": "项目名称",
          "role": "角色",
          "duration": "2022-2023",
          "tech_stack": ["Java", "Redis"],
          "description": "项目描述",
          "highlights": ["亮点1"],
          "challenges": ["挑战1"]
        }
      ]
    }
  ],
  "education": "学历信息"
}
```

`proficiency` 取值：`expert`（精通）、`proficient`（熟练）、`familiar`（了解）

完整示例参考 `data/sample_resume.json`。

## 模型配置

通过 `LLM_PROFILE` 环境变量切换预设方案：

### `deepseek`（默认，低成本测试）

| Agent | 模型 | Temperature |
|-------|------|-------------|
| 面试官 (A) | deepseek-chat | 0.8 |
| 求助教练 (B) | deepseek-chat | 0.4 |
| 调度系统 (C) | deepseek-chat | 0.2 |

### `production`（生产环境，最佳效果）

| Agent | 模型 | Temperature | 设计理由 |
|-------|------|-------------|----------|
| 面试官 (A) | Claude Sonnet 4 | 0.8 | 灵活追问，创造性高 |
| 求助教练 (B) | Claude Opus 4 | 0.4 | 最强模型，高质量答案 |
| 调度系统 (C) | GPT-4o | 0.2 | 结构化判断，跨模型避免自我强化偏差 |

自定义配置：编辑 `src/llm/config.py` 中的 `PROFILES` 字典。

## 项目架构

```
ai-interview-pro/
├── app.py                       # Streamlit 入口（兼容）
├── frontend/                    # React 前端（推荐）
│   ├── src/
│   │   ├── App.tsx              #   应用入口，双区布局
│   │   ├── index.css            #   全局 CSS（主题变量、玻璃态、动画）
│   │   ├── types.ts             #   TypeScript 类型定义
│   │   ├── mock-data.ts         #   演示用 Mock 数据
│   │   ├── hooks/useTheme.ts    #   明暗主题 Hook
│   │   └── components/
│   │       ├── PipelineBar.tsx  #     三阶段 Pipeline 可视化
│   │       ├── ChatArea.tsx     #     面试对话区（消息气泡 + 计时器）
│   │       ├── CoachZone.tsx    #     私密教练区（三 tab + 隐私保障）
│   │       ├── Sidebar.tsx      #     侧边栏（简历、状态、话题标签）
│   │       ├── TransitionCard.tsx #   阶段转场卡片（分数环 + 关键发现）
│   │       ├── FinalReport.tsx  #     最终评估报告（色彩横幅 + 导出）
│   │       └── ThemeToggle.tsx  #     明暗主题切换
│   ├── tailwind.config.ts       #   TailwindCSS 配置（自定义色彩体系）
│   └── package.json
├── src/
│   ├── models/                  # Pydantic 数据模型
│   │   ├── resume.py            #   简历 Schema
│   │   ├── state.py             #   面试状态（核心）
│   │   ├── messages.py          #   求助响应
│   │   └── evaluation.py        #   评分模型
│   ├── agents/                  # Agent 节点实现
│   │   ├── interviewer.py       #   Agent A: 严厉面试官
│   │   ├── helper.py            #   Agent B: 求助教练
│   │   └── orchestrator.py      #   Agent C: 调度 + 评分 + 摘要
│   ├── graph/
│   │   ├── builder.py           #   手动节点编排（init/turn/help）
│   │   └── routing.py           #   条件路由函数
│   ├── llm/
│   │   ├── config.py            #   多 Profile 模型配置
│   │   └── client.py            #   LiteLLM 封装
│   ├── context/
│   │   ├── window.py            #   滑动窗口（最近 5 轮）
│   │   └── static.py            #   简历上下文构建
│   ├── prompts/                 #   Jinja2 Prompt 模板（8 个）
│   ├── db/                      #   SQLite 持久化
│   └── ui/                      #   Streamlit UI 组件（双区布局）
│       ├── styles.py            #     全局 CSS（双区色彩、气泡、动画）
│       ├── chat.py              #     自定义 HTML 消息渲染 + 计时器
│       ├── help_panel.py        #     Coach Zone（始终可见教练区）
│       ├── sidebar.py           #     侧边栏（进度条、话题标签）
│       ├── progress.py          #     Stage Pipeline Bar
│       ├── transition.py        #     阶段转场卡片
│       └── report.py            #     最终评估报告
└── data/
    └── sample_resume.json       # 示例简历
```

## 面试流程详解

### Stage A: 深挖验证

系统随机选取简历中的一个项目 + 一个侧重点（架构/源码/工程），对候选人进行「剥洋葱式」追问，验证真实理解程度。

### Stage B: 场景考察

抛出具体工程场景（高并发、系统崩溃、数据不一致），测试候选人的工程应对能力和排查方法论。

### Stage C: 难点与反思

引导候选人总结最大挑战、重构思考、技术债务和成长反思。

### 阶段流转条件

- **最低 3 轮**才允许流转
- **最高 10 轮**强制流转
- 中间区间：综合评估深度饱和度(40%)、覆盖广度(30%)、递减收益(30%)，复合分 >= 7.0 触发流转

## 评分维度

每个阶段从四个维度评分（1-10 分）：

| 维度 | 说明 |
|------|------|
| 技术深度 | 对技术原理和实现细节的理解程度 |
| 表达清晰度 | 能否条理清晰地阐述复杂系统 |
| 逻辑性 | 回答的逻辑链条是否完整、自洽 |
| 实践经验 | 是否有真实的动手经验而非纸上谈兵 |

最终推荐等级：STRONG_HIRE / HIRE / LEAN_HIRE / LEAN_NO_HIRE / NO_HIRE
