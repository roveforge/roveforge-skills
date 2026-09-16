---
name: git-commit
description: '执行 Git 提交，包括分析 Conventional Commits 类型、智能暂存和生成提交消息。适用于用户要求提交改动、创建 Git commit，或提到“/commit”的场景。支持：(1) 根据改动自动判断类型和作用域，(2) 根据 diff 生成 Conventional Commit 消息，(3) 交互式提交并允许覆盖类型、作用域或描述，(4) 按逻辑变更智能分组和暂存文件'
license: MIT
allowed-tools: Bash
---

# 使用 Conventional Commits 创建 Git 提交

## 概述

按照 Conventional Commits 规范创建标准化、语义明确的 Git 提交。分析实际 diff，以确定合适的类型、作用域和提交消息。

## Conventional Commit 格式

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

`scope` 是可选项；没有明确作用域时，省略整个 `(<scope>)`，例如 `fix: handle empty response`。

## 提交类型

| 类型       | 用途                         |
| ---------- | ---------------------------- |
| `feat`     | 新功能                       |
| `fix`      | Bug 修复                     |
| `docs`     | 仅修改文档                   |
| `style`    | 格式或样式修改，不影响逻辑   |
| `refactor` | 代码重构，不增加功能或修复   |
| `perf`     | 性能优化                     |
| `test`     | 新增或更新测试               |
| `build`    | 构建系统或依赖项变更         |
| `ci`       | CI 或相关配置变更            |
| `chore`    | 维护或其他杂项               |
| `revert`   | 撤销已有提交                 |

## 破坏性变更

```
# 在类型或作用域后添加感叹号
feat!: remove deprecated endpoint

# 使用 BREAKING CHANGE 页脚
feat: allow config to extend other configs

BREAKING CHANGE: `extends` key behavior changed
```

## 工作流程

### 1. 分析 Diff

```bash
# 如果已有文件被暂存，则查看暂存区 diff
git diff --staged

# 如果暂存区为空，则查看工作区 diff
git diff

# 同时检查状态
git status --porcelain
```

### 2. 暂存文件（如有需要）

如果暂存区为空，或者需要以不同方式组织改动：

```bash
# 暂存指定文件
git add path/to/file1 path/to/file2

# 按模式暂存
git add *.test.*
git add src/components/*

# 交互式暂存
git add -p
```

**绝不能提交敏感信息**，例如 `.env`、`credentials.json` 或私钥。

### 3. 生成提交消息

分析 diff，并确定：

- **类型（Type）**：这是什么类型的改动？
- **作用域（Scope）**：影响了哪个区域或模块？
- **描述（Description）**：必须使用英文，在标题中简洁概括改了什么，使用现在时和祈使语气，少于 72 个字符

使用 **What / Why / How** 作为固定的正文结构。只要生成正文，就使用对应的英文标记明确各部分：

- **`[What]`**：说明改了什么行为，补充标题无法完整表达的修改前后差异
- **`[Why]`**：说明为什么需要修改，包括原有问题、需求背景或设计动机
- **`[How]`**：说明关键实现方式、约束或设计取舍，不要逐项复述 diff

必要时还可以说明兼容性、配置、接口、数据、用户行为等影响，或记录有助于理解提交的重要验证结果。

提交标题中的 Description 必须使用英文；`[What]`、`[Why]` 和 `[How]` 的正文内容必须使用中文。`[What]` 和 `[Why]` 的标记及其内容必须写在同一行，并尽可能各用一个简洁的中文句子表达清楚。`[How]` 只有一个要点时也写在同一行；包含多个独立要点或步骤时，将 `[How]` 单独成行，并在下面使用 `-` 列表逐点说明，每一点使用简洁的中文。正文应避免重复标题、罗列文件名、机械复述 diff 或记录无关的实现细节。对于含义已经十分明确的小型提交，可以完全省略正文；如果生成正文，则三个部分都必须存在且不能为空。不要为了填充结构而编造信息。

示例：

```text
fix(auth): handle login after token expiration

[What] 允许用户在访问令牌过期后重新完成身份认证。
[Why] 旧会话会重复使用过期令牌，导致后续认证请求持续失败。
[How]
- 在每次认证请求前检查令牌有效性。
- 发现令牌过期时清理旧会话。

Closes #123
```

### 4. 执行提交

```bash
# 单行提交消息
git commit -m "<type>(<scope>): <description>"

# 包含正文或页脚的多行提交消息
git commit -m "$(cat <<'EOF_MESSAGE'
<type>(<scope>): <description>

<optional body>

<optional footer>
EOF_MESSAGE
)"
```

## 最佳实践

- 每次提交只包含一个逻辑变更
- 使用现在时：使用“add”，而不是“added”
- 使用祈使语气：使用“fix bug”，而不是“fixes bug”
- 提交标题中的 description 必须使用英文
- 引用 Issue：`Closes #123`、`Refs #456`
- 描述应少于 72 个字符
- 有正文时必须使用 `[What]`、`[Why]`、`[How]` 明确标注各部分，正文内容必须使用中文
- `[What]` 和 `[Why]` 必须各自在同一行用一个简洁的中文句子表达清楚
- `[How]` 只有一个要点时在同一行用中文说明；超过一个要点时单独成行，并使用 `-` 列表逐点用中文说明
- 不要为了满足 What / Why / How 结构而生成重复、空泛或可直接从 diff 看出的内容

## Git 安全协议

- **绝不能**修改 Git 配置
- 未经用户明确要求，**绝不能**运行破坏性命令，例如 `--force` 或 hard reset
- 除非用户明确要求，否则**绝不能**使用 `--no-verify` 跳过 hooks
- **绝不能**向 `main` 或 `master` 分支执行 force push
- 如果提交因为 hooks 失败，应修复问题并创建新的提交，不要 amend
