# 测试策略

## 单元测试

- Schema 验证；
- 版本合并；
- 事件幂等；
- 哈希校验；
- 权限状态机；
- Model Adapter 错误映射。

## 契约测试

- OpenAPI；
- Realtime Event；
- MCP 工具；
- ENX；
- Agent Suggestion。

## 集成测试

- PostgreSQL + MinIO；
- PDF 上传到 Experiment 版本；
- 实时状态到 Agent 提示；
- 审核到知识状态；
- 导出、清空、导入、重建。

## 端到端测试

Android 测试客户端记录 → 后端提示 → 完成 PDF → 正式解析 → 审核。

## 故障测试

- 模型超时；
- OCR 服务不可用；
- WebSocket 断线；
- 重复事件；
- 上传中断；
- 向量数据库丢失后重建；
- 导入损坏 ENX。
