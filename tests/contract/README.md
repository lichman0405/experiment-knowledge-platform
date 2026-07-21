# 契约测试要求

至少建立以下测试：

- `sample-experiment.json` 通过 Experiment Schema；
- `sample-agent-suggestion.json` 通过 Agent Suggestion Schema；
- `sample-realtime-event.json` 通过 Realtime Event Schema；
- `sample-manifest.json` 通过 ENX Manifest Schema；
- OpenAPI 文档可加载；
- API 响应遵守 Schema；
- 重复 `event_id` 不产生重复状态；
- ENX 路径包含 `../` 时导入失败；
- A3 提示没有确定性规则命中时验证失败；
- `source_type=literature` 的引用必须有可定位 source_id 和 locator。
