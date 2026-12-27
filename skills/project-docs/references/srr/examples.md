# SRR 正反例与检查记录

## 正例 · 报告已就绪，阶段尚待决定

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

DVT 第 1 轮，计划 P-05，原任务 63。负责人同意开始，分页已读完，61 最终验证、62 手册复做均已交付，63 唯一。前阶段 BUG-1 已在 E2 复测。

C-1 要求 PRD V1.0 两项需求在 D1 实机覆盖。TST-001 的 E-D 记录 TC-1 至 TC-3 均通过，TC-2 在 1 080 ms 显示未知。C-2 要求操作员按手册完成正常操作及异常恢复。UM-001 的 U-1、U-2 在 B1 复做成功。候选正文均已核实，P0～P3 为零，未发现需承接的风险。

AI 建议通过，负责人结论待确认。仅列候选 TST-001 和 UM-001，批准后再核对最终正文，报告自身记录交原任务 63。此时不得代为关闭评审。

## 反例与处置

- 常规任务仍待交付却记为正式评审已就绪。SRR-ENTRY 未通过，改为仅报告预审缺口。
- 手册仍有 P3 错字却建议有条件通过。SRR-ISSUES、SRR-DECISION 未通过，先整改并复查。
- 负责人决定暂缓却填入正式批准日期。恢复原决定和继续点，禁止登记获批基线。
- 在报告内登记自身哈希。清除循环引用，按原任务核对外部记录。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module srr`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "DVT",
  "required": [
    "SRR",
    "SRR-ENTRY",
    "SRR-EVIDENCE",
    "SRR-ISSUES",
    "SRR-DECISION",
    "SRR-BASELINE"
  ],
  "items": [
    "C-1",
    "C-2"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-05 两个条件和承接事项均在报告内"},
    {"id":"正确性","result":"通过","evidence":"E-D 与操作员复做记录复读一致"},
    {"id":"一致性","result":"通过","evidence":"D1、B1 版本和手册对应"},
    {"id":"明确性","result":"通过","evidence":"候选与获批分开标注"},
    {"id":"可执行性","result":"通过","evidence":"复核可按条件定位原文"},
    {"id":"可验证性","result":"通过","evidence":"判断均有原始记录"},
    {"id":"可追溯性","result":"通过","evidence":"任务 63 对应 DVT 第 1 轮"},
    {"id":"规范性","result":"通过","evidence":"SRR-001 其他交付物分列"},
    {"id":"时效性","result":"通过","evidence":"候选为本轮最终修订"},
    {"id":"SRR","result":"通过","evidence":"DVT 第 1 轮使用 P-05 和 PRD V1.0"},
    {"id":"SRR-ENTRY","result":"通过","evidence":"P-05 两项常规已交付，全页 61、62、63 已核对"},
    {"id":"SRR-EVIDENCE","result":"通过","evidence":"TST-001 最终轮 E-D 与 UM-001 复做记录已比对"},
    {"id":"SRR-ISSUES","result":"通过","evidence":"BUG-1 关联 E1、E2、D1，文档复查无遗留"},
    {"id":"SRR-DECISION","result":"通过","evidence":"AI 建议通过，负责人仍待确认"},
    {"id":"SRR-BASELINE","result":"通过","evidence":"仅列候选，外部登记指向原任务 63，未回填自身修订号和校验值"},
    {"id":"条件/C-1","result":"通过","evidence":"P-05 条件 1 对照 PRD V1.0 和 E-D 的三项实测"},
    {"id":"条件/C-2","result":"通过","evidence":"P-05 条件 2 对照手册两项任务及复做记录"}
  ],
  "issues": []
}
```
