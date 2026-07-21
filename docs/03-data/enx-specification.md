# ENX 数据包规范

## 文件形式

ENX 是 ZIP 容器，扩展名 `.enx`。

## 最小目录

```text
manifest.json
experiment.json
original/original.pdf
pages/page_001.png
notes/notes.md
provenance/events.jsonl
```

## 可选目录

```text
strokes/
assets/
agent/
review/
instrument-data/
```

## 要求

- `manifest.json` 必须首先通过 `schemas/enx-manifest.schema.json`。
- 每个文件必须有 SHA-256。
- 资产路径必须为相对路径，禁止目录穿越。
- 数据包必须声明 Schema 版本。
- 导入时不得覆盖相同实验的已有版本。
- 未识别的扩展文件应保留，但不得自动执行。
- 导出必须生成完整性报告。
