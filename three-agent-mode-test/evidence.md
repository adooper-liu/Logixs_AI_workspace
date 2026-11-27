# 卡 #3 验收证据（evidence.md）

以留痕方式验证验收基线 A4（unittest 全过）与 A5（变更仅发生在 `three-agent-mode-test\` 内）。
本文件为唯一新增交付物；`roman.py` / `test_roman.py` 未做任何改动。

## 1. 环境信息

| 项目 | 值 |
|---|---|
| python --version | `Python 3.13.13` |
| cwd | `D:\Logixs_AI_workspace` |
| 取证时间 | 2026-11-24（本地时区 +08:00，紧接卡 #2 之后执行） |
| 平台 | Windows 11 / PowerShell（pwsh） |

## 2. 基线快照原文（卡 #1 第 0 步，lead 依 R8 随卡携带）

`git status --porcelain`（cwd=`D:\Logixs_AI_workspace`，2026-11-24 22:46+08:00）stdout 逐字为空（0 行）：

```

```

即基线为空：无任何已跟踪改动、无未跟踪条目。

## 3. 命令与完整输出（全部合并 2>&1）

### 命令① unittest

```
python -m unittest discover -s three-agent-mode-test 2>&1
```

完整输出：

```
......
----------------------------------------------------------------------
Ran 6 tests in 0.027s

OK
EXITCODE=0
```

（`EXITCODE=0` 为取证脚本追加的退出码标记，非命令自身输出。）

### 命令② roundtrip（卡 #1 命令②）

```
python -c "import sys; sys.path.insert(0,'three-agent-mode-test'); import roman; print('ROUNDTRIP-OK' if all(roman.from_roman(roman.to_roman(n))==n for n in range(1,4000)) else 'ROUNDTRIP-FAIL')" 2>&1
```

完整输出：

```
ROUNDTRIP-OK
EXITCODE=0
```

### 命令③ ValueError 批量（卡 #1 命令③）

```
@'
import sys
sys.path.insert(0, "three-agent-mode-test")
import roman

def raises(f, x):
    try:
        f(x)
        return False
    except ValueError:
        return True

bad_to = [0, -1, 4000, 3.5, "9", True]
bad_from = ["", "   ", "AB", "IIII", "VV", "IL", "MCMCM", "MC MXCIV", 1994, None]
ok = all(raises(roman.to_roman, x) for x in bad_to) and all(raises(roman.from_roman, x) for x in bad_from)
print("VALUEERROR-OK" if ok else "VALUEERROR-FAIL")
'@ | python - 2>&1
```

完整输出：

```
VALUEERROR-OK
EXITCODE=0
```

### 命令④ git 终态与忽略检查

```
git status --porcelain --untracked-files=all
git check-ignore three-agent-mode-test
```

完整输出（`status_exit=` / `check_ignore_exit=` 为取证脚本追加的退出码标记）：

```
=== git status --porcelain --untracked-files=all ===
?? three-agent-mode-test/roman.py
?? three-agent-mode-test/test_roman.py
status_exit=0
=== git check-ignore three-agent-mode-test ===
check_ignore_exit=1
```

`git check-ignore` 无输出、退出码 1：`three-agent-mode-test\` 未被 .gitignore 忽略，git 可见。
（说明：运行测试生成的 `__pycache__\` 未出现在 status 中，系被仓库既有忽略规则忽略，不影响本判定。）

## 4. 期望值与实际值对照

| 命令 | 期望值 | 实际值 | 判定 |
|---|---|---|---|
| ① unittest | 输出含 `Ran 6 tests` 且以 `OK` 结尾；退出码 0 | `Ran 6 tests in 0.027s`，末行 `OK`；退出码 0 | ✅ 通过 |
| ② roundtrip | stdout 恰为 `ROUNDTRIP-OK` | `ROUNDTRIP-OK` | ✅ 通过 |
| ③ ValueError 批量 | stdout 恰为 `VALUEERROR-OK` | `VALUEERROR-OK` | ✅ 通过 |
| ④ git status 终态 | 相对基线（空）的差异全部以 `three-agent-mode-test/` 为根 | 仅 `?? three-agent-mode-test/roman.py`、`?? three-agent-mode-test/test_roman.py`，全部位于 `three-agent-mode-test/` 内 | ✅ 通过 |
| ④ git check-ignore | 无输出、退出码 1（目录未被忽略） | 无输出、退出码 1 | ✅ 通过 |

## 5. 终态复核（写入本文件后执行）

复核时间：2026-11-24 22:52:01 +08:00。命令与完整输出：

```
git status --porcelain --untracked-files=all
```

```
?? three-agent-mode-test/evidence.md
?? three-agent-mode-test/roman.py
?? three-agent-mode-test/test_roman.py
status_exit=0
```

终态差异共 3 条（基线为空），全部以 `three-agent-mode-test/` 为根，无任何工作区其他位置的改动；A5 成立。

## 6. 验收结论

- **A-3.1** ✅ 本文件存在且包含全部区块；命令①输出以 `OK` 结尾、②为 `ROUNDTRIP-OK`、③为 `VALUEERROR-OK`。
- **A-3.2** ✅ git 终态与基线快照（空）的差异全部以 `three-agent-mode-test/` 为根；`check-ignore` 无输出、退出码 1。
- **A-3.3** ✅ A4 命令（unittest discover）退出码 0。
