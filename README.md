# RoveForge Skills

面向 RoveForge 产品研发的 Codex Skills，按项目安装，可独立使用。

## 可用 Skills

| Skill | 用途 | 调用示例 |
| --- | --- | --- |
| [`project-init`](skills/project-init/SKILL.md) | 新建或恢复产品项目，关联 GitHub、Outline 和 Vikunja | `$project-init 先预览立项计划` |
| [`git-commit`](skills/git-commit/SKILL.md) | 按逻辑分组改动，创建符合 Conventional Commits 规范的提交 | `$git-commit 只提交这次修复和测试` |

## 快速安装

在目标项目根目录运行以下命令。将 `--skill` 后的名称换成上表中需要的 Skill 即可。

```bash
npx skills@latest add roveforge/roveforge-skills --skill project-init --agent codex --copy
```

安装位置为 `.agents/skills/`。在同一目录打开 Codex，输入上表中的调用示例。

## 来源与许可

本项目采用 [MIT 许可证](LICENSE)。`git-commit` 改编自 [GitHub Awesome Copilot](https://github.com/github/awesome-copilot) 的同名 Skill。
