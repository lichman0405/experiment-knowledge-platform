# ADR-0008：API + Worker + Job / Outbox

状态：Accepted

## 决策

HTTP API 处理同步业务和任务创建。PDF、OCR、Embedding、ENX 和 Agent 预审由同代码库 Worker 执行。任务状态与业务数据保存在 PostgreSQL。

## 原因

- 避免长任务阻塞 HTTP；
- 不需要第一天引入大型消息中间件；
- 任务、审计和业务状态可在同一事务内协调；
- 后续可替换 JobQueue 实现。
