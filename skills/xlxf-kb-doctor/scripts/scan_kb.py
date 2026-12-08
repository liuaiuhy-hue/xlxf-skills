#!/usr/bin/env python3
"""
XLXF 知识库体检扫描脚本（零第三方依赖，仅使用 Python 3 标准库）

功能：
1. 扫描知识库根目录自动入口（AGENTS.md / GEMINI.md / CLAUDE.md / Cursor 规则）
2. 检测热记忆看板（NOW.md）是否存在、体积是否超 4KB、最后更新距今天数
3. 检测个人画像与协作说明书、Skills 目录分布
4. 统计一级目录结构与根目录散落文档数量
5. 标记 Token 爆炸隐患（>50KB 与 >200KB 的文本/Markdown 文件）
6. 标记疑似重复副本（v1/v2/最终版/备份等，自动排除归档目录）
7. 预警疑似凭据与高敏感文件（仅检查文件名，绝不读取文件内容）
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# 扫描时忽略的系统与依赖噪音目录
IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".obsidian",
    ".trash",
    "__pycache__",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
    "dist",
    "build",
}

# 核心入口文件（不计入“根目录散落文档”）
CORE_ROOT_FILES = {
    "agents.md",
    "gemini.md",
    "claude.md",
    "now.md",
    "readme.md",
    "关于我.md",
    "license",
    "license.md",
    ".gitignore",
    ".cursorrules",
}

# 需要监控 Token 体积的纯文本扩展名
TEXT_EXTS = {".md", ".markdown", ".txt", ".csv", ".json", ".yaml", ".yml", ".jsonl"}

# 个人画像与协作说明书文件名关键词
PROFILE_PATTERNS = [
    re.compile(r"(关于我|我是谁|个人档案|协作说明|协作指南|人设)", re.IGNORECASE),
    re.compile(r"(^|[-_/])(about|profile|persona|soul|who[-_]?am[-_]?i|collab)([-.]|$)", re.IGNORECASE),
]

# 疑似重复或旧版本副本关键词
DUPLICATE_PATTERN = re.compile(
    r"(^|[\s\-_.])(v[1-9]\d*|final|copy|backup|old|bak)([\s\-_.]|$)|(最终版|终稿|定稿|副本|备份|旧版|修改版)",
    re.IGNORECASE,
)

# 归档目录关键词（归档内的旧版本不重复告警）
ARCHIVE_DIR_PATTERN = re.compile(r"(归档|archive|历史|待清理|trash|backup)", re.IGNORECASE)

# 疑似凭据/高敏文件名关键词（仅查路径，绝不读取内容，尽量避免文章标题误报）
SENSITIVE_EXACT_OR_EXT = re.compile(
    r"(^\.env(\..+)?$|\.(pem|key|p12|pfx|keystore)$|^id_rsa(\.pub)?$|^credentials\.json$|^cookies?\.json$)",
    re.IGNORECASE,
)
SENSITIVE_NAME_PATTERN = re.compile(
    r"(^|[\s\-_.])(secrets?|api[-_]?keys?|private[-_]?keys?|access[-_]?tokens?|auth[-_]?tokens?|passwords?|passwd)([\s\-_.]|$)|(账号密码|密码本|个人密码|银行卡号|私钥|密钥)",
    re.IGNORECASE,
)


def fmt_size(num_bytes: int) -> str:
    """将字节数格式化为可读字符串。"""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    kb = num_bytes / 1024
    if kb < 1024:
        return f"{kb:.1f} KB"
    mb = kb / 1024
    return f"{mb:.2f} MB"


def is_in_archive(rel_parts: tuple[str, ...]) -> bool:
    """判断路径是否位于归档类目录内。"""
    return any(ARCHIVE_DIR_PATTERN.search(part) for part in rel_parts[:-1])


def scan_workspace(root: Path) -> dict[str, Any]:
    """执行只读无损体检扫描，返回结构化结果。"""
    now = dt.datetime.now()
    result: dict[str, Any] = {
        "scanned_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "workspace": str(root),
        "entry_files": {},
        "now_md": {"exists": False},
        "skills_dirs": [],
        "profile_files": [],
        "summary": {
            "total_files": 0,
            "markdown_files": 0,
            "root_loose_md_count": 0,
            "root_loose_md_files": [],
        },
        "top_level_dirs": [],
        "large_text_files": [],
        "duplicate_candidates": [],
        "sensitive_warnings": [],
    }

    # 1. 检测多 Agent 自动入口文件
    entry_candidates = {
        "AGENTS.md": root / "AGENTS.md",
        "GEMINI.md": root / "GEMINI.md",
        "CLAUDE.md": root / "CLAUDE.md",
        ".cursorrules": root / ".cursorrules",
        ".cursor/rules": root / ".cursor" / "rules",
    }
    for label, path in entry_candidates.items():
        if path.exists():
            if path.is_dir():
                mdc_files = [p.name for p in sorted(path.iterdir()) if p.is_file()]
                result["entry_files"][label] = {
                    "exists": True,
                    "type": "dir",
                    "files": mdc_files,
                }
            else:
                size = path.stat().st_size
                result["entry_files"][label] = {
                    "exists": True,
                    "type": "file",
                    "size_bytes": size,
                    "size_human": fmt_size(size),
                }
        else:
            result["entry_files"][label] = {"exists": False}

    # 2. 检测热记忆看板 NOW.md
    now_path = root / "NOW.md"
    if now_path.is_file():
        stat = now_path.stat()
        mtime = dt.datetime.fromtimestamp(stat.st_mtime)
        age_days = max(0, (now - mtime).days)
        result["now_md"] = {
            "exists": True,
            "size_bytes": stat.st_size,
            "size_human": fmt_size(stat.st_size),
            "over_4kb": stat.st_size > 4096,
            "last_modified": mtime.strftime("%Y-%m-%d %H:%M"),
            "age_days": age_days,
        }

    # 3. 检测 Skills 目录
    for skill_rel in (".agents/skills", ".claude/skills"):
        skill_dir = root / skill_rel
        if skill_dir.is_dir():
            installed = sorted(
                d.name
                for d in skill_dir.iterdir()
                if d.is_dir() and (d / "SKILL.md").is_file()
            )
            result["skills_dirs"].append(
                {"path": skill_rel, "skills": installed}
            )

    # 4. 遍历整个工作区进行统计与风险排查
    dir_stats: dict[str, dict[str, int]] = {}
    root_loose_md: list[str] = []

    for dirpath, dirnames, filenames in os.walk(root):
        # 原地过滤忽略目录（保留 .agents / .claude / .cursor 外的隐藏目录跳过）
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in IGNORE_DIRS and (not d.startswith(".") or d in {".agents", ".claude", ".cursor"})
        )

        current_dir = Path(dirpath)
        rel_dir = current_dir.relative_to(root)

        for fname in sorted(filenames):
            if fname == ".DS_Store":
                continue

            fpath = current_dir / fname
            if fpath.is_symlink() and not fpath.exists():
                continue

            try:
                stat = fpath.stat()
            except OSError:
                continue

            rel_path = fpath.relative_to(root)
            rel_str = rel_path.as_posix()
            rel_parts = rel_path.parts
            ext = fpath.suffix.lower()
            size = stat.st_size

            result["summary"]["total_files"] += 1
            is_md = ext in {".md", ".markdown"}
            if is_md:
                result["summary"]["markdown_files"] += 1

            # 统计一级目录体量
            if len(rel_parts) > 1:
                top_dir = rel_parts[0]
                if not top_dir.startswith("."):
                    bucket = dir_stats.setdefault(
                        top_dir, {"files": 0, "md_files": 0, "size_bytes": 0}
                    )
                    bucket["files"] += 1
                    if is_md:
                        bucket["md_files"] += 1
                    bucket["size_bytes"] += size
            else:
                # 根目录散落的 Markdown 文件
                if is_md and fname.lower() not in CORE_ROOT_FILES:
                    root_loose_md.append(fname)

            # 检测个人画像与协作说明书（仅匹配文件名本身，前 2 层目录，跳过归档与私密子目录）
            if (
                is_md
                and len(rel_parts) <= 2
                and not rel_parts[0].startswith(".")
                and not is_in_archive(rel_parts)
            ):
                if any(p.search(fname) for p in PROFILE_PATTERNS):
                    result["profile_files"].append(
                        {"path": rel_str, "size_human": fmt_size(size)}
                    )

            # 检测 Token 爆炸大文本文件（>50KB 标黄，>200KB 标红）
            if ext in TEXT_EXTS and size >= 50 * 1024 and not rel_parts[0].startswith("."):
                level = "RED" if size >= 200 * 1024 else "YELLOW"
                result["large_text_files"].append(
                    {
                        "path": rel_str,
                        "size_bytes": size,
                        "size_human": fmt_size(size),
                        "level": level,
                    }
                )

            # 检测疑似重复/历史版本副本（排除归档目录与隐藏目录）
            if (
                not rel_parts[0].startswith(".")
                and not is_in_archive(rel_parts)
                and DUPLICATE_PATTERN.search(fname)
            ):
                result["duplicate_candidates"].append(rel_str)

            # 检测疑似高敏/凭据文件（仅检查文件名，绝不读取内容；跳过长文章标题的 .md）
            is_sensitive_exact = bool(SENSITIVE_EXACT_OR_EXT.search(fname))
            is_sensitive_name = (
                bool(SENSITIVE_NAME_PATTERN.search(fname))
                and not (is_md and len(fname) > 28)
            )
            if is_sensitive_exact or is_sensitive_name:
                result["sensitive_warnings"].append(rel_str)

    # 整理排序结果
    result["summary"]["root_loose_md_count"] = len(root_loose_md)
    result["summary"]["root_loose_md_files"] = root_loose_md[:30]

    for dname, st in sorted(dir_stats.items()):
        result["top_level_dirs"].append(
            {
                "name": dname,
                "files": st["files"],
                "md_files": st["md_files"],
                "size_human": fmt_size(st["size_bytes"]),
            }
        )

    result["large_text_files"].sort(key=lambda x: x["size_bytes"], reverse=True)
    result["large_text_files"] = result["large_text_files"][:20]
    result["duplicate_candidates"] = result["duplicate_candidates"][:30]
    result["sensitive_warnings"] = result["sensitive_warnings"][:20]

    return result


def render_markdown(data: dict[str, Any]) -> str:
    """将扫描结果渲染为清晰简洁的 Markdown 摘要，供 Agent 体检直接引用。"""
    lines: list[str] = []
    lines.append("# XLXF 知识库体检扫描原始数据")
    lines.append("")
    lines.append(f"- 扫描路径：`{data['workspace']}`")
    lines.append(f"- 扫描时间：{data['scanned_at']}")
    lines.append(
        f"- 体量概览：共 **{data['summary']['total_files']}** 个文件（其中 Markdown **{data['summary']['markdown_files']}** 篇），根目录散落业务 `.md` **{data['summary']['root_loose_md_count']}** 篇"
    )
    lines.append("")

    # 1. 自动入口
    lines.append("## 1. 自动入口文件检测")
    for name, info in data["entry_files"].items():
        if info.get("exists"):
            if info.get("type") == "dir":
                files_str = ", ".join(info.get("files", [])) or "空目录"
                lines.append(f"- ✅ `{name}/`（含：{files_str}）")
            else:
                lines.append(f"- ✅ `{name}`（{info['size_human']}）")
        else:
            lines.append(f"- ❌ `{name}`（缺失）")
    lines.append("")

    # 2. 热记忆看板 NOW.md
    lines.append("## 2. 热记忆看板（NOW.md）")
    now_info = data["now_md"]
    if now_info.get("exists"):
        size_flag = "🔴 超过 4KB 上限" if now_info["over_4kb"] else "🟢 体积健康（≤4KB）"
        lines.append(
            f"- ✅ 已存在：{now_info['size_human']}（{size_flag}）｜最近修改：{now_info['last_modified']}（距今 {now_info['age_days']} 天）"
        )
    else:
        lines.append("- ❌ 缺失 `NOW.md`（无实时热记忆看板）")
    lines.append("")

    # 3. 个人画像与协作说明
    lines.append("## 3. 疑似个人画像 / 协作说明文件")
    if data["profile_files"]:
        for pf in data["profile_files"]:
            lines.append(f"- `{pf['path']}`（{pf['size_human']}）")
    else:
        lines.append("- ❌ 未检测到明显的个人画像或协作说明文件")
    lines.append("")

    # 4. Skills 目录
    lines.append("## 4. 已安装 Skills 目录")
    if data["skills_dirs"]:
        for sd in data["skills_dirs"]:
            sk = ", ".join(sd["skills"]) if sd["skills"] else "无"
            lines.append(f"- `{sd['path']}/`：{sk}")
    else:
        lines.append("- 未检测到工作区级 `.agents/skills/` 或 `.claude/skills/`")
    lines.append("")

    # 5. 一级目录与根目录散文件
    lines.append("## 5. 一级目录结构")
    if data["top_level_dirs"]:
        lines.append("| 一级目录 | 总文件数 | Markdown 数 | 体积 |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for d in data["top_level_dirs"]:
            lines.append(
                f"| `{d['name']}/` | {d['files']} | {d['md_files']} | {d['size_human']} |"
            )
    else:
        lines.append("- 暂无一级业务子目录")

    if data["summary"]["root_loose_md_files"]:
        loose = ", ".join(f"`{f}`" for f in data["summary"]["root_loose_md_files"][:15])
        extra = (
            f" 等共 {data['summary']['root_loose_md_count']} 篇"
            if data["summary"]["root_loose_md_count"] > 15
            else ""
        )
        lines.append(f"- 根目录散落 `.md`：{loose}{extra}")
    lines.append("")

    # 6. Token 爆炸大文件
    lines.append("## 6. 大文本文件检测（Token 体积风险）")
    if data["large_text_files"]:
        for lf in data["large_text_files"]:
            icon = "🔴 >200KB（禁整篇盲读）" if lf["level"] == "RED" else "🟡 >50KB（建议按需检索）"
            lines.append(f"- {icon}：`{lf['path']}`（{lf['size_human']}）")
    else:
        lines.append("- 🟢 未发现 >50KB 的大文本文件")
    lines.append("")

    # 7. 疑似重复/历史版本副本
    lines.append("## 7. 疑似重复或旧版本副本（已自动排除归档目录）")
    if data["duplicate_candidates"]:
        for dup in data["duplicate_candidates"]:
            lines.append(f"- 🟡 `{dup}`")
    else:
        lines.append("- 🟢 未发现明显的 `v1/v2/最终版/副本` 堆积")
    lines.append("")

    # 8. 疑似敏感/凭据文件
    lines.append("## 8. 疑似敏感 / 凭据文件预警（未读取内容）")
    if data["sensitive_warnings"]:
        for sw in data["sensitive_warnings"]:
            lines.append(f"- 🔴 `{sw}`（请确认是否需移入私密隔离区并加入 `.gitignore`）")
    else:
        lines.append("- 🟢 未检测到明显暴露的 `.env` / 密钥 / 密码类文件名")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="XLXF 知识库体检师（xlxf-kb-doctor）只读扫描脚本"
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="要扫描的知识库根目录（默认为当前工作目录）",
    )
    parser.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="输出格式：md（默认）或 json",
    )
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        print(f"错误：目录不存在或无法访问：{root}", file=sys.stderr)
        return 1

    data = scan_workspace(root)
    if args.format == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
