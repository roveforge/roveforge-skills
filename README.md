# RoveForge Skills

面向 RoveForge 开发工作流的 Agent Skills 集合，可在 Codex 等兼容 Agent Skills 的工具中使用。

## 可用 Skills

| Skill | 说明 |
| --- | --- |
| [`git-commit`](skills/git-commit/SKILL.md) | 分析 Git 改动、组织暂存内容，并生成结构化的 Conventional Commit 消息。标题 Description 使用英文，正文通过中文 `[What]`、`[Why]`、`[How]` 说明改动。 |

## 仓库结构

```text
roveforge-skills/
├── skills/
│   └── git-commit/
│       └── SKILL.md
├── LICENSE
└── README.md
```

## 安装

### 从 GitHub 安装到 Codex 项目

仓库发布到 GitHub 后，在目标项目根目录运行：

```bash
npx skills@latest add RoveForge/roveforge-skills \
  --skill git-commit \
  --agent codex \
  --copy
```

Skill 将安装到目标项目的：

```text
.agents/skills/git-commit/
```

### 从本地仓库安装

```bash
npx skills@latest add /path/to/roveforge-skills \
  --skill git-commit \
  --agent codex \
  --copy
```

建议在单独的测试项目中验证安装，不要把安装副本写回本仓库。

## 使用

在 Codex 中显式调用：

```text
$git-commit
```

也可以直接提出匹配该 Skill 的请求，例如：

```text
帮我分析当前改动并创建提交。
```

`git-commit` 生成的消息示例：

```text
fix(auth): handle login after token expiration

[What] 允许用户在访问令牌过期后重新完成身份认证。
[Why] 旧会话会重复使用过期令牌，导致后续认证请求持续失败。
[How]
- 在每次认证请求前检查令牌有效性。
- 发现令牌过期时清理旧会话。
```

## 开发约定

- 每个 Skill 放在 `skills/<skill-name>/` 下。
- 每个 Skill 必须包含 `SKILL.md`。
- Skill 名称使用小写字母、数字和连字符。
- 修改 Skill 后应执行结构校验，并在隔离的临时 Git 仓库中验证实际行为。
- 不要在测试过程中自动 push，也不要使用真实凭据测试敏感信息检测。

## 来源说明

`git-commit` 最初基于 GitHub `awesome-copilot` 仓库中的同名 Skill，随后进行了中文化和工作流定制，包括：

- 提交标题 Description 强制使用英文；
- 使用中文 `[What]`、`[Why]`、`[How]` 组织正文；
- 修正 Conventional Commit scope 格式；
- 补充正文简洁性和多要点格式规则。

原始项目：<https://github.com/github/awesome-copilot>

## License

本项目采用 [MIT License](LICENSE)。原始 `git-commit` Skill 的版权声明保留在许可证中。
