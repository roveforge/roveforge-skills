# RoveForge Skills

面向 RoveForge 开发工作流的 Agent Skills 集合，可在 Codex 等兼容 Agent Skills 的工具中使用。

## 可用 Skills

| Skill | 说明 |
| --- | --- |
| [`git-commit`](skills/git-commit/SKILL.md) | 分析 Git 改动、组织暂存内容，并生成结构化的 Conventional Commit 消息。标题 Description 使用英文，正文通过中文 `[What]`、`[Why]`、`[How]` 说明改动。 |
| [`project-init`](skills/project-init/SKILL.md) | 在当前目录引导 RoveForge 产品立项。先预览，确认后建立并关联 Outline 主页、Vikunja 看板、GitHub 私有仓库与本地工程。仅显式调用。 |

## 仓库结构

```text
roveforge-skills/
├── skills/
│   ├── git-commit/
│   └── project-init/
├── tests/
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

### 产品立项

在新产品的根目录执行以下命令，把路径换为本地 Skills 仓库的实际路径。远端已发布此 Skill 时也可将路径换为 `roveforge/roveforge-skills`。

```bash
npx skills@latest add /path/to/roveforge-skills --skill project-init --agent codex --copy
```

在该目录打开 Codex，输入 `$project-init`。V1.3 使用 Python 3.9+ 和 PyYAML。向导先探测本地环境和三个平台，展示增量预览。首次提交和推送需在预览中明确授权。受保护目录的写入按具体操作申请权限。

- 首次体验可输入「`$project-init` 根据刚才的讨论生成预览，先不创建资源」。
- 可用临时目录名开始。预览时可选择保留原名，或明确同意在最后一步改为与仓库同名的 `roveforge-<产品标识>`。改名需要支持 `--no-copy` 的 GNU mv，目标已存在时保留原名。改名后从新路径打开项目。
- 确认执行后，`.roveforge/project.yaml` 记录产品名称、标识、立项日期和已核实的资源 ID。每完成一项即保存。README 和 AGENTS 先列出已核实的入口，后续增量补齐。
- 再次调用会按 ID 复查，避免重复创建。旧项目没有元数据时可以输入「`$project-init` 继续上次立项，已有主页为〈链接〉，先只核对差异」。关联前会请你确认。

复核时按[完成判定](skills/project-init/references/platforms.md#完成判定)区分必需项和后续待办。仅剩关闭 GitHub Issues、Wiki 或等待 Skill 发布时，报告「立项完成」并列出待办，无需再确认跳过。已发布但安装失败的依赖仍需补齐。即使 `project-review` 尚未发布，也保留阶段评审任务。

### Git 提交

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
- 使用 `python3 -B -m unittest discover -s tests -v` 在临时项目中检查立项预览和模板，不访问在线服务。

## 来源说明

`git-commit` 最初基于 GitHub `awesome-copilot` 仓库中的同名 Skill，随后进行了中文化和工作流定制，包括：

- 提交标题 Description 强制使用英文；
- 使用中文 `[What]`、`[Why]`、`[How]` 组织正文；
- 修正 Conventional Commit scope 格式；
- 补充正文简洁性和多要点格式规则。

原始项目：<https://github.com/github/awesome-copilot>

## License

本项目采用 [MIT License](LICENSE)。原始 `git-commit` Skill 的版权声明保留在许可证中。
