# ADR 002: 求助侧通道隔离与双前端策略

- Status: Accepted
- Date: 2026-04-06
- Deciders: 项目维护者

## Context

系统同时承担“模拟真实面试压力”和“提供即时辅导”两种目标。  
若求助内容暴露给面试官，会破坏面试真实性；若完全取消兼容前端，又会提高迁移风险。

当前实现特征：

1. React 前端（`frontend/`）是主交互路径。  
2. Streamlit（`app.py` + `src/ui/`）作为兼容路径保留。  
3. 求助接口独立为 `POST /api/interviews/{session_id}/help`。  
4. 求助结果写入 `last_help_response`，主回合通过 `/turn` 推进。  

## Decision

1. 保持“求助侧通道隔离”为硬约束：求助内容不进入面试官可见上下文。  
2. 保持“双前端并存”策略：React 为主，Streamlit 仅作兼容与兜底。  
3. 新功能默认先在 React 完整落地，再评估是否同步到 Streamlit。  

## Alternatives Considered

1. 将求助合并进主对话流。  
缺点：破坏评估公平性，面试官行为被污染。

2. 立即移除 Streamlit，仅保留 React。  
缺点：兼容成本转移到用户，历史使用链路中断风险高。

## Consequences

### Positive

1. 面试与辅导边界清晰，场景真实性更强。  
2. 主前端可快速迭代，同时保留兼容兜底。  
3. API 语义更明确（`/turn` vs `/help`）。  

### Negative

1. 双前端长期会增加维护成本。  
2. 若行为差异积累，可能出现主/兼容前端体验不一致。  

## Migration / Rollback Plan

1. 若未来移除 Streamlit，先定义“最小兼容期”和替代路径，再执行下线。  
2. 若求助策略调整，必须先更新 `DOMAIN.md` 与回归用例，确保隔离仍可验证。  

## References

1. `api.py`
2. `src/graph/builder.py`
3. `frontend/`
4. `app.py`
5. `src/ui/`
