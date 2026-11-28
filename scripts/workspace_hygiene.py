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
ALLOWED_ROOT_DIRS = {"SupplyChainIntel", "ApparelGate", "ollama-tool", "tools", "bridge", "work", "logs",
                     "scripts", "docs", "archive", "projects"}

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

if issues:
    print("⚠ 工作区卫生检查未通过：")
    for i in issues:
        print("  -", i)
    sys.exit(1)
print("✅ 工作区卫生检查通过：根目录整洁、git 干净、总索引在位。")
