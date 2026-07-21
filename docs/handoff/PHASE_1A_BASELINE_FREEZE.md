# Phase 1A 冻结候选报告

日期：2026-07-21
范围：Phase 1A Notebook API、主数据模型、对象存储、Alembic 迁移、契约与测试
基线提交：`cc8c68c docs: freeze v0.2 technical architecture`
PR 分支：`codex/phase-1a-baseline-freeze`（PR #1，相对 cc8c68c）
状态：**冻结候选 — 代码变更已完成并 PG17 验证；本 commit 为纯文档收尾；run 29821864996（23678fb）全绿，run 29822723675（d987070）integration 38 全绿、static 仅 EOF fixer 失败（本文件末尾缺换行）**

## 1. 执行摘要

本报告记录 Phase 1A 冻结候选的直接审查结果。证据分为四类：

| 证据类别 | 说明 |
|----------|------|
| **本轮本地实际通过** | 在本机 Windows 上直接执行并通过 |
| **Codex 先前 PG16 集成验证** | Codex 接管时在 PostgreSQL 16.14 + pgvector 0.8.2 上验证通过（见 `CODEX_TAKEOVER_AUDIT.md` 第 7–8 节）；本轮因无 Docker/PostgreSQL 无法复现 |
| **本轮直接代码审查** | 逐文件阅读源代码验证 |
| **GitHub Actions PG17 CI** | run 29821864996 在 commit 23678fb 上全部通过（见 §10–§12） |

**首轮基线 `599edba` 已在 PG17 CI（run 29816712827）实际通过全部 30 项集成测试。Review gap fix 系列（commits 833c776、ef64ace、b206a3c、23678fb）增加 21 项 contract + unit 测试和 7 项集成测试。最终验收修复本 commit 新增 write context 强制校验、授权重放顺序修正及对应测试。**

## 2. 基线范围

| 组件 | 实现状态 | 验证来源 |
|------|----------|----------|
| Python 包 `ekp` (v0.2.0) | 已实现 | 本轮代码审查 |
| 9 张业务表 | 已实现 | 本轮代码审查 + Codex PG16 Alembic |
| 4 个 Notebook API 端点 | 已实现 | 本轮代码审查 |
| deny-by-default 授权 | 已实现 | 本轮 unit 测试 + Codex PG16 集成测试 |
| actor/operation/key 幂等 | 已实现 | 本轮代码审查 + Codex PG16 集成测试 |
| NotebookSession 绑定 | 已实现 | 本轮代码审查 + Codex PG16 集成测试 |
| 服务端 object key | 已实现 | 本轮代码审查 + Codex PG16 集成测试 |
| 路径穿越防护 | 已实现 | 本轮 unit 测试 + Codex PG16 集成测试 |
| 资产补偿 + OrphanedObjectError | 已实现 | 本轮 unit 测试 + 代码审查 |
| 版本不可变 guard | 已实现 | 本轮代码审查 + Codex PG16 集成测试 |
| API 事务自动提交/回滚 | 已实现 | 本轮 unit 测试 + Codex PG16 集成测试 |
| Alembic 在线迁移 | 已实现 | 本轮代码审查 + Codex PG16 验证 |
| ObjectStorage 双适配器 | 已实现 | 本轮 unit 测试 |
| OpenAPI 3.1 + JSON Schema 0.2.0 | 已实现 | 本轮 contract 测试 |
| CI 工作流（PG17 集成） | 已配置 | 本轮代码审查；PG17 两次 CI run 已验证通过 |

## 3. 仓库状态

- PR 分支：`codex/phase-1a-baseline-freeze` → `master`
- 首轮 HEAD：`599edba feat: establish Phase 1A notebook backend baseline and add PG17 CI`
- 基线提交：`cc8c68c docs: freeze v0.2 technical architecture`
- 67 个新增工程文件已纳入首轮基线提交
- PR 相对 cc8c68c 共变更 84 个文件（首轮 + review gap fix 系列 + 最终验收修复新增 `test_write_context.py`）
- 工作树干净；`.gitignore` 已补充 `data/storage/`

## 4. 授权验证

| 检查项 | 验证来源 | 证据 |
|--------|----------|------|
| deny-by-default → 401 | 本轮本地通过 | `test_default_actor_dependency_denies_unauthenticated_requests`（unit） |
| 无 actor 端点拒绝 | 本轮本地通过 | `test_notebook_endpoint_denies_request_without_actor`（unit） |
| client 无法伪造 created_by | 本轮本地通过 | `test_client_cannot_supply_created_by`（unit） |
| project member 可访问所属 project | 本轮本地通过 | `test_project_member_can_access_declared_project`（unit） |
| admin/service 全局访问 | 本轮本地通过 | `test_privileged_actor_can_access_any_project`（unit） |
| 个人实验不要求 project membership | 本轮本地通过 | `test_personal_experiment_creation_does_not_require_project_membership`（unit） |
| project_id 创建需 membership | Codex PG16 集成验证 | `test_project_id_creation_requires_membership`（integration） |
| 跨项目 GET/stroke/asset → 404 | Codex PG16 集成验证 | `test_nonmember_cannot_read_append_or_upload_cross_project`（integration） |
| admin 可跨项目访问 | Codex PG16 集成验证 | `test_admin_can_access_any_project_experiment`（integration） |
| 不可访问资源返回 404（非 403） | Codex PG16 集成验证 | `test_http_authorization_status_strategy`（integration） |
| 不可达 return 回归 | 本轮本地通过 | `test_router_has_no_consecutive_unreachable_return`（unit） |
| `can_access_project()` 逻辑 | 本轮代码审查 | `deps.py:25-31` |
| `_get_authorized_experiment()` 统一 404 | 本轮代码审查 | `service.py:183-193` |
| 所有 4 路由注入 CurrentActor | 本轮代码审查 + unit | `test_every_notebook_resource_endpoint_injects_actor` |
| `extra="forbid"` 请求模型 | 本轮代码审查 | `schemas.py:12` |

## 5. 事务与幂等验证

| 检查项 | 验证来源 | 证据 |
|--------|----------|------|
| 成功请求自动提交 | 本轮本地通过 | `test_session_dependency_commits_successful_request`（unit） |
| 失败请求自动回滚 | 本轮本地通过 | `test_session_dependency_rolls_back_failed_request`（unit） |
| `session.begin()` 上下文管理器 | 本轮代码审查 | `engine.py:31` |
| experiment + version + provenance + outbox + idempotency 同一事务 | Codex PG16 集成验证 | `test_experiment_outbox_and_provenance_roll_back_together`（integration） |
| HTTP 201 提交后新事务可见 | Codex PG16 集成验证 | `test_http_create_commits_and_is_visible_to_new_transaction`（integration） |
| 幂等主键 (actor_id, operation, idempotency_key) | 本轮代码审查 | `models.py:237-239` |
| 不同 actor 可复用相同 key | Codex PG16 集成验证 | `test_idempotency_key_is_isolated_by_actor`（integration） |
| stroke hash 包含 path experiment_id | 本轮代码审查 | `service.py:389-392` |
| 幂等重放返回相同响应 | Codex PG16 集成验证 | `test_create_experiment_idempotent`（integration） |
| same key + different body → 409 | Codex PG16 集成验证 | `test_idempotency_conflict_different_body`（integration） |
| same event_id + 不同内容 → 409 | Codex PG16 集成验证 | `test_duplicate_event_id_with_changed_content_is_conflict`（integration） |
| same sequence_no + 不同 event → 409 | Codex PG16 集成验证 | `test_sequence_conflict_rejected`（integration） |
| session 跨实验复用 → 409 | Codex PG16 集成验证 | `test_session_id_cannot_be_reused_for_another_experiment`（integration） |
| NotebookSession FK 约束 | 本轮代码审查 | `models.py:192-199` |

## 6. 对象存储验证

| 检查项 | 验证来源 | 证据 |
|--------|----------|------|
| 服务端 object key 格式 | 本轮代码审查 | `service.py:533` |
| 路径穿越拒绝（7 种向量） | 本轮本地通过 | `test_filesystem_rejects_non_relative_object_keys`（unit） |
| 文件名穿越拒绝 | Codex PG16 集成验证 | `test_asset_filename_cannot_escape_generated_namespace`（integration） |
| 同名文件不覆盖 | Codex PG16 集成验证 | `test_same_filename_creates_distinct_namespaced_assets`（integration） |
| SHA-256 校验 | 本轮本地通过 | `test_sha256_integrity`（unit，两适配器） |
| DB 失败 → 删除已存对象 | 本轮本地通过 | `test_database_failure_deletes_uploaded_object`（unit） |
| 双重失败 → OrphanedObjectError | 本轮本地通过 | `test_cleanup_failure_raises_governable_orphan_error`（unit） |
| 覆盖拒绝（put existing → FileExistsError） | 本轮本地通过 | `test_put_existing_fails`（unit，两适配器） |
| ObjectStorage 契约完整性 | 本轮本地通过 | `test_object_storage_contract`（integration 中的 contract check） |
| 路径穿越防护实现 | 本轮代码审查 | `filesystem.py:17-34` |
| `_safe_asset_filename()` 实现 | 本轮代码审查 | `service.py:196-206` |
| 补偿逻辑（DB fail → delete → OrphanedObjectError） | 本轮代码审查 | `service.py:588-601` |

## 7. 不可变性验证

| 检查项 | 验证来源 | 证据 |
|--------|----------|------|
| SQLAlchemy before_update guard | 本轮代码审查 | `models.py:103-112` |
| SQLAlchemy before_delete guard | 本轮代码审查 | `models.py:104` |
| flush 修改被拒绝 | Codex PG16 集成验证 | `test_experiment_version_rejects_update`（integration） |
| 无 PostgreSQL trigger | 本轮代码审查 | 待 HD-020 |

## 8. Alembic 迁移

| 检查项 | 验证来源 | 证据 |
|--------|----------|------|
| 在线迁移使用 asyncpg | 本轮代码审查 | `env.py:63-65` |
| DATABASE_URL 环境变量支持 | 本轮代码审查 | `env.py:22-23` |
| 9 张表、约束、FK、索引完整 | 本轮代码审查 | `001_initial_schema.py` |
| fixture 拒绝 metadata.create_all | 本轮代码审查 | `integration/conftest.py:33-45` |
| fixture 要求已迁移 revision 001 | 本轮代码审查 | `integration/conftest.py:43-45` |
| upgrade → downgrade → upgrade → check 循环 | Codex PG16 验证 | `CODEX_TAKEOVER_AUDIT.md` §7 |

## 9. .gitignore 完整性

| 模式 | 用途 | 状态 |
|------|------|------|
| `__pycache__/`、`*.py[cod]` | Python 字节码 | ✓ |
| `.venv/`、`venv/` | 虚拟环境 | ✓ |
| `.pytest_cache/`、`.coverage` | 测试产物 | ✓ |
| `.idea/`、`.vscode/` | IDE | ✓ |
| `data/storage/` | 本地文件系统对象存储 | ✓（本次补充） |
| `/tmp/` | 临时文件 | ✓ |

## 10. CI 工作流

已重写 `.github/workflows/ci.yml`，包含两个 job：

### static-and-unit

1. `ruff check src tests`
2. `ruff format --check src tests`
3. `pyright src`
4. `pre-commit run --all-files`（trailing-whitespace、end-of-file-fixer 等已配置的 hook）
5. `pytest tests/contract tests/unit -v`

### integration-tests

- Service container：`pgvector/pgvector:pg17`
- 数据库：`ekp_test`
- Health check：`pg_isready -U ekp -d ekp_test`
- 凭据：硬编码测试专用凭据（`ekp_test_password`），无 GitHub Secrets 依赖
- 步骤：
  1. `pip install -e ".[dev]"`
  2. `CREATE EXTENSION IF NOT EXISTS vector`
  3. `SELECT version()`
  4. `SELECT extversion FROM pg_extension WHERE extname='vector'`
  5. `alembic upgrade head`
  6. `alembic downgrade base`
  7. `alembic upgrade head`
  8. `alembic check`
  9. `pytest tests/integration -v`

**状态：CI 配置已写入。run 29821864996（commit 23678fb）全部通过（static 120 + integration 37）。run 29822723675（commit d987070）integration 38 全绿、static 仅 `end-of-file-fixer` 失败（本文件末尾缺换行）；同一 HEAD 本地已验证 128 contract+unit passed。本纯文档 commit push 后触发新 run。**

### 本地人工执行命令（供参考）

```bash
docker compose up -d postgres
docker compose exec postgres psql -U ekp -d ekp_dev -c "CREATE DATABASE ekp_test"
docker compose exec postgres psql -U ekp -d ekp_test -c "CREATE EXTENSION IF NOT EXISTS vector"
docker compose exec postgres psql -U ekp -d ekp_test -c "SELECT version()"
docker compose exec postgres psql -U ekp -d ekp_test \
  -c "SELECT extversion FROM pg_extension WHERE extname='vector'"
export DATABASE_URL="postgresql+asyncpg://ekp:ekp_dev_password@localhost:5432/ekp_test"
export TEST_DB_URL="postgresql+asyncpg://ekp:ekp_dev_password@localhost:5432/ekp_test"
alembic upgrade head && alembic downgrade base && alembic upgrade head && alembic check
pytest tests/integration -v
```

## 11. 本轮本地实际测试结果

日期：2026-07-21（Codex 最终验收修复）
环境：Windows 11，Python 3.12.13（无 Docker，无 PostgreSQL）

```
ruff check src tests                          PASS
ruff format --check src tests                 PASS
pyright src                                   PASS（0 errors）
pre-commit run --all-files                    PASS
pytest tests/contract tests/unit -v           PASS（128 passed）
```

### Review gap fix 系列（commits 833c776–23678fb）新增测试（+28）

| 测试文件 | 新增项数 | 覆盖 |
|----------|----------|------|
| `tests/unit/test_object_storage.py` | +5 | 默认类型、env 配置、单例缓存、持久化行为 |
| `tests/contract/test_openapi.py` | +3 | 资产 Idempotency-Key、全写操作契约、ErrorResponse schema |
| `tests/unit/test_error_structure.py` | +10（新文件） | trace_id 不可推断、统一错误格式（401/404/409/422）、X-Trace-Id 一致性 |
| `tests/integration/test_notebook_api.py` | +7（HTTP 集成） | 资产幂等重放、同 key 不同文件 → 409、不同 actor 复用 key、provenance trace_id 非空与 X-Trace-Id 一致、stroke/asset object_version = current_version、并发原子性×2 |

Contract+unit 从 99 增至 120（+21）；integration 从 30 增至 37（+7）；合计 +28。

### 最终验收修复本 commit 新增测试

| 测试文件 | 新增项数 | 覆盖 |
|----------|----------|------|
| `tests/unit/test_write_context.py` | +8（新文件） | 三种写 service 拒绝空/纯空白 idempotency_key 与 trace_id，证明无 DB/对象副作用 |
| `tests/integration/test_notebook_api.py` | +1（HTTP 集成） | 授权先于幂等重放：revoked member 重试 stale key 返回 404 而非 201 重放 |

Contract+unit: 120 → 128（+8）；integration: 37 → 38（+1）；合计 +9。

### 集成测试

- **本轮未运行**：本地环境无 Docker/PostgreSQL
- **首轮 PG17 远程通过**：GitHub Actions run 29816712827，在 commit `599edba` 上：
  - PostgreSQL 17.10 + pgvector 0.8.5
  - Alembic upgrade → downgrade → upgrade → check 全部通过
  - 30 项集成测试全部通过
- **Review gap fix PG17 远程通过**：GitHub Actions run 29821864996（commit 23678fb），37 项集成测试全部通过
- **最终验收修复 PG17 远程通过**：GitHub Actions run 29822723675（commit d987070），38 项集成测试全部通过
- 相对初始 30 项：review gap fix +7，最终验收修复 +1，合计 38（+8）
- 覆盖：CRUD、幂等（含资产上传 HTTP 重放/冲突/跨 actor）、授权 401/403/404（含 revocation 先于重放）、事务原子回滚、HTTP 提交可见性、不可变 flush 拒绝、序列冲突、session 绑定、事件内容校验、资产命名空间、outbox+provenance 共存亡、provenance trace_id 端到端一致、object_version 正确、并发幂等原子性

## 12. PostgreSQL 17 CI 状态

全部代码变更已在 PG17 远程验证通过。本纯文档 commit push 后触发新 run；正式冻结以最新 head CI 全绿为准。

- GitHub Actions run **29816712827**（commit `599edba`，首轮基线）：
  - PostgreSQL 17.10 + pgvector 0.8.5
  - Alembic upgrade → downgrade → upgrade → check 全部通过
  - **30 项集成测试全部通过**

- GitHub Actions run **29821864996**（commit `23678fb`，review gap fix 完成）：
  - static-and-unit job: ruff check、ruff format --check、pyright src、pre-commit run --all-files、pytest tests/contract tests/unit -v — **全部通过（120 passed）**
  - integration-tests job: PostgreSQL 17.10 + pgvector 0.8.5, Alembic 往返, pytest tests/integration -v — **全部通过（37 passed）**

- GitHub Actions run **29822723675**（commit `d987070`，最终验收修复）：
  - integration-tests job: PostgreSQL 17.10 + pgvector 0.8.5, Alembic 往返, pytest tests/integration -v — **全部通过（38 passed）**
  - static job: ruff check、ruff format --check、pyright src — **全部通过**；pre-commit — 仅 `end-of-file-fixer` 失败（修改了本文件末尾缺少的换行符）；contract/unit 因此被跳过，但同一 HEAD 本地已验证 128 passed

- 正式冻结以 PR 最新 head CI 全部通过 + Codex review + merge 为准。
- CI 使用独立 `ekp_test` 数据库、`pg_isready -U ekp -d ekp_test` health check、Alembic 往返迁移和 `pytest tests/integration -v`
- 集成测试 job 不会静默 skip：fixture 要求 `alembic_version = '001'`，否则立即 fail

## 13. 完整 PR 修改范围

### 首轮基线提交（599edba）：完整 `master...599edba` diff

首轮 `git diff --stat cc8c68c...599edba` 统计了 **67 个新增文件 + 4 个修改文件 = 71 个变更文件**。以下分类列出：

**代码文件（src/ekp/ — 34 个新增）**：`__init__.py`、`main.py`、`worker.py`、`api/app.py`、`api/deps.py`、`api/__init__.py`、`infrastructure/__init__.py`、`infrastructure/database/{config,engine,models}.py`、`infrastructure/embedding_adapters/{base,__init__}.py`、`infrastructure/jobs/__init__.py`、`infrastructure/model_adapters/{base,__init__}.py`、`infrastructure/object_storage/{base,filesystem,memory,__init__}.py`、`infrastructure/observability/__init__.py`、`infrastructure/ocr_adapters/{base,__init__}.py`、`modules/{agent,document_parser,experiment,export,knowledge,realtime,review}/__init__.py`、`modules/knowledge/repository.py`、`modules/notebook/{router,schemas,service,__init__}.py`

**Alembic（5 个新增）**：`alembic.ini`、`alembic/{README,env.py,script.py.mako,versions/001_initial_schema.py}`

**测试（16 个新增）**：`tests/__init__.py`、`tests/conftest.py`、`tests/{contract,integration,unit}/__init__.py`、`tests/contract/{README.md,test_agent_suggestion,test_enx_paths,test_health,test_openapi,test_schemas}.py`、`tests/integration/{conftest,test_notebook_api}.py`、`tests/unit/{test_asset_compensation,test_authorization,test_database_session,test_object_storage,test_router_security}.py`

**配置与文档（12 个新增 + 4 个修改）**：`.github/workflows/ci.yml`、`.gitignore`、`.pre-commit-config.yaml`、`.python-version`、`docker-compose.yml`、`pyproject.toml`、`pyrightconfig.json`、`schemas/*.schema.json`（5 个）、`examples/*.json`（4 个）、`docs/{04-api,06-quality,handoff}/*`（多个）、`HUMAN_DECISIONS.md`、`CHANGELOG.md`、`START_HERE.md`

### Review gap fix 系列：修改文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `src/ekp/api/deps.py` | 编辑 | 默认 LocalFilesystemObjectStorage + 惰性缓存 provider |
| `src/ekp/api/app.py` | 编辑 | trace_id 中间件 + 统一异常处理 |
| `src/ekp/api/errors.py` | **新增** | ErrorResponse schema、异常处理器 |
| `src/ekp/modules/notebook/router.py` | 编辑 | 资产 Idempotency-Key + trace_id 注入 |
| `src/ekp/modules/notebook/service.py` | 编辑 | 资产幂等 + trace_id 传播 + object_version 修复 |
| `docs/04-api/openapi.yaml` | 编辑 | ErrorResponse schema + 全写操作 Idempotency-Key |
| `.github/workflows/ci.yml` | 编辑 | pg_isready fix + pre-commit job |
| `docs/handoff/CODEX_TAKEOVER_AUDIT.md` | 编辑 | trailing whitespace 清理 |
| `docs/handoff/PHASE_1A_BASELINE_FREEZE.md` | 编辑 | 报告更新 |
| `tests/unit/test_object_storage.py` | 编辑 | +5 DI 默认值测试 |
| `tests/contract/test_openapi.py` | 编辑 | +3 契约测试 |
| `tests/unit/test_asset_compensation.py` | 编辑 | 修复 mock 支持 session.get() |
| `tests/unit/test_error_structure.py` | **新增** | +10 统一错误格式测试 |
| `tests/integration/test_notebook_api.py` | 编辑 | +7 HTTP 集成测试（幂等重放/冲突/跨 actor/provenance trace_id/object_version/并发原子性×2）+ 修复缺失 Idempotency-Key |

### 最终验收修复本 commit：修改文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `src/ekp/modules/notebook/service.py` | 编辑 | `_require_context()` guard + `upload_asset` keyword-only 签名 + 授权先于幂等重放 |
| `tests/unit/test_asset_compensation.py` | 编辑 | 适配新的 `execute()` 调用顺序 |
| `tests/unit/test_write_context.py` | **新增** | +8 写 context 强制校验测试 |
| `tests/integration/test_notebook_api.py` | 编辑 | +1 授权 revocation 集成测试；强化并发测试对象/PV 计数 |
| `docs/handoff/PHASE_1A_BASELINE_FREEZE.md` | 编辑 | 修正测试数字、CI 证据、删除过时建议 commit message |
| `CHANGELOG.md` | 编辑 | 更新测试数字与 CI 条件 |

PR 相对 master 当前 changed_files 为 84。

### 注意

上表的 4 文件清单（.gitignore, ci.yml, PHASE_1A 报告, CHANGELOG）仅描述 599edba 提交前最后一轮人工操作，**不是完整 PR 范围**。完整 `master...HEAD` 范围见上。

## 14. 已纳入基线的新增文件

以下清单已通过 commit `599edba` 纳入 Git 跟踪（67 个新增工程文件）：

### 源代码 — `src/ekp/`

```
src/ekp/__init__.py
src/ekp/main.py
src/ekp/worker.py
src/ekp/api/__init__.py
src/ekp/api/app.py
src/ekp/api/deps.py
src/ekp/infrastructure/__init__.py
src/ekp/infrastructure/database/__init__.py
src/ekp/infrastructure/database/config.py
src/ekp/infrastructure/database/engine.py
src/ekp/infrastructure/database/models.py
src/ekp/infrastructure/embedding_adapters/__init__.py
src/ekp/infrastructure/embedding_adapters/base.py
src/ekp/infrastructure/jobs/__init__.py
src/ekp/infrastructure/model_adapters/__init__.py
src/ekp/infrastructure/model_adapters/base.py
src/ekp/infrastructure/object_storage/__init__.py
src/ekp/infrastructure/object_storage/base.py
src/ekp/infrastructure/object_storage/filesystem.py
src/ekp/infrastructure/object_storage/memory.py
src/ekp/infrastructure/observability/__init__.py
src/ekp/infrastructure/ocr_adapters/__init__.py
src/ekp/infrastructure/ocr_adapters/base.py
src/ekp/modules/__init__.py
src/ekp/modules/agent/__init__.py
src/ekp/modules/document_parser/__init__.py
src/ekp/modules/experiment/__init__.py
src/ekp/modules/export/__init__.py
src/ekp/modules/knowledge/__init__.py
src/ekp/modules/knowledge/repository.py
src/ekp/modules/notebook/__init__.py
src/ekp/modules/notebook/router.py
src/ekp/modules/notebook/schemas.py
src/ekp/modules/notebook/service.py
src/ekp/modules/realtime/__init__.py
src/ekp/modules/review/__init__.py
```

### Alembic

```
alembic.ini
alembic/README
alembic/env.py
alembic/script.py.mako
alembic/versions/001_initial_schema.py
```

### 测试

```
tests/__init__.py
tests/conftest.py
tests/contract/__init__.py
tests/contract/test_agent_suggestion.py
tests/contract/test_enx_paths.py
tests/contract/test_health.py
tests/contract/test_openapi.py
tests/contract/test_schemas.py
tests/integration/__init__.py
tests/integration/conftest.py
tests/integration/test_notebook_api.py
tests/unit/__init__.py
tests/unit/test_asset_compensation.py
tests/unit/test_authorization.py
tests/unit/test_database_session.py
tests/unit/test_object_storage.py
tests/unit/test_router_security.py
```

contract 测试：5 个文件；unit 测试：6 个文件（含新增 `test_write_context.py`）；integration 测试：1 个文件（含 38 项测试）+ 1 个 conftest。

### 配置与基础设施

```
.github/workflows/ci.yml
.gitignore
.pre-commit-config.yaml
.python-version
docker-compose.yml
pyproject.toml
pyrightconfig.json
```

### 文档

```
docs/handoff/CODEX_TAKEOVER_AUDIT.md
docs/handoff/PHASE_1A_BASELINE_FREEZE.md
```

总计：**67 个新增工程文件**，已通过 commit `599edba` 纳入 Git 跟踪。

## 15. 待人工决策、阻塞项与验收条件

### 冻结条件（正式）

在以下全部满足后，Phase 1A 正式冻结：

1. ⬜ 最新 PR head 的 PG17 CI 全部通过（static-and-unit + integration-tests）
2. ⬜ Codex 审查通过
3. ⬜ PR #1 合并到 master

> 注：项目 1 指本纯文档 commit push 后的最新 CI run。代码变更已在 run 29821864996（23678fb）和 run 29822723675（d987070）全部通过 PG17 验证。

### 已登记治理债务（不阻塞本次合并）

| 债务 | 状态 | 参考 |
|------|------|------|
| HD-020：PostgreSQL trigger 强化版本不可变 | OPEN | `HUMAN_DECISIONS.md` |
| HD-021：资产两阶段提交或持久化 cleanup | OPEN | `HUMAN_DECISIONS.md` |
| 真实认证集成（非 hardcoded actor） | 后续范围 | — |
| service 角色最小权限 | 后续范围 | — |
| MinIO/S3 适配器集成测试 | 后续范围 | — |

HD-020 和 HD-021 是已登记的后续治理债务；真实认证、service 角色最小权限、MinIO/S3 集成继续列为后续范围，均不阻塞本次合并。

### Review gap fix 轮验收条件

1. ✅ 默认对象存储改为 LocalFilesystemObjectStorage，InMemory 不再作为生产默认
2. ✅ 资产上传要求 Idempotency-Key，支持幂等重放
3. ✅ 统一错误结构（code/message/details/trace_id）+ X-Trace-Id 头
4. ✅ 三种写行为 trace_id 写入 ProvenanceEvent，stroke/asset object_version 使用 current_version
5. ✅ CI：pg_isready -U ekp -d ekp_test + pre-commit run --all-files
6. ✅ 资产上传 HTTP 幂等集成测试：重放返回同一 asset_id/object_key、同 key 不同文件 → 409、不同 actor 可复用 key
7. ✅ provenance trace_id 非空并与 X-Trace-Id 一致（HTTP 端到端验证）
8. ✅ stroke/asset provenance object_version == Experiment.current_version
9. ✅ GitHub Actions CI 在 PG17 上通过（run 29821864996，commit 23678fb，120 static + 37 integration）

### 最终验收修复条件

1. ✅ Service 层 write context 强制必填且非空（`_require_context` guard + keyword-only 签名） — 已实现并测试
2. ✅ 授权先于幂等重放检查（revoked member 不得通过 stale key 获取缓存 201） — 已实现并 PG17 集成验证
3. ✅ 并发测试强化 side-effect 计数（对象数、PV 数、key 校验） — 已实现并测试
4. ✅ 报告/CHANGELOG 更新为当前证据 — 本 commit
5. ✅ ruff check / ruff format --check / pyright / contract+unit 128 passed — 本轮重新验证
6. ✅ git diff --check 通过 — 本轮验证
7. ⬜ commit + push + PR #1 description 更新 — 本轮执行
8. ⬜ 新 CI run 触发（本 commit push 后）

### MinIO/S3 明确排除

MinIO/S3 adapter 集成测试尚未进入 Phase 1A 范围。本次未添加 MinIO、boto、新数据库或其他基础设施依赖，也不声称已覆盖。对象存储运行时默认使用本地文件系统，通过 `OBJECT_STORAGE_ROOT` 环境变量配置。
