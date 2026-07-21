# 实现 Notebook Data Service 基线

在确认计划后，实现 Notebook Data Service 的最小基线：

- FastAPI；
- PostgreSQL；
- Alembic；
- MinIO；
- Experiment 创建和读取；
- 幂等笔迹事件接收；
- 资产上传与 SHA-256；
- 审计事件；
- ENX 导出骨架；
- OpenAPI 和 Schema 契约测试；
- Docker Compose。

必须遵守 `AGENTS.md`。不得实现 Agent、OCR 或 Android 客户端。完成后报告测试结果、数据库迁移和未实现项。
