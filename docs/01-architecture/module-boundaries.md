# 模块边界

## notebook

唯一正式写入口：

- 实验会话
- 笔迹事件
- 文件资产
- 版本
- ENX
- 审计

## experiment

- Experiment 聚合
- 字段、步骤、观察
- 状态机
- 版本比较

## realtime

- 增量事件
- 当前状态
- 字段提取触发
- 实时状态 Patch

## document_parser

- PDF 渲染
- OCR / 公式 / 草图解析
- 正式字段
- 实时与正式对账

## knowledge

- 论文、SOP 和实验检索
- 引用定位
- Embedding
- pgvector Repository

## agent

- Model Adapter
- 工具调用
- Suggestion
- 结构化校验

## review

- Agent 预审
- 风险等级
- 主管审核
- 知识升级

## export

- ENX 导入导出
- 完整性报告
- 迁移

## infrastructure

- PostgreSQL
- ObjectStorage
- Job / Outbox
- Adapter 实现
- 日志、指标和追踪

模块之间通过领域接口交互，不得直接访问其他模块的数据库表实现。
