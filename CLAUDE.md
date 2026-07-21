# Claude Code 工作说明

先读取 `AGENTS.md`，其优先级高于本文件。

## 当前工程阶段

技术架构已冻结。你可以建立工程基线和契约测试，但不得自行重新选择客户端技术栈、后端形态、数据库、向量库或部署平台。

## 客户端事实

Butterfly 使用 Dart + Flutter。客户端是独立仓库。本平台仓库只保存接口契约、生成客户端所需的 OpenAPI / Schema，以及客户端集成说明。

## 后端事实

第一阶段使用 Python 模块化单体：

```text
src/platform/
├── api/
├── modules/
│   ├── notebook/
│   ├── experiment/
│   ├── realtime/
│   ├── document_parser/
│   ├── knowledge/
│   ├── agent/
│   ├── review/
│   └── export/
├── infrastructure/
│   ├── database/
│   ├── object_storage/
│   ├── jobs/
│   ├── model_adapters/
│   ├── ocr_adapters/
│   ├── embedding_adapters/
│   └── observability/
└── main.py
```

API 与 Worker 共用代码，但为独立进程。

## 模型注意事项

项目可能使用 MiniMax、DeepSeek、Claude、中国大陆合规模型或私有模型。不要假设模型具有 Claude 专属能力。不得让业务模块直接依赖供应商 SDK。

## 开始任务前

- 说明目标和非目标；
- 列出修改文件；
- 检查 Schema、OpenAPI 和 ADR；
- 未决领域问题写入 `HUMAN_DECISIONS.md`；
- 不要一次实现整个系统。
