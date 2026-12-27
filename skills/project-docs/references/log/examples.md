# LOG 正反例与检查记录

## 正例 · 阶段交接时保留未解决的风险

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

计划 P-03 修订 2 由林舟确认，采用固定来源 S1。P-02 的 H-1 通过台架验证，迟到响应风险 R-1 继续跟踪。ADR-1 由林舟在 12 月 4 日决定保留本地有线方案，云中转不能满足离线要求，接受占用 USB 端口的代价。PRD V1.0 未修改。

设计任务 A（模拟任务 41）维护 SDD-001、ICD-001，判据是两端能按同一版本实现。B（42）依赖 A，交付 TST-001 的测试计划、用例和矩阵。RV（43）是唯一评审任务，等 A、B 交付后核查。R-1 影响 REQ-02，林舟在 EVT 注入截止时的迟到帧，只有未知状态不被覆盖且按时显示才可凭 TC-2 原始记录关闭。

## 反例与处置

- 用任务标题代替已建平台 ID，且 RV 出现两次。LOG-TASK 未核实，回读计划与全部任务页，暂停交接。
- 直接把两次重试写进批准需求。CR 未通过，列出涉及的时延、接口和测试范围，等待变更决定。
- 因台架通信成功就关闭 R-1。复核迟到帧证据，保留未解决风险。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module log`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "Design",
  "required": [
    "PLAN",
    "LOG-TASK",
    "RISK",
    "LOG-HISTORY",
    "ADR"
  ],
  "items": [
    "A",
    "B",
    "RV"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-03 三项任务和 R-1 齐备"},
    {"id":"正确性","result":"通过","evidence":"模拟看板编号 41 至 43 逐项核对"},
    {"id":"一致性","result":"通过","evidence":"ADR-1 与 P-02 约束一致"},
    {"id":"明确性","result":"通过","evidence":"区分任务编号和平台编号"},
    {"id":"可执行性","result":"通过","evidence":"A 到 B 依赖及出口清楚"},
    {"id":"可验证性","result":"通过","evidence":"R-1 指向 TC-2 关闭判据"},
    {"id":"可追溯性","result":"通过","evidence":"P-02 到 P-03 承接可追"},
    {"id":"规范性","result":"通过","evidence":"LOG-001 计划与修订编号分列"},
    {"id":"时效性","result":"通过","evidence":"当前为 P-03 修订 2"},
    {"id":"PLAN","result":"通过","evidence":"P-03 修订 2 锁定 S1，承接 H-1 后的超时风险"},
    {"id":"LOG-TASK","result":"通过","evidence":"P-03 核对两项常规和唯一评审任务"},
    {"id":"RISK","result":"通过","evidence":"R-1 剩余迟到应答风险由林舟跟踪至 EVT"},
    {"id":"LOG-HISTORY","result":"通过","evidence":"P-02、P-03 和 ADR-1 链接完整"},
    {"id":"ADR","result":"通过","evidence":"ADR-1 记录云中转与本地有线的离线限制"},
    {"id":"CR","result":"不适用","evidence":"P-03 沿用 PRD V1.0，无实质变更"},
    {"id":"任务/A","result":"通过","evidence":"41 对应 SDD-001 和 ICD-001"},
    {"id":"任务/B","result":"通过","evidence":"42 依赖 A，对应 TST-001 计划与用例"},
    {"id":"任务/RV","result":"通过","evidence":"43 独立关联 Design 评审"}
  ],
  "issues": []
}
```
