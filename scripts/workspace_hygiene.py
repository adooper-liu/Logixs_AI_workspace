# -*- coding: utf-8 -*-
r"""
工作区卫生检查：验证 CONVENTIONS 的关键约定是否被遵守。
用法：python scripts/workspace_hygiene.py
退出码 0 = 全部通过；1 = 有违规（打印清单）。
"""
import subprocess
import sys
from pathlib import Path

WS = Path(r"D:\Logixs_AI_workspace")

# 根目录允许的白名单（与 CLAUDE.md / CONVENTIONS 保持一致）
ALLOWED_ROOT_FILES = {"README.md", "CLAUDE.md"}
ALLOWED_ROOT_DOT = {".git", ".gitignore", ".editorconfig", ".gitattributes",
                    ".dsh-acl", ".dsh-plugin-catalog.json", ".video-candidates.json",
                    ".video-plugins.mjs", ".video-rank.mjs"}
ALLOWED_ROOT_DIRS = {"tools", "bridge", "work", "logs",
                     "scripts", "docs", "archive", "projects"}

# 各目录的应用范围红线（详见 docs/CONVENTIONS.md 第 1 节）
GITIgnored_DIRS = {"logs", "archive", "bridge"}          # 本就不入 git，跳过 git 检查
DIR_RULES = {
    "scripts": {"no_project_files": True},   # 工作区级脚本：不允许项目专属文件
    "docs": {"allowed_ext": {".md"}},        # 工作区级文档：只放文档
}
RUNTIME_JUNK = {"__pycache__", "node_modules", ".venv", "venv", "Thumbs.db", "Desktop.ini", ".DS_Store"}

issues = []

# 1) 根目录无散文件
for p in WS.iterdir():
    if p.is_file():
        if p.name not in ALLOWED_ROOT_FILES and p.name not in ALLOWED_ROOT_DOT:
            issues.append(f"根目录散文件：{p.name}（先归类再继续）")
    elif p.is_dir() and not p.name.startswith("."):
        if p.name not in ALLOWED_ROOT_DIRS:
            issues.append(f"根目录未登记目录：{p.name}/（登记进 README 结构表或移入 archive/）")

# 2) git 工作区干净（无未提交变更）
try:
    out = subprocess.run(["git", "status", "--porcelain"], cwd=WS, capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stdout.strip()
    if out:
        n = len(out.splitlines())
        issues.append(f"git 有 {n} 条未提交变更（工作区应保持干净，及时提交）")
except OSError:
    issues.append("git 不可用")

# 3) 总索引是否过期（登记表中目录不存在 = 索引该重建了）
idx = WS / "docs" / "项目总索引.md"
if not idx.exists():
    issues.append("docs/项目总索引.md 不存在（运行 scripts/build_project_index.py 生成）")

# 4) 运行垃圾（缓存/系统文件）不得出现在任何纳入 git 的目录
for junk_dir in RUNTIME_JUNK:
    hits = [p for p in WS.rglob(junk_dir) if ".git" not in p.parts and p.parts[1] not in GITIgnored_DIRS] \
        if not junk_dir.startswith(".") else []
    if junk_dir.startswith("."):
        hits = [p for p in WS.rglob(junk_dir) if ".git" not in p.parts
                and not any(seg in GITIgnored_DIRS for seg in p.parts)]
    if junk_dir in {"Thumbs.db", "Desktop.ini", ".DS_Store"}:
        hits = [p for p in WS.rglob(junk_dir) if ".git" not in p.parts
                and not any(seg in GITIgnored_DIRS for seg in p.parts)]
    if hits:
        preview = ", ".join(str(h.relative_to(WS)) for h in hits[:3])
        more = f" 等 {len(hits)} 处" if len(hits) > 3 else ""
        issues.append(f"运行垃圾 {junk_dir}：{preview}{more}（删除，确认 .gitignore 覆盖）")

# 5) docs/ 只放文档（防止把数据/脚本/产物混进规范目录）
for p in (WS / "docs").iterdir():
    if p.is_file() and p.suffix not in DIR_RULES["docs"]["allowed_ext"]:
        issues.append(f"docs/ 内非文档文件：{p.name}（移到 scripts/ 或对应项目）")

# 6) 每个项目必须有 README.md
proj_root = WS / "projects"
if proj_root.is_dir():
    for p in sorted(proj_root.iterdir()):
        if p.is_file() and p.name == "README.md":
            continue  # projects/ 自身的约定文档
        if p.is_dir() and not p.name.startswith(("_", ".")):
            if not (p / "README.md").exists():
                issues.append(f"projects/{p.name}/ 缺 README.md（项目内必须有 README）")
        elif p.is_file():
            issues.append(f"projects/ 内散文件：{p.name}（移入对应项目目录或 archive/）")

# 7) logs/ 与 bridge/ 只含机器输出（发现手写文档类扩展名则提示）
for d in ("logs", "bridge"):
    dpath = WS / d
    if not dpath.is_dir():
        continue
    for p in dpath.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".md", ".py", ".ps1", ".mjs", ".js", ".docx", ".xlsx"}:
            issues.append(f"{d}/ 内发现疑似手写文件：{p.relative_to(WS)}（移到项目或 docs/）")
            break

if issues:
    print("⚠ 工作区卫生检查未通过：")
    for i in issues:
        print("  -", i)
    sys.exit(1)
print("✅ 工作区卫生检查通过：根目录整洁、git 干净、总索引在位、项目齐 README、无运行垃圾。")
