# ADR-0006：PostgreSQL + pgvector 作为第一阶段检索底座

状态：Accepted

## 决策

PostgreSQL 保存主数据和文献元数据，pgvector 保存第一阶段向量索引。业务通过 Repository 接口访问。

## 原因

- 一套数据库便于备份和维护；
- 实验版本、权限、引用和向量可保持一致；
- 原型规模不需要独立向量数据库；
- 后续可替换为 Qdrant 或 Milvus。

## 限制

向量索引仍是派生数据，必须可重建。
