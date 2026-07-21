# 实验知识闭环与实时提示平台：规格启动包

版本：0.2.0  
状态：技术架构冻结，准备建立工程基线。

## 核心能力

- 基于 Butterfly 的 Android 手写客户端二次开发。
- 原始笔迹、PDF、图片和结构化数据可迁移。
- 实时工作通道与正式归档通道并存。
- 文献、历史实验、SOP 和设备规则联合检索。
- 模型无关的 Agent Runtime。
- Agent 预审、风险分级和实验室主管审核。
- 新实验记录持续反哺知识库，但未经审核不得升级为可信知识。

## 冻结技术栈

### 客户端

- Butterfly 薄 Fork
- Dart + Flutter
- 独立仓库
- 只增加实验会话、同步、提示侧边栏、导出和认证模块
- 尽量不修改画布、渲染、撤销重做和笔刷核心

### 平台后端

- Python 3.12
- FastAPI
- Pydantic v2
- SQLAlchemy 2
- Alembic
- 模块化单体
- 同代码库独立 Worker

### 数据与基础设施

- PostgreSQL + pgvector
- S3 兼容对象存储
- Redis 可选，不作为主数据
- Docker Compose 优先
- Kubernetes 暂不引入

### AI

- Model Adapter
- OCR Adapter
- Embedding Adapter
- MiniMax、Claude、国产模型和私有模型均为可替换实现
- Claude Code 仅作为开发工具，不作为生产 Agent Runtime 的必需组件

## 仓库策略

建议维护两个独立 Git 仓库：

1. `experiment-knowledge-platform`
2. `experiment-notebook-client`

本规格包应放入 `experiment-knowledge-platform` 仓库。客户端通过版本化 OpenAPI 和 JSON Schema 生成或更新 Dart API Client。

## 当前成功标准

第一条垂直切片端到端跑通，并验证：

1. 关键字段实时提取；
2. Agent 提示带有效来源；
3. 实时状态与正式解析可以对账；
4. ENX 能完整导出和恢复；
5. 主管审核时间下降；
6. 模型替换不破坏业务契约。
