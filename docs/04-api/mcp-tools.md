# MCP 工具契约

Agent Runtime 通过受控工具访问数据，不得直接访问数据库。

## `literature.search`

输入：

- query；
- experiment_type；
- filters；
- top_k。

输出：

- document_id；
- title；
- DOI；
- evidence snippets；
- page / section；
- retrieval score。

## `experiment_history.search`

输入：

- structured conditions；
- project scope；
- include_failed；
- top_k。

输出：

- experiment_id；
- version；
- similarity；
- result summary；
- anomalies；
- evidence references。

## `rules.evaluate`

输入：

- experiment state；
- changed fields；
- context。

输出：

- rule hits；
- severity；
- blocking flag；
- rule version；
- explanation template。

## `equipment.lookup`

输入：

- equipment_id；
- parameter；
- requested value。

输出：

- capability；
- calibration status；
- limits；
- SOP references。

## `review.create_item`

只允许创建审核任务，不允许代表主管批准。
