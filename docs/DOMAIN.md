# 领域语义（Domain Baseline）

## 1. 术语表（中英）

| 中文术语 | 英文术语 | 语义说明 |
|---|---|---|
| 面试会话 | Interview Session | 一次完整 A->B->C 面试过程，对应唯一 `session_id` |
| 入口项目 | Entry Project | 初始化时选定的深挖项目，作为阶段提问主轴 |
| 关注维度 | Focus Area | 初始侧重点：架构/源码/工程落地 |
| 阶段流转 | Stage Transition | 从当前阶段进入下一阶段的动作，由调度器决定并受硬约束 |
| 阶段摘要 | Stage Summary | 每阶段结束后生成的总结、发现与建议 |
| 阶段评分 | Stage Evaluation | 四维 1-10 评分与反馈文本 |
| 最终评估 | Final Evaluation | 全流程结束后给出的综合评级与结论 |
| 求助侧通道 | Help Side-Channel | 仅用户可见的教练输出，不暴露给面试官 |
| 跨场次防重复 | Cross-session Dedup | 基于历史已考察话题避免重复提问 |
| 探测层级 | Probing Level | 调度器评估的追问深度层级，用于控制追问策略 |

## 2. 核心领域对象

1. `ResumeSchema`（`src/models/resume.py`）
   - 用户输入简历的结构化约束。
2. `InterviewState`（`src/models/state.py`）
   - 会话运行时单一状态容器，包含对话、阶段、控制标记、输出、模型覆盖参数等。
3. `InterviewMessage` / `QuestionMeta`
   - 对话消息与问题元信息（追问层级、意图、主题、调度维度）。
4. `StageSummary` / `StageEvaluation` / `OverallScore`
   - 阶段总结、阶段评分、全局结论三层输出对象。
5. `HelpResponse`（`src/models/messages.py`）
   - 教练侧输出（完美回答、分析、要点）。

## 3. 业务不变量（必须保持）

1. 阶段序不可逆：`stage_a -> stage_b -> stage_c -> finished`。  
2. 流转由调度器建议 + 代码硬约束共同决定，不能只看 LLM `should_transition`。  
3. 求助输出与面试主链路隔离：求助内容不应被面试官读取或引用。  
4. `turn_count` 为全局累计，`stage_turn_count` 为阶段内计数，语义不可混用。  
5. 评分维度保持四项：技术深度、表达清晰度、逻辑性、实践经验。  
6. 阶段评分范围 1-10；最终整体评分范围 0-10。  
7. 历史话题去重基于候选人名称（`resume_name`）聚合。  

## 4. 关键规则语义

### 4.1 阶段流转语义

1. Stage A/C 最低 3 轮才可流转。  
2. Stage B 最低 5 轮才可流转。  
3. 任一阶段达到 10 轮强制流转。  

### 4.2 入口项目选择语义

优先级：

1. 用户显式 `selected_project`。  
2. 有 JD 时由 LLM 选最相关项目（失败时回退）。  
3. 按项目“信息丰富度”启发式选择（highlights/challenges/tech_stack）。  

### 4.3 模型路由语义

1. Agent 行为参数（temperature、max_tokens 等）来源于 agent 默认配置。  
2. 用户模型覆盖只改变路由（model/api_base/api_key_env），不改变 agent 行为参数。  

## 5. 领域边界与待澄清

当前已明确：

1. 主要用户是面试练习者，教练区默认“无评判空间”。  
2. React 为主前端，Streamlit 为兼容路径。  

待持续澄清（新增 ADR 或更新 DOMAIN）：

1. `resume_name` 去重键是否需要升级为稳定候选人 ID。  
2. 多语言策略是否长期固定中文，或引入多语言会话模式。  
3. 评分体系是否需要可配置权重与版本化。  
