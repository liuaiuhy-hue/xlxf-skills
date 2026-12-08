# 多 Agent 共用配置指南（写一份，全平台通用）

核心原则：**单一真理源（Single Source of Truth）**。
- 所有规则、目录地图、红线只维护一份——根目录的 **`AGENTS.md`**。
- 其他 AI 工具专属入口文件全部做成 **3 行极简薄壳**，只负责把工具引导去读 `AGENTS.md` 和 `NOW.md`，绝不把长规则复制成三四份（防止改了一处、另一处过时打架）。

---

## 各主流 Agent 入口映射表

| AI 工具 | 自动读取的规则文件 | Skill 存放路径 | 是否需要额外薄壳 |
| :--- | :--- | :--- | :--- |
| **Antigravity（反重力）** | `AGENTS.md` 与 `GEMINI.md` | `.agents/skills/<name>/` | 可选（原生已读 `AGENTS.md`；配 3 行 `GEMINI.md` 更稳） |
| **Gemini CLI** | `GEMINI.md` | `.agents/skills/<name>/` | 需要 `GEMINI.md` 薄壳 |
| **Claude Code** | `CLAUDE.md` | `.claude/skills/<name>/` | 需要 `CLAUDE.md` 薄壳 |
| **Cursor** | `.cursor/rules/*.mdc`（旧版 `.cursorrules`） | `.agents/skills/` 或 `.cursor/rules/` | 需要 `.cursor/rules/core.mdc` 薄壳 |
| **OpenAI Codex / OpenCode** | `AGENTS.md` | `.agents/skills/<name>/` | 无需（原生直读 `AGENTS.md`） |

---

## 薄壳文件内容模板（直接复制创建）

### 1. `GEMINI.md`（给 Antigravity / Gemini CLI）

```markdown
先读 [AGENTS.md](AGENTS.md)，再读 [NOW.md](NOW.md)。
所有工作规则、目录地图、控 Token 规范、红线与完工交接要求，一律以 `AGENTS.md` 为唯一准绳。
```

### 2. `CLAUDE.md`（给 Claude Code）

```markdown
开工前必须先读 @AGENTS.md 和 @NOW.md 。
所有工作规则、目录地图、控 Token 规范、红线与完工交接要求，一律以 `AGENTS.md` 为唯一准绳。
```

### 3. `.cursor/rules/core.mdc`（给 Cursor）

```markdown
---
description: 个人知识库核心防失忆规则入口（始终生效）
alwaysApply: true
---

开工前必须先读取根目录的 `AGENTS.md` 和 `NOW.md`。
所有工作规则、目录地图、控 Token 规范、红线与完工交接要求，一律以 `AGENTS.md` 为唯一准绳；完成任务后务必在 `NOW.md` 顶部写入 3 行交接。
```

---

## 多工具共用 Skills 的最佳实践

如果用户同时在 **Antigravity** 和 **Claude Code** 里打开同一个知识库，不想把 Skill 复制两份：
1. 把所有 Skill 统一存放在标准目录 `.agents/skills/`。
2. 在 macOS / Linux 下，可直接为 Claude Code 建一个软链接（无需重复维护）：
   ```bash
   mkdir -p .claude && ln -s ../.agents/skills .claude/skills
   ```
3. Windows 若不便建软链接，则只需将常用 Skill 同步复制一份到 `.claude/skills/` 即可。
