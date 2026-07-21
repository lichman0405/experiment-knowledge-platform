# 垂直切片 v0.1

## 技术约束

- 平台后端为 Python 模块化单体。
- API 与 Worker 同代码库。
- PostgreSQL + pgvector。
- S3 兼容 ObjectStorage。
- Model、OCR、Embedding 通过 Adapter。
- 客户端 Butterfly Fork 在独立仓库进行技术 Spike。
- 不引入 Kubernetes、Kafka、独立向量库或六个微服务。

## 用户故事

材料合成新人在 Android 平板记录实验。当写下反应温度时，系统根据三篇测试论文给出带出处的 A1 非阻断提示。实验完成后，系统归档、解析和导出记录，并交由主管审核。

## 端到端范围

1. 客户端技术 Spike 或测试客户端提交笔迹/快照。
2. Notebook API 接收事件。
3. Mock OCR 提取 `reaction_temperature`。
4. 更新当前实验状态。
5. Knowledge Repository 检索三篇 synthetic fixture。
6. Mock Model Adapter 生成 A1 提示。
7. 记录提示和用户响应。
8. 上传完整 PDF。
9. Worker 生成正式 Experiment 版本。
10. 比较实时与正式字段。
11. 导出 ENX。
12. Agent 预审。
13. 主管批准。
14. 进入可信知识状态。

## 非目标

- 完整 Butterfly 产品化；
- A3 阻断；
- 真实高风险化学规则；
- 完整论文批量抽取；
- 吸附和传感器字段；
- 知识图谱；
- 自动 SOP；
- Kubernetes。
