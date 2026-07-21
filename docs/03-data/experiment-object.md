# Experiment Object

`Experiment` 是正式实验主对象。它不是单纯的 Markdown，而是一个可版本化、可溯源的结构化对象。

## 核心组成

- 标识和项目上下文；
- 实验类型；
- 原始资产；
- 结构化字段；
- 步骤；
- 观察和结果；
- 草图和公式；
- 解析来源；
- Agent 建议；
- 审核状态；
- 版本和溯源。

机器可校验定义位于 `schemas/experiment.schema.json`。

## 主数据与派生数据

主数据：

- 原始资产引用；
- Experiment JSON；
- 审核记录；
- Provenance。

派生数据：

- Markdown；
- HTML；
- 向量；
- 检索切块；
- 知识图谱边；
- 摘要。
