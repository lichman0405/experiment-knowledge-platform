# 待人工决策清单

状态取值：`OPEN`、`DECIDED`、`DEFERRED`。

| ID | 状态 | 决策主题 | 最终或候选方案 | 决策人 | 截止阶段 |
|---|---|---|---|---|---|
| HD-001 | OPEN | Butterfly 许可证与商业分发方式 | 客户端开源 / 商业许可 / 后期重写 | 产品负责人 + 法务 | 客户端正式分发前 |
| HD-002 | OPEN | 首个 Android 目标设备 | 指定三星平板 / 通用 Android 平板 | 产品负责人 | 客户端原型前 |
| HD-003 | OPEN | MiniMax 实际 API、模型版本和客户网关 | 官方 API / 客户网关 | 技术负责人 | 真实模型联调前 |
| HD-004 | DECIDED | 第一版向量检索 | PostgreSQL + pgvector，通过 Repository 隔离 | 架构负责人 | 已决定 |
| HD-005 | OPEN | 主管审核角色与代理审批权限 | 实验室主管 / 项目负责人 / 委托审核人 | 客户方 | 审核模块前 |
| HD-006 | OPEN | A3 确定性安全规则初始来源 | SOP / 设备规则 / 人工配置 | 实验室主管 | 试用前 |
| HD-007 | OPEN | 真实初始论文集和版权方式 | 客户提供 PDF / 开放获取论文 | 客户方 + 法务 | 文献正式入库前 |
| HD-008 | OPEN | 生产部署方式 | 客户本地 / 私有云 / SaaS | 商务 + 技术 | 生产设计前 |
| HD-009 | OPEN | 原始逐笔压力、倾角和时间戳保留策略 | 全量 / 降采样 | 产品 + 算法 | 客户端数据模型冻结前 |
| HD-010 | OPEN | 实验数据保留周期和删除策略 | 永久 / 按项目 / 客户配置 | 客户方 | 生产设计前 |
| HD-011 | DECIDED | 后端技术栈 | Python 3.12、FastAPI、Pydantic v2、SQLAlchemy 2、Alembic | 架构负责人 | 已决定 |
| HD-012 | DECIDED | 后端形态 | 模块化单体 + 独立 Worker | 架构负责人 | 已决定 |
| HD-013 | DECIDED | OCR 架构 | OcrAdapter；先 Mock，后 PaddleOCR-VL 等 | 技术负责人 | 已决定 |
| HD-014 | DECIDED | 实时事件分层 | 传输 DTO 与 canonical domain event 分离 | 架构负责人 | 已决定 |
| HD-015 | DECIDED | Mock Adapter | 确定性 fixture / rule-driven，不使用另一个 LLM | 技术负责人 | 已决定 |
| HD-016 | DECIDED | 客户端技术栈 | Butterfly 薄 Fork，Dart + Flutter，独立仓库 | 架构负责人 | 已决定 |
| HD-017 | DECIDED | 文件存储抽象 | S3 兼容 ObjectStorage 接口 | 架构负责人 | 已决定 |
| HD-018 | DECIDED | 第一阶段部署 | Docker Compose，不引入 Kubernetes | 架构负责人 | 已决定 |
| HD-019 | DECIDED | Python 包名与 stdlib `platform` 冲突 | import 包名 `ekp`，distribution name `experiment-knowledge-platform` | 架构负责人 | 工程基线 |
| HD-020 | OPEN | 是否使用 PostgreSQL trigger 强化 `experiment_versions` 不可变性 | 保持应用层 append-only guard / 增加数据库 trigger 与受限写角色 | 架构负责人 + 数据负责人 | 进入生产前 |
| HD-021 | OPEN | 资产提交与孤儿对象治理 | 当前写入后补偿 + 结构化告警 / 临时对象→final object 两阶段提交 | 架构负责人 + 运维负责人 | Phase 1B |
