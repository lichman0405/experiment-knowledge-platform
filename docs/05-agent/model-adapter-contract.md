# Model Adapter 契约

## 目标

同一业务可以使用 MiniMax-M3、Claude、国产合规模型或私有模型。

## 能力接口

```python
class ModelAdapter:
    def capabilities(self) -> ModelCapabilities: ...
    async def generate_structured(self, request, output_schema): ...
    async def invoke_tools(self, request, tools, output_schema): ...
    async def analyze_image(self, request, image_refs, output_schema): ...
    async def healthcheck(self) -> HealthStatus: ...
```

## 能力声明

- text_input；
- image_input；
- tool_calling；
- structured_output；
- max_context；
- streaming；
- reasoning_trace_available；
- data_residency。

## 统一错误

- `MODEL_TIMEOUT`
- `MODEL_RATE_LIMITED`
- `MODEL_OUTPUT_INVALID`
- `MODEL_TOOL_CALL_INVALID`
- `MODEL_UNAVAILABLE`
- `MODEL_POLICY_REJECTED`

## 验收

同一组契约测试必须可对 MiniMax-M3 和 Mock Adapter 运行。后续新增模型不得改变 Agent Suggestion Schema。
