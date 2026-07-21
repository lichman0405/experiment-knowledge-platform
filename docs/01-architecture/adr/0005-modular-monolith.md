# ADR-0005：第一阶段采用模块化单体

状态：Accepted

## 决策

Notebook、Experiment、Realtime、Document Parser、Knowledge、Agent、Review 和 Export 在一个 Python 代码库中，以模块边界隔离，部署为一个 API 和一个 Worker。

## 原因

- 降低运维和本地开发复杂度；
- 统一事务、身份、日志和版本；
- 便于小团队和 Coding Agent 维护；
- 保留后续拆分路径。

## 拆分条件

只有在独立扩缩容、独立团队、性能瓶颈或安全边界出现后才拆分。
