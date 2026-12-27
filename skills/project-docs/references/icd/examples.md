# ICD 正反例与检查记录

## 正例 · 同一序号只确认一次

以下是[桌面状态灯演练](../common/trial.md)的虚构摘录。演练假设已核实全部原文和锁定规则，编号代替实际链接。不得将演练数据用于产品验收。

IF-1 v1 对应 D-IO，主机获得已选设备权限后按 USB 虚拟串口 115200、8N1 连接 B1 固件 v1。未支持的组合禁止发送，回退至已验证的 v1 组合。每帧为 ASCII 七字节，偏移 0 为 S 请求或 A 应答，1 和 4 为逗号，2–3 为十进制序号 00 至 99，5 为状态 0 空闲或 1 忙碌，6 为 LF。非法值或超长帧丢弃到 LF，不执行。每会话不复用序号，用尽后关闭并清空旧会话再连接。

V-1 发送 `S,07,1` 加 LF，设备设为忙碌并回 `A,07,1` 加 LF。只允许一个未决请求。每次写完后严格小于 500 ms 的完整匹配应答有效，等于截止值时超时优先。同号立即重试一次，重复设置同值无叠加效果。第二次超时或断开进入未知，重连后重新选择。V-2 在第二次截止点收到应答也保持未知。V-3 将状态改成 2，设备不执行、不应答。Design 先核对预期，EVT 再跑双端向量。

## 反例与处置

- 设备按翻转执行，主机按同号重试。重复会撤销先前结果，ICD-STATE 未通过，改为目标值设置并复测。
- 样例行尾带 CRLF 却标七字节。ICD-FORMAT 未通过，按字节重新核对两端实现。
- 用单端模拟结果替代双方实机记录。到期的互通检查保持未核实。

## 正例检查输入

将下方 JSON 通过标准输入传给 `scripts/checks.py --module icd`。预期记录齐备，可提交文档验收。

```json
{
  "full_text": true,
  "rules_verified": true,
  "stage": "Design",
  "required": [
    "ICD",
    "ICD-FORMAT",
    "ICD-STATE",
    "ICD-COMPAT",
    "ICD-TEST"
  ],
  "items": [
    "IF-1"
  ],
  "checks": [
    {"id":"完整性","result":"通过","evidence":"P-03 只有 IF-1，双方均列出"},
    {"id":"正确性","result":"通过","evidence":"偏移 0 至 6 覆盖七字节"},
    {"id":"一致性","result":"通过","evidence":"D-IO 与协议均仅重试一次"},
    {"id":"明确性","result":"通过","evidence":"500 ms 边界判超时"},
    {"id":"可执行性","result":"通过","evidence":"V-1 的两端收发可复现"},
    {"id":"可验证性","result":"通过","evidence":"V-2 与 V-3 有明确预期"},
    {"id":"可追溯性","result":"通过","evidence":"IF-1 关联 D-IO 和 TC-2"},
    {"id":"规范性","result":"通过","evidence":"ICD-001 版本及图表一致"},
    {"id":"时效性","result":"通过","evidence":"P-03 指定 B1 固件 v1"},
    {"id":"ICD","result":"通过","evidence":"IF-1 v1 为主机到 B1 的单向请求及匹配响应"},
    {"id":"ICD-FORMAT","result":"通过","evidence":"样例每帧含 LF 共 7 字节，逐字节核对"},
    {"id":"ICD-STATE","result":"通过","evidence":"同号重发一次，截止后忽略，设备按值设置"},
    {"id":"ICD-COMPAT","result":"通过","evidence":"主机协议 v1 与 B1 固件 v1，未知组合禁止发送"},
    {"id":"ICD-TEST","result":"通过","evidence":"V-1 正常回读，V-2 与 V-3 覆盖迟到和非法值"},
    {"id":"接口/IF-1","result":"通过","evidence":"D-IO 与 B1 的 v1 请求响应、序号和 V-1 至 V-3 逐条比对"}
  ],
  "issues": []
}
```
