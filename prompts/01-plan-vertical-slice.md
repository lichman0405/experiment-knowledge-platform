# 规划垂直切片

根据 `docs/07-delivery/vertical-slice-v0.1.md` 制定可执行计划。

要求：

- 按依赖关系拆成 1–2 天可完成的小任务；
- 每个任务写清输入、输出、测试、风险和人工验收；
- 明确 Android、Backend、OCR、RAG、Agent 和审核之间的契约；
- 优先实现 Mock Adapter，再实现 MiniMax Adapter；
- 不实现范围外功能；
- 对任何 Schema 或 API 变更提出 ADR，不要直接修改。
