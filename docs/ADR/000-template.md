# ADR 模板与命名规范

## 命名规范（固定）

1. 文件名必须为：`NNN-short-title.md`。  
2. `NNN` 为三位递增数字（`000`, `001`, `002`, ...）。  
3. `short-title` 使用小写短横线（kebab-case）。  
4. 不允许重用编号；废弃 ADR 也要保留文件并更新状态。  

---

# ADR NNN: <简短标题>

- Status: Proposed | Accepted | Superseded | Deprecated
- Date: YYYY-MM-DD
- Deciders: <姓名/角色>
- Supersedes: <可选，旧 ADR 编号>
- Superseded by: <可选，新 ADR 编号>

## Context

描述当前背景、约束、触发问题和必须做出的决策点。  
建议附上与代码/文档的关联链接（路径即可）。

## Decision

明确写出最终决定，避免模糊词。  
如果包含多个子决策，按编号列出。

## Alternatives Considered

1. 方案 A：优点 / 缺点 / 放弃原因。  
2. 方案 B：优点 / 缺点 / 放弃原因。  

## Consequences

### Positive

1. 预期收益。  
2. 对开发效率/稳定性的帮助。  

### Negative

1. 新增复杂度或维护成本。  
2. 潜在风险和限制。  

## Migration / Rollback Plan

1. 如何落地该决策。  
2. 触发回滚的条件。  
3. 回滚步骤。  

## References

1. 相关代码路径。  
2. 相关 PR / Issue / 设计文档链接。  
