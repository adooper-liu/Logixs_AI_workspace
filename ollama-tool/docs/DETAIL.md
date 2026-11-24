# Local Ollama bridge

Exposes the local Ollama instance to every DSH session as a tool, so a session whose own model is a cloud model can still hand a single task to a local 9B model.

## What it adds

One tool: `ollama_chat`. It sends one prompt to Ollama's native `/api/chat` endpoint, waits for the reply, and returns the reply text together with token and throughput counters.

Because it is a plain host-level tool row, it is available in every session of this profile, including sessions started before the bundle was installed.

## When to use it

- Drafting, summarising, translating, classifying, or extracting with a model that runs on this machine.
- Keeping bulky intermediate text out of the main conversation: send the long document to `ollama_chat`, keep only the short result.
- Working when the network or a cloud provider is unavailable.

The call is stateless. The local model sees only the `prompt` and optional `system` string, never this conversation, so the prompt has to contain the whole task.

## Parameters

| Parameter | Notes |
|---|---|
| `prompt` | Required. The complete instruction, including any text to work on. |
| `model` | Defaults to the configured model. `ornith-1.5:9b` is the other installed option and answers faster. |
| `system` | Optional role or output-format instruction. |
| `maxTokens` | 1–8192, defaults to 1024. |
| `temperature` | 0–2. Unset uses the model's own setting. |
| `think` | Defaults to false. See the limitation below. |

## Limitations

- **Thinking costs a lot.** The installed models are thinking models. With `think=true` a trivial question still spends roughly 2000–2800 tokens reasoning, which takes about 35 seconds and can leave no budget for the answer. The tool therefore defaults to `think=false`, which measured about 0.5 seconds. If you switch it on, raise `maxTokens` well above the reasoning cost.
- **Empty replies are reported, not hidden.** When the token budget is consumed by reasoning, the result carries a `note` explaining it instead of a silently blank answer.
- **One model resident at a time.** The DSH Ollama instance runs with a single loaded model, so switching between models pays a one-time reload of roughly 4 to 9 seconds.
- **Chat only.** Embeddings are not exposed as a tool because a returned vector is large enough to flood the context. Call `POST /api/embed` on the same endpoint directly when you need vectors.

## Configuration

The bundle ships neutral defaults: base URL `http://127.0.0.1:11435` (the DSH-dedicated Ollama instance), model `qwen3.5:9b-dsh`, 1024 output tokens, a 30-minute keep-alive, and a 600-second response deadline. All of them are ordinary plugin config values and can be changed in the plugin row without editing this package.
