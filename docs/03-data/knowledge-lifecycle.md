# 知识生命周期

状态：

1. `RAW_SOURCE`
2. `MACHINE_PARSED`
3. `NEEDS_CORRECTION`
4. `PENDING_REVIEW`
5. `APPROVED_EXPERIMENT_FACT`
6. `VALIDATED_EXPERIENCE`
7. `FORMAL_RULE`
8. `REJECTED`
9. `SUPERSEDED`

升级原则：

- 论文抽取默认是文献知识，不是内部实验事实。
- 一次实验成功不能自动成为推荐方案。
- Agent 总结不能自动成为正式规则。
- 所有升级必须保留审批人、时间、依据和被替代版本。
