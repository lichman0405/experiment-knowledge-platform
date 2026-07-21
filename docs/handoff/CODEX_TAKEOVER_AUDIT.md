# Phase 1A Codex 接管审计与稳定化报告

日期：2026-07-21  
审计对象：Experiment Knowledge Platform 0.2.0 工作树  
基线提交：`cc8c68c docs: freeze v0.2 technical architecture`  
执行范围：Phase 1A Takeover Audit & Stabilization

## 1. 结论

Phase 1A 的四个最小 Notebook API、主数据模型、对象存储抽象和契约测试骨架真实存在，但交接前的实现不能验收。审计确认授权修复只完成了一部分，并发现 API 写事务不提交、集成测试绕过 Alembic、Alembic 在线模式缺少可用驱动配置、幂等响应可跨 actor 复用、事件重放未核对内容、session 可跨实验复用，以及本地对象存储可接受绝对路径等问题。

上述 Phase 1A 阻断问题已在当前工作树中修复，并在真实 PostgreSQL 16.14 + pgvector 0.8.2 上完成 Alembic `upgrade → downgrade → upgrade`、迁移漂移检查和 30 项集成测试。契约与单元测试 99 项通过，Ruff、格式和 Pyright 通过。

技术上可以提交本报告供人工验收；在人工确认前不得进入下一阶段。即使人工验收通过，当前系统仍不是生产就绪状态：真实认证适配器、数据库级版本不可变、持久化孤儿对象 reconciliation、统一错误信封和生产 CORS 仍需后续完成。

## 2. 仓库状态

接管时：

- 分支：`master`；
- HEAD：`cc8c68c`；
- 12 个已跟踪文件有未提交修改；
- Python 工程、Alembic、Docker Compose、CI、绝大多数测试和全部 `src/` 均为未跟踪文件；
- 没有可用于区分“Phase 1A 完成版”和“报告后安全修复”的提交边界；
- 当前实现无法仅靠 Git 历史复现，必须把整个工作树作为接管输入。

审计没有恢复、覆盖或删除交接前已有修改。由于大量实现仍未跟踪，普通 `git diff` 不会显示这些文件的内容；提交前必须整体审阅并明确纳入版本控制。

## 3. 已核实的交接实现

下列内容在代码中真实存在：

- 顶级包名为 `ekp`，后端保持 Python 模块化单体；
- API 与 Worker 使用同一代码库、不同入口；
- PostgreSQL SQLAlchemy 模型与 Alembic 初始迁移；
- 四个 Notebook 端点：创建实验、读取实验、追加笔迹、上传资产；
- `CurrentActor` 依赖已出现在四个路由签名中；
- Stroke REST DTO 与 canonical 数据库事件分层；
- `InMemoryObjectStorage` 与 `LocalFilesystemObjectStorage`；
- Experiment、version、provenance、outbox 和 idempotency 的创建逻辑；
- OpenAPI/JSON Schema 0.2.0 契约；
- 交接前声称的 78 项契约与单元测试可复现通过。

## 4. 报告与代码的差异

| 交接报告或原测试声称 | 审计结果 |
|---|---|
| 授权问题已开始修复 | 读取、笔迹和资产路由已注入 actor，但 `project_id` 仍可伪造，服务读取允许省略 actor，默认 actor 是全权 `system/service`。 |
| 写入在事务中完成 | Service 会 `flush`，但 API session dependency 不 `begin/commit`；成功响应后数据会在 session 关闭时回滚。 |
| PostgreSQL 集成测试已编写 | 原 fixture 使用 `Base.metadata.create_all/drop_all`，绕过 Alembic；测试直接调用 service，不验证 HTTP 提交。 |
| Alembic 可用 | 只验证过离线 SQL；在线 URL 使用同步 `postgresql://`，项目却未声明同步驱动，并硬编码开发库。 |
| 旧版本不可修改 | 原测试只读取两次，没有尝试 update；服务层没有 update API，但 ORM 对象仍可被修改。 |
| 资产覆盖测试 | object key 含随机 asset UUID，同名文件不会构造同键覆盖；原测试断言与实现不一致。 |
| 8 张主表 | 稳定化前确为 8 张；为确定性绑定 `session_id → experiment_id`，现增加 `notebook_sessions`，共 9 张业务表。 |
| Router 可能有连续两个 return | 当前接管代码中未发现连续 return；已增加静态回归测试防止再次出现。 |

## 5. 安全问题与修复

### 5.1 身份和项目授权

已修复：

- 默认 `get_current_actor` 改为 401 deny-by-default，不再把未认证请求当成 `system/service`；
- `CurrentActor` 增加 `project_ids` 授权范围；
- 个人实验仅创建者、项目实验按项目成员访问；
- `admin` 和 `service` 角色可全局访问；
- 创建到未授权 `project_id` 返回 403；
- 对不可访问的既有实验统一返回 404，避免资源枚举；
- GET、stroke-events 和 assets 使用同一授权加载函数；
- HTTP 集成测试确认跨项目读取、追加笔迹和上传资产均为 404。

注意：Phase 1A 仍没有真实认证协议或项目成员数据库。生产认证层必须从已验证 token/session 构造 `CurrentActor`，客户端不能自行提交 roles/project_ids。

### 5.2 客户端身份伪造

- 所有客户端请求模型使用 `extra="forbid"`；
- `CreateExperimentRequest` 拒绝 `created_by` 等未声明字段；
- OpenAPI 明确 `additionalProperties: false`；
- Review 请求契约继续排除 `reviewer_id`、`reviewer_role` 和 `reviewed_at`；审核业务尚未实现。

### 5.3 幂等隔离

- `idempotency_records` 主键改为 `(actor_id, operation, idempotency_key)`；
- 不同 actor 可安全复用相同 key，不会收到他人的响应；
- stroke request hash 加入 path 中的 `experiment_id`，避免同一 actor 在不同实验间错误重放响应；
- 相同作用域、相同 key、不同 request hash 继续返回冲突。

### 5.4 笔迹事件和 session

- 增加 `notebook_sessions`，以主键确定性绑定一个 session 到一个 experiment；
- `stroke_events` 使用组合外键引用该绑定；
- 相同 `event_id` 只有 canonical 内容完全一致才视为幂等重放；
- 相同 event ID 但内容不同、相同 sequence 但 event 不同、session 跨实验复用均返回 409；
- 数据库增加 `sequence_no >= 0` 检查约束。

### 5.5 对象键和资产失败

- Local filesystem adapter 拒绝空键、绝对路径、Windows drive、反斜杠和 `.`/`..` 路径段；
- 上传文件名拒绝 `/`、`\\`、NUL、`.` 和 `..`；
- object key 始终由服务端按 `experiments/{experiment_id}/assets/{asset_id}/{filename}` 生成；
- 同名上传生成不同 asset namespace，不覆盖旧资产；
- 数据库 flush 失败时删除已上传对象；
- 删除补偿也失败时抛出 `OrphanedObjectError`，记录包含 object key 和 experiment ID 的结构化错误日志，并返回通用 500，避免向客户端暴露内部 key。

限制：补偿失败目前只有机器可识别异常与结构化日志，没有独立持久化 reconciliation 记录。HD-021 必须在 Phase 1B 决定两阶段提交或持久化 cleanup job；在此之前运维必须告警并人工核对孤儿对象。

### 5.6 版本不可变

- 没有公开 update/delete ExperimentVersion API；
- SQLAlchemy `before_update` / `before_delete` guard 阻止 ORM 路径原地修改或删除；
- 集成测试实际修改版本并确认 flush 被拒绝。

限制：拥有原始 SQL 权限的主体仍可绕过应用 guard。是否增加数据库 trigger/受限写角色属于 HD-020，未由 Codex 擅自决定。

## 6. 事务验证

已验证：

- API session dependency 在成功请求结束时提交，在异常时回滚；
- 真实 HTTP `POST /api/v1/experiments` 返回 201 后，可从新事务读到数据；
- Experiment、version、provenance、outbox 和 idempotency 在同一数据库事务；
- 强制异常后，experiment、provenance 和 outbox 计数均为 0；
- stroke event 精确重放幂等；
- sequence、event content 和 cross-experiment session 冲突被拒绝；
- outbox 与业务数据原子回滚。

未在 Phase 1A 实现：outbox 发布 worker、孤儿对象 reconciliation worker、ENX 恢复闭环；这些属于推荐的 Phase 1B。

## 7. PostgreSQL、pgvector 与 Alembic 实测

临时隔离运行时：

- PostgreSQL：16.14，Visual C++ 64-bit build；
- pgvector：0.8.2；
- 地址：`127.0.0.1:55432`；
- 数据库：`ekp_test`；
- Python：3.12.13；
- 安装来源：官方 Micromamba 引导 + conda-forge PostgreSQL/pgvector 包；
- 项目 Compose 仍以 `pgvector/pgvector:pg17` 为目标，本次 PG16 验证不改变冻结架构或部署定义。

验证完成后已停止数据库进程并删除 `C:\tmp\ekp-pg-audit-20260721` 临时运行时；该目录不包含项目源文件或需要保留的业务数据。

Alembic 修复：

- 在线迁移改用项目已声明的 asyncpg；
- 支持 `DATABASE_URL` 指向显式测试数据库；
- integration fixture 不再调用 `metadata.create_all`；
- fixture 要求数据库已经处于 Alembic revision `001`；
- 移除与 UUID 主键重复的 `event_id` unique constraint，解决反射漂移。

实测结果：

```text
alembic upgrade head       PASS (revision 001)
alembic downgrade base     PASS (业务表 0)
alembic upgrade head       PASS (revision 001)
alembic check              PASS (No new upgrade operations detected)
```

迁移影响：`001_initial_schema.py` 仍是未提交、未发布的初始迁移，因此本次直接修正该迁移。若任何外部环境已经应用交接前版本的 `001`，不能只拉取新文件；必须重建该未验收环境或编写后续迁移，尤其涉及 `notebook_sessions` 和幂等主键变化。

## 8. 最终测试结果

```text
ruff check src tests                                      PASS
ruff format --check src tests                             PASS
pyright --pythonpath .venv/Scripts/python.exe src         PASS (0 errors)
pytest tests/contract tests/unit -v                       PASS (99 passed)
pytest tests/integration -v                               PASS (30 passed)
alembic check                                              PASS
```

总计：129 项测试通过。

非阻断警告：

- FastAPI TestClient 报 Starlette/httpx deprecation warning；
- 当前工作目录的旧 `.pytest_cache` 权限导致 pytest 无法更新缓存；不影响测试执行或结果。

## 9. 剩余技术债与安全影响

进入生产前必须处理：

1. 实现真实 authentication adapter，服务端验证 actor roles/project membership；
2. 决定并实现 HD-020（数据库级版本不可变）；
3. 决定并实现 HD-021（临时对象/final object 或持久化 cleanup job）；
4. 统一 API 错误结构为 `code/message/details/trace_id`；
5. 按部署环境收紧 CORS；
6. 为上传增加大小、类型和资源配额；
7. 在 CI 的目标 `pgvector/pgvector:pg17` 上重复迁移与集成测试；
8. 提交当前大量未跟踪工程文件，建立可审阅的 Git 基线。

可以在 Phase 1B 完成：

- ENX 最小导出、校验、清空后导入和恢复测试；
- Job/Worker 最小执行；
- outbox 发布/消费状态；
- 孤儿对象 reconciliation job（受 HD-021 约束）。

仍禁止开始：真实 OCR、Agent、RAG、论文正式入库、Butterfly 产品化和审核 UI。

## 10. 是否可以进入下一阶段

建议状态：**Phase 1A 技术稳定化通过，等待人工验收报告。**

进入 Phase 1B 的前置条件：

- 人工审阅本报告和当前完整工作树；
- 确认授权语义：个人实验仅 owner、项目实验按 project membership、admin/service 全局访问；
- 接受 PG16 本地验收并要求 CI/Compose 在 PG17 复验；
- 为 HD-020、HD-021 指定决策人和 Phase 1B 截止点；
- 将当前工程基线纳入 Git，避免继续在不可复现的未跟踪状态开发。

在上述人工确认前，不应把接管状态标为最终验收完成。

## 11. 人工必须拍板

本次新增到 `HUMAN_DECISIONS.md`：

- HD-020：是否使用 PostgreSQL trigger/受限写角色强化版本不可变；
- HD-021：资产两阶段提交或持久化 cleanup/reconciliation 方案。

原有未决事项继续有效，包括 Butterfly 许可证、目标 Android 设备、模型网关、主管审核角色、A3 规则来源、论文版权、生产部署、原始笔迹保留和数据删除策略。

## 12. 范围确认

本次没有实现 OCR、Model Runtime、Agent、RAG、向量检索、论文入库、Butterfly 客户端或审核 UI；没有引入 Kubernetes、Kafka、消息队列、服务网格、新数据库或独立向量库。新增的 `notebook_sessions` 是 PostgreSQL 模块化单体内的业务一致性表，不是新基础设施。
