# 蓝屏送修证据打包使用说明

脚本：`tools\bsod-evidence-pack.ps1`

## 用法

在**普通 PowerShell 窗口**（不要用管理员窗口预先打开，脚本会自己弹 UAC 提权）运行：

```powershell
cd D:\Logixs_AI_workspace\tools
powershell -ExecutionPolicy Bypass -File .\bsod-evidence-pack.ps1
```

弹出 UAC 提权对话框时点「是」。跑完后自动打开输出文件夹（默认在桌面）。

## 可选参数

| 参数 | 作用 |
|---|---|
| `-OutDir <目录>` | 指定输出位置（默认桌面） |
| `-IncludeFullDump` | 附带 `C:\Windows\MEMORY.DMP`（约 3.8GB，仅售后明确索要时再用） |
| `-SkipMsInfo` | 跳过 msinfo32 系统信息导出（省 1 分钟） |

## 产出内容

```
桌面\BSOD证据_<时间戳>\
├── 蓝屏证据报告.md      ← 自己看
├── 蓝屏证据报告.html    ← 浏览器打开
├── 蓝屏证据报告.pdf     ← 直接发给售后
└── evidence\
    ├── crash_events.csv            ← 全部崩溃事件明细
    ├── wer_bsod_messages.csv       ← WER 错误报告原文
    ├── third_party_drivers.csv     ← 第三方驱动清单
    ├── minidumps\                  ← 小型转储（如有）
    ├── wer_reports\                ← BlueScreen 报告文件（.wer 文本可直读）
    └── msinfo32.nfo                ← 完整系统信息
```

## 报告内容（七个章节）

1. 系统与硬件档案（机型/SN/BIOS/CPU/内存条明细/硬盘健康）
2. 蓝屏时间线（近 90 天，含蓝屏代码与分布统计）
3. WER 蓝屏错误报告
4. Windows 内存诊断历史（附「该测试对 DDR5 检出率低」的说明）
5. 第三方内核驱动清单
6. 崩溃转储文件清单
7. WER ReportArchive 报告文件

## 跟售后沟通的一句话

> 「机器近 90 天频繁蓝屏 **61 次**（最早可追溯至 **10 月 6 日**），蓝屏码为 0x3B/0x7F/0x1E/0x7E 等多种混杂，
> 且绝大多数带 0xC0000005（内存访问违例）；Windows 内存诊断未检出问题但蓝屏持续，
> 怀疑内存条或主板内存控制器故障，请求硬件检测。证据报告见附件。」

## 已知事项

- 你这台是**两条不同牌子的内存混插**（雷神原装 TDS5DSAG08 + 金士顿/英睿达 CT16G56C46S5），混插是排查第一嫌疑。
- WER 归档里的蓝屏报告目录实际命名为 `Kernel_<蓝屏码>_…`（不是 `BlueScreen_*`），脚本已按此匹配。
- 脚本需读 `C:\Windows\Minidump` 与 WER 目录，必须提权运行；请在你自己的 PowerShell 窗口执行（后台/沙箱会话无法弹出 UAC）。

## 注意

- 脚本只读系统日志和拷贝文件，不改任何系统设置。
- 若 PDF 未生成（Edge 不在标准路径），直接打开 HTML → 浏览器「打印 → 另存为 PDF」。
- `evidence\` 里的内容是原始证据副本，送修前不要删。
