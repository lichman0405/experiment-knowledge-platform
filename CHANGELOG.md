# Changelog

## 0.2.0

- 修正 Butterfly 技术栈：Dart + Flutter。
- 冻结客户端薄 Fork 和双仓库策略。
- 冻结 Python 模块化单体 + 独立 Worker。
- 冻结 PostgreSQL + pgvector。
- 冻结 S3 兼容 ObjectStorage 抽象。
- 冻结 Model、OCR、Embedding Adapter。
- 明确 Claude Code 只作为开发工具。
- 明确 Docker Compose 优先，暂不引入 Kubernetes、Kafka 和服务网格。
- 更新人工决策状态。
- 增加从 v0.1 升级说明和 v0.2 工程启动提示。
- **工程基线**：建立 Python 工程骨架、模块目录、Adapter/Repository 协议、`/health` `/ready` 端点、契约测试和 CI。
- **Phase 1A 接管稳定化**：补齐项目级授权、默认拒绝未认证、API 事务提交、actor/operation 级幂等隔离、Notebook session 绑定、事件重放校验、对象键防穿越、版本 append-only guard、资产补偿告警与真实 PostgreSQL/Alembic 集成测试。
- **Phase 1A 冻结候选**：128 项 contract + unit 测试本地通过；Ruff/Pyright 零错误；CI 升级为 PostgreSQL 17.10 + pgvector 0.8.5 integration job（Alembic upgrade → downgrade → upgrade → check → pytest，37 项通过）；.gitignore 补充 data/storage/。正式冻结条件：PG17 GitHub Actions CI 全部通过 + Codex review + merge。最终验收修复：强制 write context 校验（idempotency_key + trace_id 不可为空）、授权先于幂等重放检查。已知治理债务 HD-020（PostgreSQL trigger）、HD-021（资产两阶段提交）、真实认证、service 角色最小权限、MinIO/S3 集成继续列为非阻断债务或后续范围。

## 0.1.0

- 建立产品、架构、数据、API、Agent、质量和交付规格。
