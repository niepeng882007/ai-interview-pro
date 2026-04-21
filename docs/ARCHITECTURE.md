# 系统架构（半填充基线）

## 1. 系统边界

项目由以下子系统组成：

1. 后端 API：`api.py`（FastAPI，主服务入口）。  
2. 多 Agent 编排：`src/graph/` + `src/agents/`（面试官/教练/调度）。  
3. LLM 网关：`src/llm/`（LiteLLM 封装 + 模型路由）。  
4. 持久化：`src/db/`（SQLite，session、topic、对话日志、阶段评分）。  
5. 前端：`frontend/`（React 主前端）+ `app.py` / `src/ui/`（Streamlit 兼容前端）。  

## 2. 关键组件职责

1. `api.py`
   - 对外路由：模型列表、简历校验、面试会话、回合推进、求助、翻译、历史、重命名、删除、回放。
   - 会话内存：`_sessions`（进程内字典，生产建议外置）。
   - 持久化桥接：`SessionRepository`。
   - 输出规范：`snake_case -> camelCase`。
2. `src/graph/builder.py`
   - 初始化流程：`initialize_interview(...)`。
   - 回合主流程：`run_interview_turn(...)`（candidate -> orchestrator -> transition? -> interviewer）。
   - 求助侧流程：`run_help_request(...)`（仅 helper）。
3. `src/agents/orchestrator.py`
   - 决定是否流转（`should_transition`）。
   - 生成阶段总结与评分（`stage_transition_node`）。
   - 生成最终报告（`final_summary_node`）。
4. `src/llm/config.py` + `src/llm/client.py`
   - Agent 默认行为参数（temperature/max_tokens/timeout）。
   - 用户可选模型路由表（`MODEL_REGISTRY`）。
   - 路由优先级：`model_override` > agent 默认配置。
5. `src/db/repository.py`
   - session CRUD、topic 复用去重、对话日志、阶段评分、回放装配。

## 3. 关键数据流

### 3.1 初始化面试

1. `POST /api/interviews` 接收简历与可选 JD/项目/模型覆盖。  
2. `initialize_interview` 选择 entry project（用户指定 > JD 匹配 > richness fallback）。  
3. 计算 focus area（按年限加权随机）。  
4. 生成首条 interviewer 消息并落库。  

### 3.2 回合推进

1. `POST /api/interviews/{session_id}/turn` 注入 candidate 消息。  
2. `orchestrator_node` 评估 `should_transition` + 更新 `topics_covered`。  
3. 若需流转：`stage_transition_node` 生成阶段摘要与评分，推进 `current_stage`。  
4. 若结束：`final_summary_node` 生成最终评估。  
5. 若未结束：`interviewer_node` 生成下一问并附带 question_meta。  

### 3.3 求助侧通道

1. `POST /api/interviews/{session_id}/help` 调用 `run_help_request`。  
2. 输出写入 `last_help_response`，不进入面试官上下文链路。  

### 3.4 历史与回放

1. `GET /api/sessions/{resume_name}/history` 返回历史场次列表。  
2. `GET /api/sessions/{session_id}/replay` 返回会话元信息 + 消息序列 + 阶段评分。  

## 4. 状态机与规则

### 4.1 阶段序

固定阶段序：`stage_a -> stage_b -> stage_c -> finished`（`StageEnum` + `STAGE_ORDER`）。

### 4.2 流转硬约束（代码真相）

在 `orchestrator_node` 中执行：

1. 最低轮次：Stage A/C >= 3，Stage B >= 5。  
2. 最高轮次：任一阶段 >= 10 强制流转。  
3. 中间区间：由调度模型返回 `should_transition`，再受上述硬约束裁剪。  

### 4.3 评分边界

`StageEvaluation` 四维评分范围均为 1-10。  
最终 `overall_rating` 范围为 0-10。

## 5. 数据与存储

SQLite 表（`src/db/schema.sql`）：

1. `sessions`：会话元数据与最终评分。  
2. `examined_topics`：跨场次已考察主题。  
3. `stage_evaluations`：阶段评分明细。  
4. `conversation_log`：逐轮消息日志。  

跨场次防重复以 `resume_name` 维度聚合历史 `topic`。

## 6. 配置真相来源（Source of Truth）

以下文件作为配置真相来源：

1. `.env.example`：环境变量键名与示例值。  
2. `src/llm/config.py`：agent 默认模型行为参数与可选模型路由。  

配置优先逻辑：

1. 若请求显式给出 `interviewer_model` / `helper_model`，走 `MODEL_REGISTRY` 路由。  
2. 否则走 `AGENT_MODEL_CONFIGS` 默认配置。  
3. API Key 从对应 `api_key_env` 读取；缺失时模型可能不可用或调用失败。  

## 7. 非目标与约束

1. 本文不替代 PRD；仅作为实现和维护阶段的工程真相快照。  
2. 本文不记录逐文件目录树，避免与 README 重复漂移。  
3. 发生架构级取舍变化时，必须新增 ADR，而不是仅改本文。  
