# 仓库与版本策略

## 推荐双仓库

### experiment-knowledge-platform

包含：

- 后端平台
- Worker
- OpenAPI
- JSON Schema
- ENX
- 数据迁移
- 部署
- 文档
- 测试

### experiment-notebook-client

包含：

- Butterfly Fork
- 客户端 feature
- 生成的 Dart API Client
- Android 构建与发布
- 上游同步记录

## 为什么不放一个仓库

- Butterfly 有独立的上游历史和许可证。
- Flutter 与 Python 的 CI、依赖和发布周期不同。
- 客户端上游升级需要保持清晰的 Git 历史。
- 后端可以独立私有部署和版本升级。
- 客户端和平台通过版本化契约通信。

## 契约来源

平台仓库是 OpenAPI 和 JSON Schema 的唯一来源。发布平台版本时，生成：

- OpenAPI artifact
- JSON Schema artifact
- Dart API Client
- 契约版本说明

客户端不得手工复制和修改字段定义。
