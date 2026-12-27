# 文档交付核对

## 先定本次验收范围

从已确认的阶段计划和当前任务提取应交章节、内容代号、条件项、排除依据、验证方式和到期节点。按[看板与归档](platforms.md)定位原文。把项目、计划、锁定规范版本和来源、任务 ID、约定范围、证据入口与授权限制交给 `project-docs`。不得用当前安装版本替换已锁定依据。查不到计划或专用规范时，保留可独立完成的讨论和草稿，说明缺口。

Concept 三项常规任务默认复用同一篇 PRD。每次在原任务记录实际链接与本次章节。负责人决定产品特有判据时，按授权同步 Concept 计划，保留决定人、日期和依据。不能从现有成果倒推判据。

| 任务 | 核查与记录 |
| --- | --- |
| 定位与目标用户 | 只核对定位、用户、典型场景及依据，说明尚未覆盖的部分 |
| 核心需求与产品边界 | 只核对约定需求、必做、暂缓、排除及限制，保留前一任务的结论 |
| 完整 PRD | 重新核查全文、全部需求和判断条件，分别核对 RTM、RISK 及适用的 MRD、UXD。独立子文档逐份读完并核实引用 |

每项到期内容在计划中按代号记录实际文档 ID、修订号、链接和具体章节。允许多项指向同一修订，独立维护的子文档必须各有入口。同一原文只维护一份。已有批准基线的实质变更保留原版，按独立变更审批处理。

## 核对最新候选

1. **局部交付**　按锁定规范审查列明章节、相关引用及受影响内容，列出证据、缺陷和未覆盖范围。只对本次约定部分给结论，不用局部结果推定全文通过。
2. **完整文档**　按 `project-docs` 的通用九项及专用清单核对原文。对当前修订逐份运行对应的 `scripts/checks.py`，完整 Concept PRD 用 `--concept-prd`。同页有多项独立模块时分别检查。对拆分的每份子文档按其实际范围检查，回到父文档核对引用和一致性。
3. **整改与复验**　P0～P3 任一级缺陷均需记录位置、影响、修改、复查证据及结果。未核实、漏项或复查未通过时阻止提交，保持原任务跟踪。优化建议可单列。程序退出成功不能证明质量合格。
4. **提交前**　回读最新修订，逐项比对计划、正文、验证记录和 `project-docs` 输出。运行 `python3 -B <本 Skill 目录>/scripts/documents.py`，通过标准输入传 JSON。脚本只读，使用 Python 3.9+ 标准库。不得把检查数据写进产品仓库。

以下示例仅演示同一份 PRD 的交付记录。真实项目必须从本次证据取值。

```json
{
  "stage": "Concept",
  "scope": "full",
  "required": ["PRD", "RTM", "RISK", "UXD"],
  "docs_available": true,
  "rules_verified": true,
  "evidence_verified": true,
  "documents": [{
    "id": "bd2d4f04-546e-4a26-bbee-b1c752c4f1c1",
    "url": "https://kb.roveforge.cn/doc/demo-prd",
    "version": "V0.3",
    "revision": 6,
    "checked_revision": 6,
    "sections": {"PRD": "第 1–3 节", "UXD": "第 3 节", "RTM": "第 4 节", "RISK": "第 5 节"},
    "full_text": true,
    "quality": [{"ready_for_acceptance": true, "blockers": []}]
  }]
}
```

- `stage` 取当前阶段代码。`required` 独立取自本任务已确认范围，含所有到期的适用代号。不要从现有章节反推。完整 Concept PRD 自动要求 RTM 和 RISK。
- `docs_available` 表示已核实 `project-docs` 可用。`rules_verified` 表示锁定规范及其适用清单均已取回核对。仅在范围、原文、全部子文档及关联证据逐项核实无遗漏后填 `evidence_verified: true`。
- `documents` 按实际 Outline ID 分列，每个 ID 只列一次。`sections` 逐个代号写具体位置，多处可在同一值中列明。`revision` 为提交前回读的修订号，`checked_revision` 为执行审查的修订号。二者不同先复查。
- `scope: "full"` 时每份文档记录全文读取结果 `full_text` 和全部适用检查输出数组 `quality`，不能只挑通过项。`scope: "sections"` 时用 `sections_verified` 替代这两项，只有约定章节判据与证据齐备、缺陷清零且复查完成才填 true。

读取 `can_submit` 和 `blockers`。脚本仅交叉核对输入，无法发现未列出的子文档、替代原文审查或授予批准。报错或存在阻塞项时逐项处理后复查。通过后仍须按[交付与恢复](delivery.md)提交负责人验收。
