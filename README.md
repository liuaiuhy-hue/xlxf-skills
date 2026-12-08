# XLXF Skills · 小刘先飞公开 AI Skill 库

> **AI · 重建工作、财富与生活的秩序**
>
> 这里是「小刘先飞（XLXF）」开源维护的实用 Agent Skills 仓库。所有 Skill 统一采用 `xlxf-` 前缀，纯本地 Markdown + 零外部依赖，开箱即用，兼容 **Antigravity（反重力） / Claude Code / Cursor / Codex / OpenCode**。

---

## 已发布 Skill 列表

| Skill | 中文名 | 解决什么痛点 |
| :--- | :--- | :--- |
| [`xlxf-kb-doctor`](./skills/xlxf-kb-doctor/SKILL.md) | **XLXF 知识库体检师** | 专治 AI Agent **新开对话就失忆、记不住你是谁、不知道你在干嘛、笔记越存越乱越用越笨**。一键完成 6 维无损体检、对话式搭建「防失忆三件套」、无损分类归档与多 Agent 共用适配。 |

---

## 核心主打：`xlxf-kb-doctor`（知识库体检师）

### 为什么你的 AI 知识库总显得很“笨”？
90% 的问题不是模型不够强，而是少了 4 个机制：
1. **没自动入口**：根目录没配 `AGENTS.md`（及对应工具薄壳），每次新开对话 AI 都是陌生人。
2. **没热记忆闭环**：缺少 ≤4KB 的实时看板 `NOW.md` 和「完工写 3 行交接」，进度全沉在旧聊天记录里。
3. **缺协作说明书**：只堆了资料，没告诉 AI 你是谁、喜欢怎么说话、什么绝对不能乱动。
4. **越用越乱塞爆上下文**：`v1/v2/最终版` 满天飞、几百 KB 大文件整篇盲读，把 AI 注意力稀释光。

### `xlxf-kb-doctor` 能帮你做什么？
- **先体检，后动刀**：自带零依赖 Python 体检脚本 `scan_kb.py`，按 6 维标准打出红/黄/绿体检单，确认后再改造。
- **绝不删原稿**：整理重复稿和过期文件一律移入 `待清理-日期/` 归档目录，永远留后悔药。
- **对话式建库**：不甩空白模板让你填——AI 先读你现有笔记，再一次只问 1 个大白话问题，5 分钟替你搭好「防失忆三件套」。
- **聊天即沉淀（自动记账）**：生成的 `AGENTS.md` 内置 5 类自动记录触发器——平时随口冒灵感、拍板决定、纠正 AI 说话习惯或干完一件事，AI 不用你叮嘱，自动顺手记入对应文件并在回复末尾报备。
- **多 Agent 共用**：规则只维护一份 `AGENTS.md`，自动配好 `GEMINI.md` / `CLAUDE.md` / `.cursor/rules/core.mdc` 薄壳，换工具不失忆。
- **自带 10 秒验货**：改完直接开新对话测试，肉眼可见从“失忆路人”变成“老搭档”。

---

## 1 分钟快速安装

### 方式一：最推荐（直接让你的 AI Agent 自己装）

在 **Antigravity / Claude Code / Cursor** 里打开你的知识库文件夹，直接把下面这句话发给它：

```text
请帮我从 https://github.com/liuaiuhy-hue/xlxf-skills 下载 skills/xlxf-kb-doctor 整个目录，安装到我当前工作区的 .agents/skills/xlxf-kb-doctor/（如果我是 Claude Code 则放 .claude/skills/xlxf-kb-doctor/）。装好后，立刻调用 xlxf-kb-doctor 给我的知识库做一次无损体检。
```

### 方式二：终端一行命令安装（macOS / Linux）

进入你的知识库根目录后执行：

```bash
git clone --depth 1 https://github.com/liuaiuhy-hue/xlxf-skills.git /tmp/xlxf-skills \
  && mkdir -p .agents/skills \
  && rm -rf .agents/skills/xlxf-kb-doctor \
  && cp -R /tmp/xlxf-skills/skills/xlxf-kb-doctor .agents/skills/xlxf-kb-doctor \
  && rm -rf /tmp/xlxf-skills
```

> 使用 **Claude Code** 的同学，可以把上面的 `.agents/skills` 替换成 `.claude/skills`，或执行 `mkdir -p .claude && ln -s ../.agents/skills .claude/skills` 共用同一份。

### 方式三：使用 `skills` CLI 安装

```bash
npx skills add liuaiuhy-hue/xlxf-skills --skill xlxf-kb-doctor
```

---

## 装完怎么用？（直接复制这 3 句话）

- **已有知识库，想治失忆 + 整理**：
  > 用 `xlxf-kb-doctor` 给我的知识库做一次全面体检，看看为什么新开对话你总记不住我。
- **刚建空文件夹，想从 0 搭库**：
  > 用 `xlxf-kb-doctor` 帮我从零搭一套防失忆的 AI 知识库。
- **用了一段时间变乱了，日常清理**：
  > 用 `xlxf-kb-doctor` 给我的知识库做一次日常复诊和瘦身清理。

---

## 改完后 10 秒验货（防失忆测试）

改造完成后，**新建一个完全空白的对话**，什么铺垫都别说，直接发：

> 先按规则开工，然后用 3 句话告诉我：我是谁、我现在唯一重点在干嘛、下一步该做什么？

如果 Agent 一秒答准，恭喜，你的个人知识库防失忆闭环正式跑通！

---

## 许可证

本项目基于 [MIT License](./LICENSE) 开源，欢迎自由使用、二改与分享。
