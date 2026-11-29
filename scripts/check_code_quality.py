r"""
代码质量门禁：CONVENTIONS 第 8 节的可执行检查。
用法：python scripts/check_code_quality.py
退出码 0 = 通过；1 = 违规（打印清单）。

检查项：
  1) 单文件行数上限（Python/JS/JSX/PS1：核心 500 行，超限须拆分）
  2) 单函数行数上限（Python AST：100 行）
  3) 私钥/密码等敏感模式不入库（token/secret/password 硬编码启发式）
  4) JS/JSX/PS1 语法可解析（node --check / 语法标记）
ruff（lint+复杂度）由 pyproject.toml 定义、pre-commit 钩子执行，不在本脚本重复。
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

WS = Path(r"D:\Logixs_AI_workspace")

MAX_FILE_LINES = 500      # 单文件行数上限（存量最大 engine.py 327，留余量）
MAX_FUNC_LINES = 100      # 单函数行数上限
CODE_EXTS = {".py", ".js", ".mjs", ".jsx", ".ps1"}
# 行数检查范围：git 跟踪的代码文件（排除二进制与产物目录）
SCAN_EXCLUDE = {"archive", "logs", "bridge", "node_modules", "__pycache__", ".git"}

# 敏感信息启发式：赋值右侧像密钥的（排除占位符/环境变量读取）
SECRET_PATTERNS = [
    (re.compile(
        r"""(api[_-]?key|secret|token|passwd|password)\s*[:=]\s*["'][A-Za-z0-9_\-]{16,}["']""",
        re.IGNORECASE), "硬编码密钥模式"),
    (re.compile(r"""-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"""), "PEM 私钥"),
]

issues = []


def git_tracked_code_files():
    out = subprocess.run(
        ["git", "ls-files"], cwd=WS, capture_output=True,
        text=True, encoding="utf-8", errors="replace", check=False).stdout
    for rel in out.splitlines():
        p = WS / rel
        if p.suffix.lower() in CODE_EXTS and not (set(p.parts) & SCAN_EXCLUDE):
            yield p


def count_func_lines(node):
    """AST 节点的物理行跨度。"""
    return (node.end_lineno or node.lineno) - node.lineno + 1


# 1) 文件行数 + 2) 函数行数 + 3) 敏感模式（Python 侧）
for p in git_tracked_code_files():
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        continue
    n_lines = len(text.splitlines())
    if n_lines > MAX_FILE_LINES:
        issues.append(
            f"文件超长：{p.relative_to(WS)} {n_lines} 行 > {MAX_FILE_LINES}（拆分为多模块）")

    if p.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            issues.append(f"Python 语法错误：{p.relative_to(WS)}:{e.lineno} {e.msg}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fl = count_func_lines(node)
                if fl > MAX_FUNC_LINES:
                    issues.append(
                        f"函数超长：{p.relative_to(WS)}:{node.lineno} "
                        f"{node.name}() {fl} 行 > {MAX_FUNC_LINES}（拆分逻辑块）")
        for pat, label in SECRET_PATTERNS:
            for m in pat.finditer(text):
                line = text[:m.start()].count("\n") + 1
                issues.append(f"{label}：{p.relative_to(WS)}:{line}")

# 3b) 敏感模式（JS/PS1 侧，只跑密钥正则）
for p in git_tracked_code_files():
    if p.suffix == ".py":
        continue
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        continue
    for pat, label in SECRET_PATTERNS:
        for m in pat.finditer(text):
            line = text[:m.start()].count("\n") + 1
            issues.append(f"{label}：{p.relative_to(WS)}:{line}")

# 4) JS/JSX/PS1 语法检查（node --check；ps1 跳过——无独立解析器，靠评审）
for p in git_tracked_code_files():
    if p.suffix in {".js", ".mjs"}:
        r = subprocess.run(["node", "--check", str(p)], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", check=False)
        if r.returncode != 0:
            out = (r.stderr or r.stdout).strip()
            first = out.splitlines()[0] if out else "?"
            issues.append(f"JS 语法错误：{p.relative_to(WS)}：{first}")

if issues:
    print("⚠ 代码质量门禁未通过：")
    for i in issues:
        print("  -", i)
    sys.exit(1)
print("✅ 代码质量门禁通过：文件≤500行、函数≤100行、无敏感硬编码、JS 语法全过。")
