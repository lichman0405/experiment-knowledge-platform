# 溯源与版本

## 事件类型

- `source_created`
- `stroke_appended`
- `pdf_uploaded`
- `field_extracted`
- `field_corrected`
- `suggestion_created`
- `suggestion_responded`
- `review_submitted`
- `review_approved`
- `knowledge_promoted`
- `index_rebuilt`
- `export_created`
- `import_completed`

## 版本原则

- 原始资产只追加版本，不原地覆盖。
- Experiment 每次修订产生新版本。
- 审核决定引用明确的 Experiment 版本。
- 向量索引记录来源对象版本。
- 模型推理记录模型标识、Prompt 版本、工具结果和输出 Schema 版本。
