# 总体架构

## 运行结构

```text
Butterfly 薄 Fork 客户端
        │
        │ REST / WebSocket
        ▼
Python 模块化单体 API
        │
        ├── Notebook
        ├── Experiment
        ├── Realtime
        ├── Document Parser
        ├── Knowledge
        ├── Agent
        ├── Review
        └── Export
        │
        ├── PostgreSQL + pgvector
        ├── S3 兼容对象存储
        ├── 可选 Redis
        └── Job / Outbox
                ▼
         同代码库 Worker
                ├── OCR
                ├── PDF
                ├── Embedding
                └── Agent 预审
```

## 双通道

### 实时工作通道

客户端 → Notebook API → 实时状态 → 轻量规则 → 检索 → Agent → 提示侧边栏。

### 正式归档通道

客户端 / PDF → Notebook API → Worker → 正式解析 → Experiment 版本 → 预审 → 主管审核 → 可信知识。

## 主数据

- PostgreSQL 保存正式业务数据、版本、审核和审计。
- 对象存储保存不可变原始资产和 ENX。
- pgvector 保存可重建向量索引。
- 任何派生内容必须追溯到原始资产或已审核事实。

## 模型无关

业务层只依赖 Adapter 契约，不依赖 Claude、MiniMax 或其他供应商。

## 演进原则

只有出现独立扩缩容、独立团队、明确性能瓶颈或安全隔离要求时，才从模块化单体拆分服务。
