# 实施路线

## Phase 0：工程基线

- 校验全部 Schema、OpenAPI 和示例；
- 建立 Python 模块化单体目录；
- 建立 API 与 Worker 启动入口；
- 配置 Ruff、类型检查、pytest、pre-commit 和 CI；
- 建立 Adapter 和 Repository 抽象；
- 不连接真实模型和 OCR；
- 不复制 Butterfly 仓库。

## Phase 0B：客户端技术 Spike

在独立临时目录或独立仓库中：

- 拉取 Butterfly；
- 识别笔迹事件和页面模型；
- 验证新增实验侧边栏；
- 验证 Android 构建；
- 记录需要修改的上游模块；
- 不进行大规模产品改造。

## Phase 1：主数据闭环

- Notebook API；
- PostgreSQL；
- ObjectStorage；
- 不可变资产；
- Experiment 版本；
- Provenance；
- ENX 最小导出。

## Phase 2：实时工作通道

- 笔迹或快照事件；
- Mock OCR；
- 温度字段；
- 固定论文 fixture；
- Mock Model Adapter；
- A1 提示；
- 用户响应。

## Phase 3：正式归档

- PDF 上传；
- 正式解析；
- 对账；
- Agent 预审；
- 主管审核；
- 可信知识状态。

## Phase 4：真实组件替换

- PaddleOCR-VL；
- MiniMax 或客户模型；
- pgvector 检索；
- 真实论文集；
- 客户端集成。

## Phase 5：扩展

- 吸附实验；
- 传感器测试；
- 更多规则；
- 需要时拆分服务。
