r"""
项目总索引生成器：汇总所有已登记项目根的解读状态 → docs/项目总索引.md

约定：每个目录只做一次全量解读，固化为目录根下 00_目录解读.md（含「一句话定位」章节）。
解读后把路径加进下方 REGISTRY，运行本脚本重建索引。

用法：
  python scripts/build_project_index.py              # 按注册清单重建索引
  python scripts/build_project_index.py --scan D:\\  # 扫描某盘根，发现未登记的一级目录
"""
import argparse
from datetime import date
from pathlib import Path

WORKSPACE = Path(r"D:\Logixs_AI_workspace")
INDEX_MD = WORKSPACE / "docs" / "项目总索引.md"

# 注册清单：(项目根路径, 备注或 None)。None 时自动探测 00_目录解读.md / README.md
REGISTRY = [
    (r"D:\Logixs_AI_workspace",
     "多项目 AI 工作区（本仓库）：项目统一在 projects\\ 下（SupplyChainIntel / ApparelGate / "
     "ollama-tool 等），规范 docs/CONVENTIONS.md"),
    (r"D:\Logix_supply_chain", None),
    (r"D:\Logix_apparel", None),
    (r"D:\Logixs", None),
    (r"D:\Logix_Pms", None),
    (r"D:\ClaudeOfficeGateway", None),
    (r"D:\claude-excel", None),
    (r"D:\github", None),
    (r"D:\ollama-prod", None),
    (r"D:\PPT", None),
    (r"D:\zhishi", None),
    (r"D:\brain", None),
    (r"D:\gbrain", None),
    (r"D:\odoo+e", None),
    (r"D:\skills", None),
    (r"E:\Comfyui-extra", None),
    (r"E:\Potoshop", None),
]

SCAN_SKIP = {"Windows", "Program Files", "Program Files (x86)", "ProgramData", "Users",
             "$Recycle.Bin", "System Volume Information", "Config.Msi", "PerfLogs",
             "Recovery", "Intel", "AMD", "NVIDIA", "Drivers", "Temp", "apps", "dswb",
             "Documents and Settings", "msdownld.tmp"}


def extract_positioning(md_path: Path) -> str:
    """从 00_目录解读.md 提取「一句话定位」章节首行；失败则退回首行 # 标题。"""
    try:
        lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "（无法读取）"
    for i, line in enumerate(lines):
        if line.strip().startswith(("## 一句话定位", "# 一句话定位")):
            for follow in lines[i + 1:i + 6]:
                t = follow.strip().lstrip("> ").strip()
                if t:
                    return t[:140]
    for line in lines:
        if line.startswith("# ") and len(line.strip()) > 2:
            return line[2:].strip()[:140]
    return "（未提取定位）"


def readme_title(root: Path) -> str:
    for name in ("README.md", "readme.md", "Readme.md"):
        p = root / name
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("# ") and len(line.strip()) > 2:
                    return line[2:].strip()[:140]
    return ""


def build_row(i: int, path_str: str, note: str | None) -> tuple[str, str, str, str]:
    root = Path(path_str)
    exists = root.is_dir()
    if not exists:
        return (str(i), path_str, "⚠️ 目录不存在", "—", )
    doc00 = root / "00_目录解读.md"
    if doc00.exists():
        status = "✅ 已解读"
        entry = "00_目录解读.md"
        pos = note or extract_positioning(doc00)
    elif note:
        status = "✅ 已解读"
        entry = "README.md + docs/CONVENTIONS.md"
        pos = note
    else:
        title = readme_title(root)
        status = "❌ 未解读" if title else "❌ 未解读（无 README）"
        entry = "README.md（仅标题）" if title else "—"
        pos = title or "（待解读）"
    return (str(i), path_str, status, f"{entry}｜{pos}" if entry != "—" else pos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", default=None, help="额外扫描某盘根目录，发现未登记的一级目录")
    a = ap.parse_args()

    rows = [build_row(i, p, n) for i, (p, n) in enumerate(REGISTRY, 1)]
    n_done = sum(1 for r in rows if r[2].startswith("✅"))

    lines = [
        "# 项目总索引 · 解读只做一次",
        "",
        f"> 由 `scripts/build_project_index.py` 自动生成（最后生成 {date.today().isoformat()}；"
        f"已解读 {n_done}/{len(rows)}）。",
        (
            "> **约定**：每个目录只做一次全量解读，"
            "结果固化为目录根下 `00_目录解读.md`（含「一句话定位」章节）；"
        ),
        "> 之后任何会话先查本索引，读对应解读文件即可，**不要重新解析原始文件**。",
        "",
        "## 登记表",
        "",
        "| # | 项目根 | 状态 | 解读入口 | 一句话定位 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        parts = [*r[3].split("｜", 1), ""]
        entry, pos = parts[:2] if "｜" in r[3] else (r[3], "")
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {entry} | {pos} |")

    lines += [
        "",
        "## 新目录接入流程（解读只做一次）",
        "",
        "1. 全量解读该目录 → 在其根下写 `00_目录解读.md`（必须含「## 一句话定位」章节）",
        "2. 把路径加入 `scripts/build_project_index.py` 的 `REGISTRY` 清单",
        "3. 运行 `python scripts/build_project_index.py` 重建本索引",
        "4. 全局 CLAUDE.md 无需改动（本索引是其唯一入口）",
        "",
    ]
    INDEX_MD.parent.mkdir(parents=True, exist_ok=True)
    INDEX_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ 索引已生成：{INDEX_MD}（已解读 {n_done}/{len(rows)}）")

    if a.scan:
        scan_root = Path(a.scan)
        registered = {Path(p).name.lower() for p, _ in REGISTRY}
        found = [d.name for d in sorted(scan_root.iterdir())
                 if d.is_dir() and d.name.lower() not in registered
                 and d.name not in SCAN_SKIP and not d.name.startswith(("$", "."))
                 and "System Volume" not in d.name]
        print(f"扫描 {scan_root}：未登记一级目录 {len(found)} 个")
        for n in found:
            print(f"  + {scan_root / n}")


if __name__ == "__main__":
    main()
