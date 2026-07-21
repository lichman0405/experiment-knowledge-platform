# API 设计规范

- 所有写接口支持 `Idempotency-Key`。
- 所有资源使用不可推断的 UUID。
- API 版本前缀为 `/api/v1`。
- 错误返回统一结构：`code`、`message`、`details`、`trace_id`。
- 上传接口返回资产 ID，不在其他服务间传递任意本地文件路径。
- WebSocket 断线重连使用单调递增的 `sequence_no`。
- 所有用户行为记录 actor、实验、版本和 trace。
- 批量导出必须异步执行。
