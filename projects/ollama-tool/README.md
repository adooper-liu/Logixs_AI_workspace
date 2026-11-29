# ollama-tool · DSH 本地模型插件

Node.js ESM 编写的 DSH 插件：把本机 Ollama 暴露为任意 DSH 会话可用的 `ollama_chat` 工具，让云端模型的会话能把单个任务交给本地 9B 模型执行。详细说明见 `docs/DETAIL.md`。

## 安装方式

以 pnpm link 挂进 DSH desktop profile（2026-11-29 迁入 projects/ 后已重连）：

```
# C:\Users\adoop\.dsh\profiles\desktop\package.json
"dsh-ollama-tool": "link:D:/Logixs_AI_workspace/projects/ollama-tool"
```

改路径后需在该 profile 目录重跑 `pnpm install`，DSH 重启后生效。

## 离线自检

```
node D:\Logixs_AI_workspace\scripts\test_ollama_tool.mjs
```

捕获工具注册 → 校验参数（空 prompt / 越界 maxTokens 拒绝）→ 真实调用一次。

## 文件

| 文件 | 内容 |
|---|---|
| `index.js` | 插件入口（工具定义 + apply） |
| `cordis.patch.yml` | DSH cordis 补丁配置 |
| `docs/DETAIL.md` | 设计与参数说明 |
| `locale/` | en / zh 文案 |
| `icon.svg` | 插件图标 |
