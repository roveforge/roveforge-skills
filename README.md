# RoveForge Skills

面向 RoveForge 产品研发的 Codex Skills，按项目安装，可独立使用。

## 可用 Skills

| Skill | 用途 | 调用示例 |
| --- | --- | --- |
| [`project-init`](skills/project-init/SKILL.md) | 新建或恢复产品项目，关联 GitHub、Outline 和 Vikunja | `$project-init 先预览立项计划` |
| [`project-work`](skills/project-work/SKILL.md) | 继续日常任务，归档成果，验收通过后交付 | `$project-work 推荐下一项任务` |
| [`project-docs`](skills/project-docs/SKILL.md) | 编写和审查研发文档，核对版本、证据和批准基线 | `$project-docs 只读审查当前 PRD` |
| [`git-commit`](skills/git-commit/SKILL.md) | 按逻辑分组改动，创建符合 Conventional Commits 规范的提交 | `$git-commit 只提交这次修复和测试` |

`project-docs` 提供[通用规范](skills/project-docs/references/common/standards.md)、只读检查工具和 [PRD 专用指南](skills/project-docs/references/prd/guide.md)。Concept 的三项常规任务可共同完善一篇 PRD，用[模板](skills/project-docs/references/prd/template.md)起草，按[清单](skills/project-docs/references/prd/checklist.md)核对每条需求、初始追溯和风险。其他七类专用模块待补充。既有阶段沿用锁定的规范，缺少指定依据时正式验收保留为未核实。

## 快速安装

在目标项目根目录打开终端，运行以下命令后再选择要安装的 Skill。

```bash
npx skills@latest add roveforge/roveforge-skills
```

用方向键移动，空格勾选一个或多个 Skill，回车确认。安装范围选 **Project**，确认安装摘要中包含 Codex，再完成安装。

如需预先指定 Skill 和目标 Agent，可在命令末尾加上 `--skill project-init --agent codex`。

## 来源与许可

本项目采用 [MIT 许可证](LICENSE)。`git-commit` 改编自 [GitHub Awesome Copilot](https://github.com/github/awesome-copilot) 的同名 Skill。
