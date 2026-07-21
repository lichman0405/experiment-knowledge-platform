# 技术栈冻结说明

## 客户端

- 上游：Butterfly
- 语言：Dart
- 框架：Flutter
- 形态：薄 Fork
- 仓库：独立 `experiment-notebook-client`

新增能力应尽量位于独立 feature：

- experiment session
- realtime sync
- suggestion sidebar
- export
- authentication

尽量不修改：

- 画布核心
- 渲染引擎
- 撤销重做
- 笔刷核心
- 通用文件系统

## 平台后端

- Python 3.12
- FastAPI
- Pydantic v2
- SQLAlchemy 2
- Alembic
- PostgreSQL driver 使用异步接口
- pytest
- Ruff
- mypy 或 pyright
- pre-commit

## 后端形态

模块化单体：

```text
src/platform/
├── api/
├── modules/
├── infrastructure/
└── main.py
```

API 和 Worker 使用同一代码库和镜像，但不同启动入口。

## 数据

- PostgreSQL：主数据、审核、审计、任务和论文元数据
- pgvector：第一阶段向量检索
- S3 兼容对象存储：PDF、页面图、草图、笔迹、仪器数据和 ENX
- Redis：可选缓存、通知和 WebSocket 扩展，不是主数据

## AI

- `ModelAdapter`
- `OcrAdapter`
- `EmbeddingAdapter`

禁止业务模块直接依赖供应商 SDK。

## 部署

第一阶段：

- Docker Compose
- platform-api
- platform-worker
- PostgreSQL + pgvector
- S3-compatible storage
- 可选 Redis
- 可选独立 OCR/VLM 推理进程
- reverse proxy

暂不采用：

- Kubernetes
- Kafka
- 服务网格
- 六个业务微服务
- 独立知识图谱数据库
- 独立向量数据库
