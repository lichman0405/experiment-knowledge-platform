# 部署拓扑

## 第一阶段 Docker Compose

- `platform-api`
- `platform-worker`
- `postgres`
- `object-storage`
- `redis`（可选）
- `ocr-vlm-runtime`（按部署方式可选）
- `reverse-proxy`

API 与 Worker 使用同一个代码镜像，通过不同命令启动。

## 不在第一阶段引入

- Kubernetes
- Kafka
- RabbitMQ
- 服务网格
- 六个独立业务服务
- 独立向量数据库
- 独立图数据库

## 私有部署原则

- 实验数据保存在客户批准的环境。
- 模型通过客户批准的网关。
- 数据库和对象存储不直接暴露给客户端。
- 所有推理记录模型供应商、版本和 endpoint profile。
- 原始资产与审计记录有独立备份。
