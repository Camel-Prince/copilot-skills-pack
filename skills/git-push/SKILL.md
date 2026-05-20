---
name: git-push
description: "Use when: performing a git push, committing and pushing changes, staging and pushing local edits, or when asked to 'git push' / 'push to GitHub'. Runs git status, stages all changes, auto-generates a commit message summarizing the diff, and pushes to origin."
argument-hint: "Optional extra context for the commit message (e.g., 'fix login bug')"
user-invocable: true
---

# Git Push Workflow

## When to Use
- User says "git push" / "push" / "提交推送" / "push 一下"
- After edits are complete and need to be pushed to remote
- When user wants to commit all current changes without specifying a message

## Procedure

### 1. Check Status
Run `git status` to understand what has changed:
- Note which files are modified, new, or deleted
- Check for untracked files that should be staged

### 2. Review the Diff (if needed)
If the changes are non-trivial, run `git diff --stat` (or `git diff` for details) to understand the scope of changes before writing a commit message.

### 3. Stage All Changes
```
git add -A
```

### 4. Generate Commit Message
Summarize the changes into a concise commit message following these rules:
- Written in Chinese (简体中文) to match project conventions
- Format: `<动作><对象>：<简短说明>` or a plain summary sentence
- Keep it under 72 characters
- If an argument was provided by the user, incorporate it as context
- Do NOT use generic messages like "update files" or "fix stuff"

Good examples:
- `更新成员邮箱，补全 TODO 条目`
- `修复 notify.py 中 TODO 邮箱跳过逻辑`
- `新增组会变更自动通知 workflow`

### 5. Commit
```
git commit -m "<generated message>"
```

### 6. Push
```
git push origin main
```
(Use the current branch if not on main: `git push origin $(git branch --show-current)`)

### 7. Confirm
Report the commit hash and pushed branch to the user.

## Edge Cases
- **Nothing to commit**: Report "工作区干净，无需提交" and skip.
- **Untracked files that look like build artifacts**: Stage them only if they are not covered by `.gitignore`.
- **Merge conflicts or push rejection**: Report the error, do not force-push without explicit user confirmation.
- **Sensitive data detected** (passwords, tokens in diff): Alert the user immediately and do NOT push.
