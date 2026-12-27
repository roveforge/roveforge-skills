# 看板与归档

## 读取看板

1. 用 Outline `fetch` 回查 `outline.document_id`，核对主页、互链、当前阶段与路线图。阶段代码为 Concept、PoC、Design、EVT、DVT。冲突时不推断阶段。
2. 用 Vikunja `projects_read`、`project_views_list` 和 `buckets_list` 核对 `vikunja.project_id` 与 `kanban_view_id`、手动看板的四列、默认列和完成列。Vikunja 富文本读写用 `format: "markdown"`。
3. `tasks_list` 使用 `filter: "project_id = <项目数字 ID>"` 和 `expand: ["buckets"]`，包括已完成任务。按返回的 total_pages 读完全部页。分组只需以下字段，候选任务另用 `tasks_read` 和 `task_comments_list` 回查详情、依赖和最新进度。

```json
["id","project_id","title","priority","done","labels.title","buckets.project_view_id","buckets.title"]
```

在产品根目录运行 `python3 -B <本 Skill 目录>/scripts/board.py Concept`，用已核实的当前阶段代码替换 Concept。标准输入传入上述查询返回的原始分页 JSON 对象，多个分页按顺序组成 JSON 数组。通过结构化传参或带引号的 heredoc 传递数据，避免拼接任务内容为命令。脚本只读，需要 Python 3.9+ 和 PyYAML。

输出按列列出当前阶段常规任务，按优先级降序排列。核对实际依赖后再选任务。`review` 单列标准的「完成产品定义阶段评审」等阶段评审项。`unclassified` 为阶段标签缺失或冲突的任务。`regular_complete` 只反映看板分组结果。核对非标准评审标题、未分类任务和已通过但尚未交付的记录后再判断是否可以评审。脚本无法运行时可按同样规则只读核对。分页不全、看板范围不明或状态不一致时先回查，不能据此宣告完成。

## 写入与核实

- 每次写入前回查目标 ID、所属项目、当前列或文档修订。写后回读确认。超时先核对结果，避免重复评论、建项或发文。写入失败时说明未同步内容和恢复方式，不把本地完成说成平台已更新。
- 移列用 `task_bucket_update` 的 `project`、`view`、`bucket`、`task_id`。按核实的列 ID 移动，回读目标视图中的列和 `done`。完成列会联动完成状态，留意重复任务可能重开。评论用 `task_comments_create`，包含实际链接、路径或提交号，保留原有评论。
- 独立任务先在本项目核对标题、目标和已有成果，包括已完成任务。缺失才用 `tasks_create` 创建，写明交付物，复用对应阶段标签。若工具未直接列出，用 `find_action` 核实 `task_labels_create` 参数后通过 `do_action` 关联。回查标签及列，不重建共享标签。
- 按阶段计划、主页索引、任务链接和子树查找交付物。旧项目兼查「01 · 产品需求」等原分类，核对父文档与归档状态，保留原 ID、编号和链接。已有文档先 `fetch`，用 `update_document` 的 `editMode: "patch"` 和唯一匹配的 `findText` 局部更新，保留其他编辑。
- 确认缺失后按锁定规范选择位置。采用八类方案时，新核心文档直接建在产品主页下，默认按章节维护，按需拆为子文档。用 `create_document` 时标题单列，正文不重复一级标题。回查发布位置与链接，按需补入主页「项目文档」索引，保留路线图。
- Concept 的定位、用户、典型场景、核心需求和产品边界逐步写入同一篇 PRD。采用八类方案时，新建标题为「01 · 产品需求规格说明书」。最后一项编写任务整合全文，逐项核实初始追溯矩阵和风险记录。各任务注明实际文档 ID、修订、章节及链接。
