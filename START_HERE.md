# 从这里开始

版本：0.2.0  
状态：技术架构已冻结，允许进入工程基线阶段。

本目录是一套供人工与 Coding Agent 共同使用的规格包，目标是实现：

> 面向材料合成、吸附实验和传感器测试的 Android 手写实验记录、实时提示、正式解析、知识存储、Agent 预审和主管审核闭环。

## 0.2 已冻结的技术架构

- Android 客户端：Butterfly 薄 Fork，Dart + Flutter，独立仓库。
- 后端：Python 3.12、FastAPI、Pydantic v2、SQLAlchemy 2、Alembic。
- 后端形态：模块化单体，不拆成六个业务微服务。
- 异步任务：同一代码库的独立 Worker。
- 主数据库：PostgreSQL。
- 向量检索：第一阶段 PostgreSQL + pgvector，通过 Repository 接口隔离。
- 文件：S3 兼容 ObjectStorage 接口。
- AI：Model、OCR、Embedding Adapter，不绑定 Claude SDK。
- 部署：Docker Compose 优先，不在 v0.1 垂直切片中引入 Kubernetes。
- 治理：确定性规则、Agent 建议和人工审批分离。
- 数据迁移：OpenAPI、JSON Schema 和 ENX。

详细内容见：

- `docs/01-architecture/technology-stack.md`
- `docs/01-architecture/repository-strategy.md`
- `docs/01-architecture/architecture-overview.md`
- `docs/01-architecture/adr/`

## 推荐阅读顺序

1. `AGENTS.md`
2. `docs/00-product/product-brief.md`
3. `docs/01-architecture/technology-stack.md`
4. `docs/01-architecture/architecture-overview.md`
5. `docs/07-delivery/vertical-slice-v0.1.md`
6. `HUMAN_DECISIONS.md`
7. `prompts/05-bootstrap-v0.2.md`

## 第一阶段仍只实现一条垂直切片

用户在 Android 平板记录一页材料合成实验，系统识别反应温度，检索三篇测试论文，生成带证据的 A1 非阻断提示。实验完成后，系统解析完整 PDF、生成 Experiment JSON 和 ENX，经 Agent 预审与主管确认后进入可信知识库。
