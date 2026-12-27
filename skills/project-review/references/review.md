# 评审与复查

## 只读取证

1. 核对产品标识、Git 根目录、origin、GitHub 仓库 ID 和实际交付版本。用 Outline `fetch` 读取 `outline.document_id`、主页索引、计划和旧报告。核对项目状态、当前阶段、阶段状态、路线图、计划编号、确认依据、交付清单、原验收条件、排除依据、上阶段遗留和锁定的规范版本、固定来源。归属不明或状态冲突时先查清。缺少约定先与负责人核实，禁止根据现有结果倒推判据。
2. 通过 Vikunja 项目 ID、手动视图 ID 核实四列和五阶段标签。读取项目全部任务页，包含完成任务和所在列，核对总数、重复 ID、标签、`done` 和列。复读任务描述、评论、验收记录与实际交付，包括已验收待推送和临时任务。按计划中的评审任务 ID 核实项目、阶段及唯一性，标题只辅助定位。旧项目映射缺失时查清唯一归属并按授权补记，冲突或重复时不启动。
3. 可用 `project-work` 的 `scripts/board.py` 重新分组，使用完整分页、计划和本次交付核查结果。首次交接核实其 `can_offer_review`，已有评审从原记录恢复。缺少该 Skill 时按同样条件逐页独立复核。看板完成、脚本成功或上次检查均不能证明阶段通过。

## 评审入口

本 Skill 脚本使用 Python 3.9+ 标准库。以 `python3 -B <本 Skill 目录>/scripts/review.py` 从标准输入读取 JSON，不写文件。用结构化传参。脚本只核对传入记录，不能核实外部事实或替负责人决定。任何输入错误先处理再用结果。

- `plan`、`delivery` 沿用日常任务的看板输入，另在 delivery 增加 `identity_verified` 和 `pages_verified`。后者仅在实际读全分页、数量一致时为真。
- `board` 传本次分组输出。下面是精简的模拟输入，实际不能套用示例核实结果。

```json
{
  "plan": {"pm_id":42, "stage":"Concept", "number":"P-01", "task_ids":{"T1":11,"T2":12,"T3":13}, "review_task_id":14},
  "board": {
    "stage":"Concept",
    "columns":{"待办":[],"进行中":[],"待验收":[],"已完成":[{"id":11},{"id":12},{"id":13}]},
    "unclassified":[], "review":[{"id":14,"column":"待办"}]
  },
  "delivery": {
    "project_status":"研发中", "stage_status":"待评审", "delivered_ids":[11,12,13],
    "identity_verified":true, "pages_verified":true, "scope_verified":true,
    "rules_verified":true, "evidence_verified":true, "review_verified":true
  }
}
```

`scope_verified` 覆盖已确认的计划、任务和实际成果。`rules_verified` 核实可用的文档能力与锁定规范。`evidence_verified` 要求验收依据可查。`review_verified` 要求全部候选和唯一归属均查清。未知不填真。按 `action` 和 `blockers` 判断继续点。「等待确认开始评审」仅允许向负责人提出开始。已明确同意且范围未变时沿用原决定。

## 独立预审

| 阶段 | 优先核查 |
| --- | --- |
| Concept | 谁在什么场景需要什么、首版边界、需求编号和可判定条件，初始 RTM、RISK 和 PoC 问题 |
| PoC | 关键假设、环境、原型版本、原始测量、失败和限制，结果是否支持下一步选择 |
| Design | 架构、接口、适用软硬件设计，按实现和测试路径推演一致性与可行性 |
| EVT | 工程实物和版本、环境、用例、测量记录、缺陷与复测 |
| DVT | 最终配置与已批准需求双向追溯，最终验证、可靠性、手册及交付风险 |

沿实际文档 ID、修订、章节或子文档逐项回读。按锁定的 `project-docs` 通用规则和专用清单逐份全文复核，比较交叉引用、实现、实机记录与文档。保留未运行、待实机验证、失败、已通过及有依据的不适用。未来到期的验证核查其本期约定，不能用模拟数据替代本期承诺的实测。

先按已有授权修正能确定的文字和引用，保留原问题、修订和回读结果。内容冲突列出证据和影响。需求、方案或判据变化时一次讨论一项，列选项、后果与建议，获决议后复核所有受影响处。实现或实验缺口交回原任务，确需独立跟踪时查重建项，记录复验方法并交 `project-work`。整改交付后核对原问题和相关成果，确认可恢复时把原阶段从「整改中」转回「评审中」，继续原轮次。

## 报告与决定

按 `project-docs` 的 SRR 模板和清单组织本阶段章节或子文档。记录阶段、计划、轮次、上次遗留、证据和结论差异、问题整改、未验证事项、风险、建议与理由。用原条件编号运行 `checks.py --module srr`。报告准确记载测试失败也可能报告质量合格，阶段仍需整改。

进入「评审中」或「待验收」后刷新入口输入，在同一对象内增加 `assessment`，再次运行脚本。

| 字段 | 本次证据 |
| --- | --- |
| conditions、results | 前者从计划独立提取到期且适用的编号与预期文本，后者按相同编号逐个给出 actual、evidence 和 result。仅「通过」满足该条件。排除依据和未来验证另列报告 |
| required、documents | required 从计划独立提取全部到期代号，另自动核查阶段必需内容与 SRR。documents 为文档数组，每个 UUID 一行，含 id、url、version、revision、checked_revision、full_text、sections 和 quality。sections 按内容代号列位置，quality 为该修订所有适用的 project-docs 检查结果数组，每项含 ready_for_acceptance 和 blockers。按实际子文档分列，SRR 单列 |
| cross_checked、scope_unchanged | 全文、原始证据、跨文档与实现均已复核，当前版本和范围仍与核实的候选一致才分别填真 |
| issues | 全部文档和工程阻塞问题数组。保留 detail、fix、recheck、recheck_result，含原级别和位置，最后一项明确为「通过」才能解除阻塞 |
| risks | 非阻塞风险数组，每项含 id、source、owner、action、target、deadline、close、tracking 及 nonblocking。记录来源、责任、措施、承接阶段或收尾安排、最迟验证节点、关闭条件和跟踪入口或待建清单。不能把未修缺陷或到期验证移到这里 |

按当前八类方案，脚本额外检查 Concept 的 PRD、RTM、RISK，PoC 的 POC，Design 的 SAD、TP、TC，EVT 的 EVT，以及 DVT 的 DVT、RTM、UM。实际范围还包括计划中的适用项和到期专项。旧阶段锁定规范有差异时依原依据逐项复核，记录差异，不自动套用新标准或迁移原文。

无问题或风险传空数组。逐项审阅 `blockers` 和 `owner_options`。存在阻塞只讨论整改或暂缓，报告本身未就绪时不移入待验收。非阻塞风险逐项征求负责人明确接受，未接受时先处理。记录 AI 建议与负责人实际决定，二者有差异时记录最终依据。

## 平台写入与中断

每次写入前复核授权、目标归属、最新修订与列。Outline 优先用 `update_document` 的 `editMode: "patch"`，用唯一原文定位，保留历史及其他编辑。新建先查重，核实父页，正文不重复一级标题。Vikunja 富文本用 Markdown，移列用 `task_bucket_update` 核实 project、view、bucket、task_id。写后逐项回读正文、列、完成状态与链接。

同步主页阶段状态、路线图当前节点及下一步，项目状态与单项任务进度分别维护。仅查看时不写评论。暂停或交接时按授权在原任务记录已查范围、议题决定、待复验事项、成果入口和下一步。超时先回查，未核实时只停受影响步骤，报告实际保存结果。
