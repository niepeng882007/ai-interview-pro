# ADR 001: 手动节点编排优先于统一 graph.invoke

- Status: Accepted
- Date: 2026-04-06
- Deciders: 项目维护者

## Context

系统是多阶段面试流程（初始化、回合推进、阶段流转、最终总结、求助侧通道）。  
如果将流程封装为单次统一图调用，容易在会话轮次推进中引入以下问题：

1. 初始化节点被重复触发，导致状态重置风险。  
2. 条件路由与阶段推进耦合，调试定位成本高。  
3. 求助侧通道与主链路隔离边界不清晰。  

当前代码在 `src/graph/builder.py` 中采用显式顺序编排：

1. `initialize_interview(...)`  
2. `run_interview_turn(...)`  
3. `run_help_request(...)`  

## Decision

采用手动节点编排作为默认模式，不使用“统一入口自动跑完整图”的模式。

具体要求：

1. 回合推进必须显式执行 `candidate -> orchestrator -> transition? -> interviewer`。  
2. 求助请求必须走独立函数 `run_help_request`，与回合推进解耦。  
3. 阶段结束仅在 `interview_finished` 为真后触发 `final_summary_node`。  

## Alternatives Considered

1. 统一 `graph.invoke(state)` 驱动全流程。  
缺点：入口/终止条件不直观，回归风险高。

2. API 层直接串联 Agent，去掉 builder。  
缺点：API 层业务膨胀，复用与测试变差。

## Consequences

### Positive

1. 控制流可读性高，便于定位阶段流转异常。  
2. 会话状态更新点明确，便于持久化与回放一致性。  
3. 求助侧通道可独立演进。  

### Negative

1. 需要手动维护调用顺序，新增节点时易遗漏。  
2. 与图式声明编排相比，抽象层次较低。  

## Migration / Rollback Plan

1. 若未来切换为统一图调用，需先提供等价回归测试（初始化、流转、求助隔离、最终总结）。  
2. 在通过回归前不得替换 `builder` 的显式控制流。  

## References

1. `src/graph/builder.py`
2. `src/graph/routing.py`
3. `src/agents/orchestrator.py`
