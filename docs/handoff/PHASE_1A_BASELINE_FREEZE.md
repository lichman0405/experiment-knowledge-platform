# Phase 1A 冻结候选报告

日期：2026-07-21  
范围：Phase 1A Notebook API、主数据模型、对象存储、Alembic 迁移、契约与测试  
基线提交：`cc8c68c docs: freeze v0.2 technical architecture`  
状态：**冻结候选 — 等待 PostgreSQL 17 GitHub Actions CI 实际通过**

## 1. 执行摘要

本报告记录 Phase 1A 冻结候选的直接审查结果。证据分为四类：

| 证据类别 | 说明 |
|----------|------|
| **本轮本地实际通过** | 在本机 Windows 上直接执行并通过 |
| **Codex 先前 PG16 集成验证** | Codex 接管时在 PostgreSQL 16.14 + pgvector 0.8.2 上验证通过（见 `CODEX_TAKEOVER_AUDIT.md` 第 7–8 节）；本轮因无 Docker/PostgreSQL 无法复现 |
| **本轮直接代码审查** | 逐文件阅读源代码验证 |
| **PG17 CI 待执行** | CI 工作流已配置，等待 GitHub Actions 远程运行 |

**本轮本地结果：Ruff/Pyright 零错误，99 项 contract + unit 测试通过。PG17 集成测试尚未远程运行，Phase 1A 不得标记为正式冻结。**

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
| CI 工作流（PG17 集成） | 已配置 | 本轮代码审查；PG17 远程待执行 |

## 3. 仓库状态

- 分支：`master`
- HEAD：`cc8c68c docs: freeze v0.2 technical architecture`
- 12 个已跟踪文件有未提交修改（规格、契约、示例、CHANGELOG、HUMAN_DECISIONS）
- 67 个未跟踪文件（`git ls-files --others --exclude-standard`，详见第 14 节完整清单）
- 无临时文件或生成物泄露；`.gitignore` 已补充 `data/storage/`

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
4. `pytest tests/contract tests/unit -v`

### integration-tests

- Service container：`pgvector/pgvector:pg17`
- 数据库：`ekp_test`
- Health check：`pg_isready`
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

**状态：CI 配置已写入，PG17 GitHub Actions 远程验证待执行。**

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

日期：2026-07-21  
环境：Windows 11，Python 3.13.9（无 Docker，无 PostgreSQL）

```
ruff check src tests                          PASS
ruff format --check src tests                 PASS（53 files）
pyright src                                   PASS（0 errors, 0 warnings, 0 informations）
pytest tests/contract tests/unit -v           PASS（99 passed）
```

### 集成测试

- **本轮未运行**：本地环境无 Docker/PostgreSQL
- **Codex 先前验证**：PostgreSQL 16.14 + pgvector 0.8.2 下 30 项全部通过（`CODEX_TAKEOVER_AUDIT.md` §7–8）
- **本轮代码审查**：`tests/integration/test_notebook_api.py`（30 项测试）已逐项直接阅读
- 覆盖：CRUD、幂等、授权 401/403/404、事务原子回滚、HTTP 提交可见性、不可变 flush 拒绝、序列冲突、session 绑定、事件内容校验、资产命名空间、outbox+provenance 共存亡

## 12. PostgreSQL 17 CI 状态

**当前：CI 配置完成，PG17 远程验证待执行。**

- 在 GitHub Actions 实际运行 `pgvector/pgvector:pg17` 并通过全部 job 前，Phase 1A 为「冻结候选」，不得声明为「正式冻结」或「已验收」
- CI 使用独立 `ekp_test` 数据库、`pg_isready` health check、Alembic 往返迁移和 `pytest tests/integration -v`
- 集成测试 job 不会静默 skip：fixture 要求 `alembic_version = '001'`，否则立即 fail

## 13. 本次修改文件清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `.gitignore` | 编辑 | 添加 `data/storage/` |
| `.github/workflows/ci.yml` | 重写 | 添加 PG17 integration job + 补充 unit 测试 |
| `docs/handoff/PHASE_1A_BASELINE_FREEZE.md` | 新建 | 本报告 |
| `CHANGELOG.md` | 编辑 | 添加冻结候选条目 |

业务代码、测试、迁移和模型均未修改。

## 14. 建议纳入基线的未跟踪文件

以下清单来自 `git ls-files --others --exclude-standard` 的真实输出（67 个文件）：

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

contract 测试：5 个文件；unit 测试：5 个文件；integration 测试：1 个文件（含 30 项测试）+ 1 个 conftest。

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

总计：**67 个未跟踪文件**，已逐项与 `git ls-files --others --exclude-standard` 比对一致。

## 15. 待人工决策与阻塞项

### 阻塞项

| 阻塞 | 描述 |
|------|------|
| **PG17 远程 CI 未运行** | CI 配置已完成，但无法在本环境触发 GitHub Actions。需授权 commit/push 后在 `pgvector/pgvector:pg17` 上实际运行并全部通过。在此之前 Phase 1A 为冻结候选，不得标记为正式冻结。 |

### 待决策

| 决策 | 状态 | 参考 |
|------|------|------|
| HD-020：PostgreSQL trigger 强化版本不可变 | OPEN | `HUMAN_DECISIONS.md` |
| HD-021：资产两阶段提交或持久化 cleanup | OPEN | `HUMAN_DECISIONS.md` |

### 建议 commit message

```
feat: establish Phase 1A notebook backend baseline and add PG17 CI

- 9 business tables with Alembic migration (001_initial_schema)
- 4 Notebook API endpoints with deny-by-default authorization
- actor/operation/key idempotency with cross-experiment protection
- NotebookSession deterministic session→experiment binding
- Server-generated object keys with path traversal protection
- Asset compensation with OrphanedObjectError on double failure
- ExperimentVersion append-only SQLAlchemy guard
- API transaction auto-commit/rollback
- 99 contract + unit tests passing locally
- CI workflow with PG17 + pgvector integration job
- .gitignore: add data/storage/

PG17 CI remote verification: pending GitHub Actions run.

Co-Authored-By: Claude <noreply@anthropic.com>
```

### 验收条件

在以下全部满足前，Phase 1A 为「冻结候选」：

1. ⬜ GitHub Actions CI 在 `pgvector/pgvector:pg17` 上实际通过（static-and-unit + integration-tests）
2. ⬜ 人工审阅本报告和完整工作树
3. ⬜ 将 67 个未跟踪文件纳入 Git
4. ⬜ 为 HD-020、HD-021 指定决策人和截止点
