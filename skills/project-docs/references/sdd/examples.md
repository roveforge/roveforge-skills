# SDD 正反例与检查记录

## 正例 · 把重试和状态显示分给不同单元

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

SDD-001 引用需求 REQ-01、REQ-02 和接口 IF-1 v1。外购 B1 按供方说明接 USB 供电，设备固件和外壳保持原样。主机软件的 D-IO 限定已选择设备，权限拒绝时禁用发送。一次只接纳一个动作，每轮从写完末字节开始等待，耗时达到 500 ms 即按超时处理。首次超时同号重试一次，第二次超时则终止。D-UI 仅接纳当前动作的匹配结果，过期回读不改变未知状态。

P-03 从首次写完至界面更新的预算为 1 200 ms。两次等待各占 500 ms，重发写入和界面更新合计最多 200 ms，最坏情况无额外余量。用 TC-1、TC-2 和 TC-3 分别核对成功、超时及权限拒绝。若预算不足须回查设计。

## 反例与处置

- D-UI 按任意回读更新，D-IO 声明忽略过期帧。SDD-FLOW 未通过，统一会话归属并增加迟到帧回放。
- 声称无数据库就无需安全设计。SEC 仍须按设备访问风险判断，补查权限和失效默认值。
- 重试改为两次后仍沿用原预算。重算时序并复查 ICD 和用例。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module sdd`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "Design",
  "required": [
    "SAD",
    "SDD-FLOW",
    "SDD-LIMIT",
    "SDD-VERIFY",
    "SDS",
    "SEC"
  ],
  "items": [
    "D-IO",
    "D-UI"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-03 两个单元和六领域均检查"},
    {"id":"正确性","result":"通过","evidence":"预算逐项相加为 1 200 ms"},
    {"id":"一致性","result":"通过","evidence":"重试次数与 IF-1 v1 一致"},
    {"id":"明确性","result":"通过","evidence":"区分等待与写入时间"},
    {"id":"可执行性","result":"通过","evidence":"主机和设备责任已分开"},
    {"id":"可验证性","result":"通过","evidence":"三项用例可对照状态机"},
    {"id":"可追溯性","result":"通过","evidence":"需求到设计再到用例可反查"},
    {"id":"规范性","result":"通过","evidence":"SDD-001 图和章节引用有效"},
    {"id":"时效性","result":"通过","evidence":"当前采用 ADR-1 和 B1"},
    {"id":"SAD","result":"通过","evidence":"SDD-001 图 1 对照 REQ-01、REQ-02、ADR-1"},
    {"id":"SDD-FLOW","result":"通过","evidence":"主机串行发送，超时由主机切换未知"},
    {"id":"SDD-LIMIT","result":"通过","evidence":"P-03 分配两次 500 ms 等待，重发写入与界面更新共用 200 ms"},
    {"id":"SDD-VERIFY","result":"通过","evidence":"TC-1、TC-2 覆盖正常及丢失回读"},
    {"id":"HDS","result":"不适用","evidence":"B1 为整机采购，计划不改板，保留 USB 供电限制"},
    {"id":"SDS","result":"通过","evidence":"主机状态机一次仅允许一个未决动作"},
    {"id":"FDS","result":"不适用","evidence":"B1 使用供应方固定固件，本项目无固件变更"},
    {"id":"MDS","result":"不适用","evidence":"整机外壳和安装方式沿用 B1，无结构设计"},
    {"id":"DDS","result":"不适用","evidence":"会话仅用内存，P-03 无数据库"},
    {"id":"SEC","result":"通过","evidence":"第 3 节仅操作已选设备，权限拒绝时禁用发送，TC-3 验证"},
    {"id":"设计/D-IO","result":"通过","evidence":"图 1 发送、一次重试与权限处理对应 TC-1 至 TC-3"},
    {"id":"设计/D-UI","result":"通过","evidence":"第 2 节未知状态及迟到帧对应 REQ-02、TC-2"}
  ],
  "issues": []
}
```
