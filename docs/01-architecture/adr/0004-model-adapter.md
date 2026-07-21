# ADR-0004：所有模型通过统一 Model Adapter

状态：Accepted

## 决策

禁止业务模块直接调用供应商 SDK。首批适配 MiniMax-M3，可增加 Claude、中国大陆合规模型或私有模型。

## Adapter 必须记录

- provider；
- model_id；
- model_version；
- endpoint_profile；
- input modality；
- output schema；
- token / latency / error；
- tool calls；
- trace_id。
