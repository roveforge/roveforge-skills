# 看板与归档

## 读取看板

1. 用 Outline `fetch` 回查 `outline.document_id`，核对产品、互链、项目状态、当前阶段、阶段状态与路线图。沿主页原链接读取本阶段计划，核对确认记录、任务与交付物映射、验收标准、锁定规范版本和固定来源。新项目默认在「06 · 研发管理记录 → 阶段计划」，旧项目循原 ID、编号及链接。阶段代码为 Concept、PoC、Design、EVT、DVT。冲突时保留实际进度，先查清差异。
2. 用 Vikunja `projects_read`、`project_views_list` 和 `buckets_list` 核对 `vikunja.project_id` 与 `kanban_view_id`、手动看板的四列、默认列和完成列。Vikunja 富文本读写用 `format: "markdown"`。
3. `tasks_list` 使用 `filter: "project_id = <项目数字 ID>"` 和 `expand: ["buckets"]`，包括已完成任务。按返回的 total_pages 读完全部页。分组只需以下字段，候选任务另用 `tasks_read` 和 `task_comments_list` 回查详情、依赖和最新进度。

```json
["id","project_id","title","priority","done","labels.title","buckets.project_view_id","buckets.title"]
```

在产品根目录运行 `python3 -B <本 Skill 目录>/scripts/board.py Concept`，用已核实的当前阶段代码替换 Concept。通过标准输入传入 JSON。使用结构化传参或带引号的 heredoc，避免拼接任务内容为命令。脚本只读，需要 Python 3.9+ 和 PyYAML。

优先传一个对象，`pages` 为上述查询返回的原始分页对象或按顺序排列的全部页数组，`plan` 为回读的计划映射。检查交接时再传 `delivery`。下面是模拟项目的两个字段，调用时在同一层加入实际 `pages`，不得复制示例结论。

```json
{
  "plan": {
    "pm_id": 42, "stage": "Concept", "number": "P-01",
    "task_ids": {"T1": 101, "T2": 102, "T3": 103},
    "review_task_id": 104
  },
  "delivery": {
    "project_status": "研发中", "stage_status": "进行中",
    "delivered_ids": [101, 102, 103],
    "scope_verified": true, "rules_verified": true,
    "evidence_verified": true, "review_verified": true
  }
}
```

`columns` 按列列出当前阶段常规任务，按优先级降序排列。核对依赖后再选任务。`review` 按计划的评审 ID 单列，改名后仍按 ID 定位。`unclassified` 包含阶段标签缺失、冲突或另有同名评审候选的任务。任务归属不明时先核实，禁止当作常规任务推进。

旧项目可只传原始分页，先做只读分组。无映射时标准标题仅提供候选，不能确认评审身份。回查原计划、任务描述、评论、历史报告和实际成果。核实唯一对应关系后按授权补记，保留旧编号。评审映射缺失、重复、冲突时暂停交接，继续已明确归属的独立工作。

## 评审入口核对

每次常规交付完成后重新读取所有页和计划。先处理未分类、临时追加、取消或调整的任务，核实计划变更依据。不能只截取已完成部分或为通过检查删掉任务。依据实际记录填写 `delivery`，未知项保留未核实。

| 字段 | 核实依据 |
| --- | --- |
| project_status、stage_status | 主页已为「研发中」，本阶段为「进行中」或「待评审」。冲突须回查，不能自动恢复已暂停的流程 |
| delivered_ids | 逐项比对负责人验收、实际成果、归档及应有的远端提交。仅列已交付常规任务 ID，排除验收后仍待推送的任务 |
| scope_verified | 已确认计划、各项任务与实际成果双向覆盖，依赖、到期内容和承接事项无遗漏 |
| rules_verified | 阶段锁定版本、固定来源和适用清单可复核，与本次采用的依据一致 |
| evidence_verified | 逐项核对条件、原始证据及候选修订。到期文档按[文档交付核对](documents.md)复核，未决条件、未复查缺陷、缺失证据均阻止交接。SRR 在评审期间形成 |
| review_verified | 按计划编号、唯一评审任务 ID、所属项目、阶段标签、描述和全部候选核实身份，包括改名后的任务 |

`regular_complete` 仅表示看板分组结果。查看 `review_blockers`，仅当 `can_offer_review` 为真且实际证据一致时，才可以询问是否开始首次评审。脚本不能核实外部事实或授予权限。分页不全或脚本报错时先补核，保留平台现状。工具不可用时按相同条件逐项人工复核。

获授权后局部同步主页的阶段状态为「待评审」、当前节点文字和下一步，回读核查，保留当前阶段。等待负责人明确同意，不能代替评审流程移动或关闭评审任务。已在评审、待验收、整改或暂缓时沿用原继续点。整改交回原常规任务，确需新增时按授权先查重再建项。整改交付后回到原评审复查，不重复启动或新建报告。

## 写入与核实

- 每次写入前回查目标 ID、所属项目、当前列或文档修订。写后回读确认。超时先核对结果，避免重复评论、建项或发文。写入失败时说明未同步内容和恢复方式，不把本地完成说成平台已更新。
- 移列用 `task_bucket_update` 的 `project`、`view`、`bucket`、`task_id`。按核实的列 ID 移动，回读目标视图中的列和 `done`。完成列会联动完成状态，留意重复任务可能重开。评论用 `task_comments_create`，包含实际链接、路径或提交号，保留原有评论。
- 独立任务先在本项目核对标题、目标和已有成果，包括已完成任务。缺失才用 `tasks_create` 创建，写明交付物，复用对应阶段标签。若工具未直接列出，用 `find_action` 核实 `task_labels_create` 参数后通过 `do_action` 关联。回查标签及列，不重建共享标签。
- 按阶段计划、主页索引、任务链接和子树查找交付物。旧项目兼查「01 · 产品需求」等原分类，核对父文档与归档状态，保留原 ID、编号和链接。已有文档先 `fetch`，用 `update_document` 的 `editMode: "patch"` 和唯一匹配的 `findText` 局部更新，保留其他编辑。修订变化或匹配不唯一时先比对，写后回读。
- 确认缺失后按锁定规范选择位置。采用八类方案时，新核心文档直接建在产品主页下，默认按章节维护，按需拆为子文档。用 `create_document` 时标题单列，正文不重复一级标题。回查发布位置与链接，按需补入主页「项目文档」索引，保留路线图。
- Concept 的定位、用户、典型场景、核心需求和产品边界逐步写入同一篇 PRD。采用八类方案时，新建标题为「01 · 产品需求规格说明书」。最后一项编写任务整合全文，逐项核实初始追溯矩阵和风险记录。各任务注明实际文档 ID、修订、章节及链接。
