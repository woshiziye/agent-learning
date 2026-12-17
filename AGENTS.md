# Agent 提交流程

本文件适用于整个仓库。所有进入 `main` 的改动都必须通过 GitHub Pull Request（PR）合并，包括文档和小修正。即使有管理员权限，也不得向 `main` 直接推送或强制推送，不得绕过分支保护。

## 提交改动

1. 运行 `git status --short --branch` 检查当前分支和未提交的改动，保留用户已有的工作。
2. 新任务先运行 `git fetch origin`，再从最新的 `origin/main` 创建任务分支，例如 `git switch --no-track -c docs/update-guide origin/main`。继续已有 PR 时，使用该 PR 的源分支。
3. 在任务分支上修改并验证。只暂存本次任务涉及的文件，用 `git diff --cached` 核对内容后再提交。
4. 有写入权限时可以直接推送非 `main` 分支。推送前再次确认分支名，明确指定远端目标分支，例如 `git push -u origin docs/update-guide`。示例中的分支名应替换为实际任务分支名。
5. 在 GitHub 创建 PR，源分支为任务分支，目标分支为 `main`。说明改动目的、主要变更和验证结果。已有对应 PR 时，推送到原分支更新该 PR。
6. 核对 PR 的目标分支和文件差异，向用户返回 PR 链接。用户只要求提 PR 时，保持 PR 打开，不自行合并。

若推送或创建 PR 失败，保留任务分支和提交，说明阻塞原因。不得改为直推 `main` 或关闭分支保护。
