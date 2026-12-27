# TST 正反例与检查记录

## 正例 · 保留失败与复测，分开工程版和最终版

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

P-05 要求主机 D1、B1 固件 v1 和 IF-1 v1 在实机进行三项用例，全部通过才能满足退出条件。每次先重新连接清空会话。TC-1 对应 REQ-01，按顺序交替选择忙碌与空闲共 20 次，核对设备与界面。TC-2 对应 REQ-02，屏蔽两次回读并在第二次截止时注入迟到帧，检查重发次数、未知状态和界面完成时间。TC-3 拒绝设备权限，检查禁用且无发送。

E1 的 TC-2 曾因迟到帧覆盖未知而失败，BUG-1 在 E2 修复复测。D1 的 E-D 日志与录屏显示 TC-1 的 20/20 次一致，最长 310 ms。TC-2 只重发一次，1 080 ms 显示未知且未被迟到帧改写。TC-3 无发送。三项本轮均通过。20 次仅支持约定场景，不推断使用寿命。

## 反例与处置

- 将 E1 的失败行改写成 E2 通过。TST-DEFECT 未通过，恢复原始记录并另列复测。
- D1 未跑 TC-2 就写 3/3。DVT 和追溯/REQ-02 未通过，先保留未运行状态。
- 报告如实记录产品未达标时，记录工程缺陷。若结论栏仍声称已满足则另列文档缺陷。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module tst`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "DVT",
  "required": [
    "RTM",
    "TP",
    "TC",
    "DVT",
    "TST-RUN",
    "TST-DEFECT"
  ],
  "items": [
    "REQ-01",
    "REQ-02"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-05 三项用例齐全"},
    {"id":"正确性","result":"通过","evidence":"E-D 计数与录屏一致"},
    {"id":"一致性","result":"通过","evidence":"D1 符合 IF-1 v1 边界"},
    {"id":"明确性","result":"通过","evidence":"区分动作次数和用例数"},
    {"id":"可执行性","result":"通过","evidence":"拒绝权限和迟到帧均可重放"},
    {"id":"可验证性","result":"通过","evidence":"TC-2 的 1 080 ms 在预算内"},
    {"id":"可追溯性","result":"通过","evidence":"两条需求都能定位 E-D"},
    {"id":"规范性","result":"通过","evidence":"TST-001 执行编号互异"},
    {"id":"时效性","result":"通过","evidence":"候选版本 D1 已重新实测"},
    {"id":"RTM","result":"通过","evidence":"V1.0 两条需求与 TC-1 至 TC-3 双向核对"},
    {"id":"TP","result":"通过","evidence":"P-05 指定 D1 和 B1、实机执行及全部用例通过"},
    {"id":"TC","result":"通过","evidence":"TC-2 复位后屏蔽应答，注入迟到帧并观察"},
    {"id":"DVT","result":"通过","evidence":"D1 重新执行三项用例，含 P-05 指定的 20 次交替动作"},
    {"id":"TST-RUN","result":"通过","evidence":"E-D 三组实机日志与录屏对应 D1"},
    {"id":"TST-DEFECT","result":"通过","evidence":"BUG-1 从 E1 到 E2 复测，D1 回归 TC-2"},
    {"id":"追溯/REQ-01","result":"通过","evidence":"D-IO、D-UI 对应 TC-1，E-D 保存 20 次设备与界面核对"},
    {"id":"追溯/REQ-02","result":"通过","evidence":"D-IO、D-UI 对应 TC-2、TC-3，E-D 比对 BUG-1"}
  ],
  "issues": []
}
```
