# Prompt 契约

Prompt 不是业务规则的唯一载体。权限、Schema 和规则必须在代码侧执行。

## 实时提示 Prompt 输入

- 当前实验状态；
- 最近变更；
- 确定性规则结果；
- 检索证据；
- 用户角色；
- 允许的提示等级；
- 输出 Schema。

## 实时提示 Prompt 输出

严格符合 `schemas/agent-suggestion.schema.json`。

## 预审 Prompt 输入

- 正式 Experiment 版本；
- 实时与正式解析差异；
- 未解决提示；
- 论文和历史实验；
- OCR 低置信度字段。

## 预审输出

- summary；
- risk_level_recommendation；
- required_human_actions；
- knowledge_promotion_recommendation；
- evidence。
