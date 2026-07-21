# v0.2 工程基线任务

请先阅读：

- `AGENTS.md`
- `START_HERE.md`
- `docs/01-architecture/technology-stack.md`
- `docs/01-architecture/repository-strategy.md`
- `docs/01-architecture/architecture-overview.md`
- `docs/07-delivery/vertical-slice-v0.1.md`
- `HUMAN_DECISIONS.md`

本轮只完成工程基线和契约测试，不实现完整业务。

## 必须遵守

- Butterfly 是 Dart + Flutter，且在独立仓库。
- 当前平台仓库不得复制完整 Butterfly 源码。
- 后端是 Python 模块化单体。
- API 与 Worker 同代码库、不同进程入口。
- PostgreSQL + pgvector。
- 文件通过 ObjectStorage 抽象。
- AI 通过 Model/OCR/Embedding Adapter。
- 不引入 Kubernetes、Kafka、RabbitMQ、服务网格或六个微服务。

## 本轮任务

1. 校验 v0.2 规格的一致性。
2. 建立平台仓库 Python 工程骨架。
3. 建立 `platform-api` 和 `platform-worker` 启动入口。
4. 建立模块目录和空接口。
5. 建立 Adapter / Repository Protocol 或 ABC。
6. 建立 `/health` 和 `/ready`。
7. 建立 Schema、OpenAPI、ENX 和 Agent Suggestion 契约测试。
8. 建立静态检查、测试和 CI。
9. 更新实施报告。

## 停止条件

完成工程骨架和测试后停止。不得实现 Experiment CRUD、真实数据库表、真实 OCR、真实模型、真实 RAG、完整客户端或审核 UI。

最终提供：

- 修改文件清单；
- 目录树；
- `git diff --stat`；
- 测试命令与结果；
- 未决问题；
- 范围确认。
