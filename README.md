# RoveForge Skills

面向 RoveForge 产品研发的 Codex Skills，按项目安装，可独立使用。

## 可用 Skills

| Skill | 用途 | 调用示例 |
| --- | --- | --- |
| [`project-init`](skills/project-init/SKILL.md) | 新建或恢复产品项目，关联三方资源、Concept 计划、验收规范与任务 | `$project-init 先预览立项计划` |
| [`project-work`](skills/project-work/SKILL.md) | 推进日常任务，核对文档验收范围、交付结果和阶段评审条件 | `$project-work 推荐下一项任务` |
| [`project-docs`](skills/project-docs/SKILL.md) | 编写和审查研发文档，核对版本、证据和批准基线 | `$project-docs 只读审查当前 PRD` |
| [`project-review`](skills/project-review/SKILL.md) | 复核阶段交付、跟踪整改、归档批准基线并规划下一阶段 | `$project-review 只读核对目前能否开始阶段评审` |
| [`git-commit`](skills/git-commit/SKILL.md) | 按逻辑分组改动，创建符合 Conventional Commits 规范的提交 | `$git-commit 只提交这次修复和测试` |

`project-docs` 提供[八类文档的编写指南和验收清单](skills/project-docs/SKILL.md)、标准模板、正反例和只读检查工具。按[阶段计划](skills/project-docs/references/common/standards.md)选择实际需要的内容，既有阶段沿用锁定版本。缺少指定依据时，正式验收保持未核实。

从[产品需求示例](skills/project-docs/references/prd/examples.md)了解 Concept 交付，或跟随[桌面状态灯演练](skills/project-docs/references/common/trial.md)核对实验、设计、接口、测试、管理记录、评审和手册。检查工具复核记录完整性，实际证据与负责人决定需另行核实。

## 快速安装

在目标项目根目录打开终端，运行以下命令后再选择要安装的 Skill。

```bash
npx skills@latest add roveforge/roveforge-skills
```

用方向键移动，空格勾选一个或多个 Skill，回车确认。安装范围选 **Project**，确认安装摘要中包含 Codex，再完成安装。

如需预先指定 Skill 和目标 Agent，可在命令末尾加上 `--skill project-init --agent codex`。

## 来源与许可

本项目采用 [MIT 许可证](LICENSE)。`git-commit` 改编自 [GitHub Awesome Copilot](https://github.com/github/awesome-copilot) 的同名 Skill。
