# POC 正反例与检查记录

## 正例 · 确认台架能否在超时前回读

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

P-02 的 H-1 来自 REQ-01 和 R-1。只评估现有离线台架。云中转违反离线约束，保留本地有线候选。计划要求三次冷启动后分别发送一次忙碌命令，每次收到完整匹配回读的耗时必须小于 500 ms，否则换路线或重测。

B1 接原型 P1，每次断电重启至就绪。用主机单调时钟从写完末字节计到读完响应末字节，分辨率 1 ms。E-P 三组差值为 210、240、225 ms，均低于阈值，3/3 支持 H-1。仅说明该台架可继续设计，掉线与迟到响应仍须验证。

## 反例与处置

- 只保留 210 ms，缺两次原始记录。POC-DATA 未核实，索回全部记录或按原计划重跑。
- 三次中一次超时却按平均值宣布通过。POC-DECISION 未通过，按逐次判据重算并保留失败。
- 把台架结果写成所有量产设备均满足。缩小结论范围并列出尚未验证的硬件批次。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module poc`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "PoC",
  "required": [
    "POC",
    "POC-METHOD",
    "POC-DATA",
    "POC-DECISION",
    "TRR"
  ],
  "items": [
    "H-1"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-02 的 H-1 和选型依据齐备"},
    {"id":"正确性","result":"通过","evidence":"E-P 原始时间差复算一致"},
    {"id":"一致性","result":"通过","evidence":"REQ-01 与 P-02 区分台架和交付判据"},
    {"id":"明确性","result":"通过","evidence":"收发起止与时钟单位已定义"},
    {"id":"可执行性","result":"通过","evidence":"B1 冷启动步骤可重复"},
    {"id":"可验证性","result":"通过","evidence":"三次均须满足的规则可复算"},
    {"id":"可追溯性","result":"通过","evidence":"H-1 追到 R-1 与 E-P"},
    {"id":"规范性","result":"通过","evidence":"POC-001 表格与原始链接已读"},
    {"id":"时效性","result":"通过","evidence":"结论对应 P1 原型"},
    {"id":"POC","result":"通过","evidence":"P-02 在实验前要求三次完整回读均小于 500 ms"},
    {"id":"POC-METHOD","result":"通过","evidence":"台架 B1、原型 P1、断电复位和单调时钟见 E-P"},
    {"id":"POC-DATA","result":"通过","evidence":"E-P 三次均有发送与回读时间戳，最大值 240 ms"},
    {"id":"POC-DECISION","result":"通过","evidence":"只保留 B1 路线，异常路径转 Design 和 EVT"},
    {"id":"TRR","result":"通过","evidence":"P-02 要求离线，有线方案满足，云中转违背约束"},
    {"id":"FEAS","result":"不适用","evidence":"P-02 只验证已有台架通信，不做资源或成本选型"},
    {"id":"假设/H-1","result":"通过","evidence":"E-P 三条记录逐一核对，3/3 严格小于 500 ms，范围限 B1"}
  ],
  "issues": []
}
```
