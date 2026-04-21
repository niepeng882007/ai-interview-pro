# 项目上下文索引（Single Entry）

本文件是项目上下文的单一导航入口（single entry）。  
深度上下文统一收敛到 `docs/`，`README.md` 保持面向使用者的快速上手视角。

## 文档地图

| 文档 | 作用 | 维护责任 |
|---|---|---|
| [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) | 系统边界、组件关系、关键数据流、状态机规则、配置真相来源 | 功能变更提交者 |
| [`docs/DOMAIN.md`](DOMAIN.md) | 领域术语、核心对象语义、业务不变量 | 产品/后端共同维护 |
| [`docs/ADR/000-template.md`](ADR/000-template.md) | ADR 模板与命名规范 | 技术负责人 |
| [`docs/ADR/001-manual-orchestration.md`](ADR/001-manual-orchestration.md) | 手动编排决策记录 | 架构维护者 |
| [`docs/ADR/002-help-side-channel-and-dual-frontend.md`](ADR/002-help-side-channel-and-dual-frontend.md) | 求助侧通道与双前端策略决策记录 | 架构维护者 |
| [`docs/TASK_TEMPLATE.md`](TASK_TEMPLATE.md) | 任务输入模板（固定字段） | 所有需求提出者 |
| [`docs/DOD_CHECKLIST.md`](DOD_CHECKLIST.md) | 任务完成定义（含命令证据与兼容性声明） | 实施者与评审者 |

## 何时必须更新文档

发生以下任一变更时，PR 必须同步更新对应文档：

1. FastAPI 路由、请求/响应字段、会话生命周期变更：更新 `ARCHITECTURE.md`。  
2. `InterviewState` 关键字段、阶段流转规则、评分规则变更：更新 `ARCHITECTURE.md` 与 `DOMAIN.md`。  
3. LLM 路由/默认模型/API Key 环境变量变更（`.env.example`、`src/llm/config.py`）：更新 `ARCHITECTURE.md`。  
4. 业务术语含义变化（如“求助隔离”“流转就绪”定义调整）：更新 `DOMAIN.md`。  
5. 重要技术取舍（架构、存储、前端主次策略）变化：新增 ADR，命名遵循 `NNN-short-title.md`。  
6. 执行流程规范变化（任务输入字段、DoD 标准）：更新 `TASK_TEMPLATE.md` / `DOD_CHECKLIST.md`。  

## 文档级接口约束

1. `docs/TASK_TEMPLATE.md` 的字段是固定接口，允许补充内容，不允许删除字段。  
2. ADR 文件命名固定为 `NNN-short-title.md`，`NNN` 三位递增编号。  
3. `docs/CONTEXT_INDEX.md` 是唯一导航入口；新增上下文文档时，必须先在此处登记。  

## README 审查备注（2026-04-06）

`README.md` 当前结构完整，覆盖：核心特性、启动方式、架构概览、面试流程与评分维度。  
本轮不改 README，仅记录同步规则与已识别漂移风险。

### 后续同步规则

1. README 面向“上手与演示”；深度技术细节放在 `docs/`。  
2. 若 README 与代码冲突，以代码为准，并在当次 PR 同步修正文档。  
3. README 只保留稳定内容；易变化参数（模型默认值、环境变量键名）应链接到 `ARCHITECTURE.md`。  

### 已识别易漂移点

1. README 中“模型 profile（`LLM_PROFILE`）”描述，与当前 `.env.example` / `src/llm/config.py` 的按-agent环境变量与路由注册机制存在差异风险。  
2. README 中默认模型描述可能与 `AGENT_MODEL_CONFIGS` 的当前默认值不一致（当前代码默认 interviewer/helper 为 `openai/gemini-3.1-pro-preview`）。  
3. README 架构树较详尽，后续目录演进时容易滞后，应优先以 `ARCHITECTURE.md` 的“关键组件职责”作为维护基准。  
