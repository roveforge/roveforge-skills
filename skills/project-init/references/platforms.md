# 立项执行与核对

## 只读预检

先发现当前会话可用的工具，在讨论产品前独立发起以下轻量查询。查重时复用有效结果，读取完整分页。工具可见不代表服务已连接，读取成功不能证明有写权限。

| 平台 | 连通性与身份检查 | 产品确定后 |
| --- | --- | --- |
| GitHub | 用 `search_repositories` 查询组织 roveforge 下一个已知仓库，检查账号对组织的可见性 | 按 owner/repository 查完整路径，核对稳定数字 ID、可见性、origin 和默认分支。核查私有仓库创建、设置与推送能力。 |
| Outline | 用 `list_collections` 定位「01 · 产品与项目」 | 通过 `fetch` 核对已有根文档的 UUID、所属集、标识和链接，结合文档树及搜索检查已归档条目。 |
| Vikunja | 用 `projects_list` 请求一页最少字段 | 按 ID、全名、归档状态和互链查重。核对视图、任务与共享标签，不使用 Inbox 作为产品看板。 |

按实际结果区分未提供工具、认证失败、权限不足、超时、成功但无匹配。工具缺失时重新发现一次；瞬时错误可重试一次只读调用。登录或扩大权限先说明原因，不自动改配置。没有实际调用不能报告连接失败。返回空列表仅说明可见范围内无结果。无法查重、结果不完整或已有 ID 无法访问时阻止对应创建。现有项目归属不明、已归档、仓库公开或出现错链时先核对，不自动恢复、改可见性或换绑。

本地检查 `.agents/skills/`、锁文件和来源仓库中相应的 SKILL.md。脚本依赖缺失时先报告，仍可只读核对现有资料。当前目录是其他仓库的子目录或存在异常 Git 元数据时，先核实边界。写入受保护的 .git、.agents 或锁文件要在预览中注明可能需要额外授权。执行时仅针对用户已确认的具体命令使用环境提供的审批机制。遇沙箱拦截，说明原因并按机制申请该操作；被拒后不绕过、不反复请求，不修改全局审批、目录权限或沙箱配置。

逐项检查下表中的能力。比对项目内安装的正文、引用文件和脚本、`skills-lock.json` 与可信来源，核实能否执行当前计划要求的操作。先按[计划与映射](concept.md)检查阶段记录和适用规范，再生成预览。

| 核查对象 | 受限时可以继续 | 暂停 |
| --- | --- | --- |
| project-work | 独立文档工作、项目复核 | 标准任务推进和交付 |
| project-docs 或阶段规范 | 需求讨论、技术研究、开发 | 正式文档质量验收及依赖它的批准 |
| project-review | 日常任务与单项验收 | 阶段批准和转换 |
| git-commit | 开发、测试、纯在线文档交付 | 提交和推送，含首次交付 |

## 确认后记录身份与资源

在产品目录运行 `python3 -B <本 Skill 目录>/scripts/project.py save --confirmed`，通过标准输入传入 JSON。首次写入包含已确认的 name、slug、date。此后每核实一个资源就立即用同一身份和新增 ID 再次调用，**不要等整个平台配置完毕**。已有值自动保留，不传凭据或临时状态。计划中的仓库名不代表仓库已创建。

| 核实对象 | 保存到 project.yaml 的输入字段 | 仅本次渲染时传给 plan.py |
| --- | --- | --- |
| Outline 产品主页 | outline_id，文档 UUID | outline_url，实际网页链接 |
| Vikunja 项目 | pm_id，正整数 | pm_url，实际项目入口 |
| Vikunja 手动看板 | view_id，正整数，核对其所属 pm_id | 无 |
| GitHub 仓库 | github_id，正整数 repository ID | github_url，核实的仓库主页 |

例：首次传 `{"name":"RoveForge Demo","slug":"demo","date":"2026-12-22"}`，核实项目后传同一身份加 `"pm_id":42`，核实视图后再加 `"view_id":7`。示例 ID 不可用于真实项目。脚本按 schema_version 1 保存到 .roveforge/project.yaml，缺失 ID 为 null。读取用 `project.py inspect`。若记录冲突或写入未成功，保留已知 ID 和链接，先处理冲突再继续受影响的创建。用户仅同意部分无元数据操作时，以本次报告提供恢复依据。

这些 ID 用于重定位。标签、列、任务等子资源由项目和视图定位后逐项回查，不保存动态状态。一次写入超时后先查实际资源，不能因 ID 为空就再次创建。

## 确认后按依赖推进

1. **仓库**　新建用计划的 `github` 参数，对组织和 `private=true` 做最终核对。创建空仓库，不添加 License 或默认文件。回读即保存 github_id。读取实际仓库元数据，将核实的网页地址作为 `github_url` 传回脚本。授权范围包含设置变更时，关闭 Issues、Wiki。若连接缺少设置工具，有已授权的 GitHub CLI 可用时，使用 `gh repo edit roveforge/<仓库名> --enable-issues=false --enable-wiki=false`。没有可用工具时报告缺项。保持已有仓库的其他设置。
2. **Vikunja 项目**　用 `vikunja.title` 和 `description` 创建独立项目，正文按 Markdown 传送。核实项目 ID 后立即保存 pm_id，取得并核实项目网页入口，补充 `pm_id` 和 `pm_url`。不要将 API 地址或看板列 ID 作为项目链接或 ID。按下节配置视图、列和标签。
3. **Outline 主页**　只在确认缺失时将 `outline` 和实际 `collectionId` 传给 `create_document`，不设父文档，不另加一级标题。核实已发布、Mermaid 五阶段图和初始状态，保存 outline_id 并传入 `outline_url`。已有主页时脚本返回 `outline: null`，按实际进展局部补项。主页、计划、任务状态冲突先回查。
4. **计划与任务**　按授权安装并核对依赖。按[计划与映射](concept.md)建立或复用 LOG 中的 Concept 计划，回填主页索引，按计划逐项建任务并回写 ID。
5. **互链**　再次生成计划。把 `vikunja.description` 中缺失的入口补进项目描述，Outline 主页链接到 GitHub 和 Vikunja，GitHub README 链接到 Outline 和 Vikunja。已有资源先重读内容和修订，仅合并缺项。Outline 按原文局部修补，Vikunja 只更新描述字段。并发改动或错链先查清。依赖未就绪时保留缺项，不发布猜测链接或模板变量。
6. **本地交付**　将实际可用名称传入 `installed`。使用最新计划的 `files` 生成文件。README 和 AGENTS 可独立生成，仅列已核实的入口。已有文件只补缺失链接、项目 ID 或已安装规则，逐项比对后修改，不重复追加，不移除暂时无法核实的入口，保留用户正文。复核 `.gitignore` 后再考虑提交。

以上字段是预览计划，不要把整份 JSON 提交给任一平台。单个平台失败不妨碍其他已授权的独立步骤。每步保留准确的资源 ID、链接和操作结果供本次复查及最终报告使用。

## 看板、标签和任务

- 用 `project_views_list` 查找该项目的手动 Kanban 视图，确认归属后立即保存 view_id，再用 `buckets_list` 读取列。未直接提供的操作通过 `find_action` 确认权限及参数，用 `do_action` 调用，如 `project_views_create`、`buckets_create`、`buckets_update`、`project_views_update`、`task_labels_create`。
- 按 `columns` 顺序配置。新建项目可复用初始空列并改名，保留相应位置和限制。检查默认列指向「待办」、完成列指向「已完成」。缺列才新增，已有项目不删除多余列、不搬动现有任务。额外列或自动分组不兼容时列为差异。
- 全局按完整标题精确复用 `labels`，保留共享标签原色，新增时使用六位色值。多个同名候选先确认。`tasks` 的 `column` 和 `label` 是名称，调用时解析为真实 ID。
- 按计划编号和任务映射查重。仅新建已确认缺失的 Concept 任务，使用 `tasks_create` 传入项目 ID、标题和完整描述，富文本读写均用 `format: "markdown"`。缺标签关联时用 `task_labels_create` 传 `task` 与 `label_id`。回读新任务在该视图中的列，必要时仅对刚创建且未推进的任务用 `task_bucket_update` 传 `project`、`view`、`bucket`、`task_id`。
- 初次建成核实四列、五个阶段标签，以及四个各出现一次的待办任务均关联 Concept。立项时不执行评审、不自动验收、不生成后续阶段任务。

## 当前目录和交付

- 在当前目录，对全新工程用 `git init -b main`。复用已有仓库时核对根路径和分支，不重置、不强行改名。仅当 `origin` 缺失且已确认目标时，添加仓库返回的克隆地址。
- 对已发布、本地缺少且获准安装的依赖，从产品根目录逐个运行 `npx skills@latest add roveforge/roveforge-skills --skill git-commit --agent codex --copy`，按上表替换名称。只使用项目范围，保留 `project-init`，不自动升级、卸载或覆盖已有 Skill。核查实际安装内容、来源、兼容性和安装器生成的锁文件，缺锁定信息要报告，不手写版本或校验值。与预览不一致时暂停受影响步骤。
- 只有本次授权明确包含提交时才提交，遵循现有 `git-commit` 规范。核对暂存区，逐项暂存本次文件，排除无关改动、采集数据与敏感信息。已授权推送才推送，远端不为空时先核对历史，禁止强推。首次推送后核验默认分支和远端文件，必要时按授权调整默认分支到 `main`。
- 逐个回读资源以核对主页发布位置与五阶段图、任务标签及列、仓库私有性、默认分支和功能开关。确认三个入口互通，当前目录的文件、安装状态与报告一致。

## 完成判定

执行或复查后，运行 `python3 -B <本 Skill 目录>/scripts/report.py`，通过标准输入传入本次核实的 JSON。脚本只读，返回 `status`、阻塞项 `blocking`、非阻塞待办 `follow_up` 和暂停的能力 `paused`。不要把预览计划、缓存中的 ID 或上次报告直接当作核实结果。

| 必需字段 | 填 true 的条件 |
| --- | --- |
| github_private | 目标仓库存在且为私有 |
| outline | 主页已发布，五阶段路线图、项目状态、当前阶段、阶段状态和下一步与实际进度吻合 |
| concept_plan | 主页可到达唯一的 Concept 计划，目标、交付位置、判据、负责人、确认依据和锁定情况已逐项回读 |
| rules_verified | 已核对计划中锁定的版本、固定来源及全部适用清单。仅确认 project-docs 尚未发布且计划明确未锁定时，false 列待办，仍暂停正式验收 |
| vikunja | 看板、四列、五阶段标签和四项初始任务已核实，保留实际进度 |
| links | 元数据 ID 和三方互链指向同一产品 |
| local | 本地 Git、origin 和基础文件正确 |
| first_push | 已核实远端默认分支包含首次立项提交。后续本地改动单独报告 |

必需项未完成填 false，未核实填 null。另传以下实际结果：

- `has_issues` 和 `has_wiki` 沿用 GitHub 返回值。true 表示仍开启，false 表示已关闭，未知填 null。目标仍为关闭，仅在获授权后调整。未关闭或无法核实只列待办。
- `task_ids` 为计划和看板双向回读一致的三个常规任务 ID 对象，键为 T1、T2、T3。评审任务单传 `review_task_id`。四个 ID 均为不同的正整数，缺项保留未知。
- `skills` 分别填写 `project-work`、`project-docs`、`project-review`、`git-commit` 的状态。已验证可用为 `installed`，核实来源尚未发布为 `unpublished`（非阻塞），已发布但缺失为 `missing`，不兼容为 `incompatible`，未核实填 null。连接失败不能推断未发布。`plan.py` 的 `missing_skills` 仅表示未列为可用。

已存在首次提交时核对目标仓库、远端默认分支历史及文件，避免重复提交或推送。只读复核也可判为「立项完成」。缺少提交或推送授权且尚未交付时报告「部分完成」。可选待办不触发新一轮初始化或审批。若后续补办失败，说明具体操作和原因。

## 目录改名

仅在用户明确选择改名并确认执行后，作为最后一步，在原项目根目录运行 `python3 -B <本 Skill 目录>/scripts/project.py rename --confirmed`。标准输入使用预览中的原始绝对路径和标识，例如 `{"root":"/work/roveforge-test","slug":"waveport"}`。改名只影响本地目录，脚本重新核对目标并使用支持 `--no-copy` 的 GNU mv。涉及父目录写入时按环境要求申请权限。

成功后以返回的 `root` 为准，提示下次从新路径打开项目，停止在旧路径操作。失败时核对实际路径，报告改名待办，不覆盖、合并、复制或重建目录，不重跑已完成的立项操作。
