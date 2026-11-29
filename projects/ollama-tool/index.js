/**
 * Local Ollama bridge: exposes one stateless chat tool to every session.
 *
 * Deliberately dependency-free. A bundle installed from a workspace directory is
 * linked into the profile, and Node resolves imports from the link's real path,
 * so `@deepseek-ai/*` bare specifiers are not reachable from here. The parameter
 * and output schemas below are the exact projection of the authoring DSL through
 * dsh-tools' compiler, with validation performed inline instead.
 */

/** Stable Loader identity. */
const name = "tool-ollama";

/** Service the tool registration needs. */
const inject = ["tools"];

const DEFAULTS = {
	baseUrl: "http://127.0.0.1:11435",
	defaultModel: "qwen3.5:9b-dsh",
	defaultMaxTokens: 1024,
	keepAlive: "30m",
	timeoutMs: 600000
};

function textSetting(value, fallback) {
	return typeof value === "string" && value.trim().length > 0 ? value.trim() : fallback;
}

function numberSetting(value, fallback) {
	return typeof value === "number" && Number.isFinite(value) && value > 0 ? value : fallback;
}

function settingsOf(config) {
	const c = config ?? {};
	return {
		baseUrl: textSetting(c.baseUrl, DEFAULTS.baseUrl),
		defaultModel: textSetting(c.defaultModel, DEFAULTS.defaultModel),
		defaultMaxTokens: numberSetting(c.defaultMaxTokens, DEFAULTS.defaultMaxTokens),
		keepAlive: textSetting(c.keepAlive, DEFAULTS.keepAlive),
		timeoutMs: numberSetting(c.timeoutMs, DEFAULTS.timeoutMs)
	};
}

function endpoint(baseUrl, path) {
	return `${baseUrl.replace(/\/+$/, "")}${path}`;
}

/** Combine the run's abort signal with the configured response deadline. */
function combineSignals(signal, timeoutMs) {
	const signals = [];
	if (Number.isFinite(timeoutMs) && timeoutMs > 0 && typeof AbortSignal.timeout === "function") signals.push(AbortSignal.timeout(timeoutMs));
	if (signal !== void 0 && signal !== null) signals.push(signal);
	if (signals.length === 0) return void 0;
	if (signals.length === 1) return signals[0];
	return typeof AbortSignal.any === "function" ? AbortSignal.any(signals) : signals[0];
}

async function postJson(settings, path, payload, signal) {
	const url = endpoint(settings.baseUrl, path);
	let response;
	try {
		response = await fetch(url, {
			method: "POST",
			headers: { "content-type": "application/json" },
			body: JSON.stringify(payload),
			signal: combineSignals(signal, settings.timeoutMs)
		});
	} catch (error) {
		const reason = error?.name === "TimeoutError" ? `timed out after ${settings.timeoutMs} ms` : error?.message ?? String(error);
		throw new Error(`Cannot reach Ollama at ${settings.baseUrl}: ${reason}. Confirm the instance is running (ollama-dsh.ps1 -Status).`);
	}
	const body = await response.text();
	if (!response.ok) throw new Error(`Ollama ${path} returned HTTP ${response.status}: ${body.slice(0, 500)}`);
	try {
		return JSON.parse(body);
	} catch {
		throw new Error(`Ollama ${path} returned a non-JSON body: ${body.slice(0, 300)}`);
	}
}

/** Project an Ollama chat payload into the declared output value. */
function chatValue(result, model) {
	const text = typeof result?.message?.content === "string" ? result.message.content : "";
	const outputTokens = Number.isFinite(result?.eval_count) ? result.eval_count : 0;
	const evalSeconds = Number.isFinite(result?.eval_duration) ? result.eval_duration / 1e9 : 0;
	const value = {
		text,
		model,
		outputTokens
	};
	if (Number.isFinite(result?.prompt_eval_count)) value.promptTokens = result.prompt_eval_count;
	if (evalSeconds > 0) value.tokensPerSecond = Math.round(outputTokens / evalSeconds * 10) / 10;
	if (typeof result?.done_reason === "string" && result.done_reason.length > 0) value.doneReason = result.done_reason;
	if (text.trim().length === 0) value.note = "The local model produced no reply text: its whole token budget went to reasoning. Retry with a larger maxTokens, or keep think=false.";
	return value;
}

function violationsOf(args) {
	const violations = [];
	if (typeof args.prompt !== "string" || args.prompt.trim().length === 0) violations.push("prompt is required and must be a non-empty string");
	if (args.model !== void 0 && typeof args.model !== "string") violations.push("model must be a string");
	if (args.system !== void 0 && typeof args.system !== "string") violations.push("system must be a string");
	if (args.maxTokens !== void 0 && (!Number.isSafeInteger(args.maxTokens) || args.maxTokens < 1 || args.maxTokens > 8192)) violations.push("maxTokens must be an integer from 1 to 8192");
	if (args.temperature !== void 0 && (typeof args.temperature !== "number" || !Number.isFinite(args.temperature) || args.temperature < 0 || args.temperature > 2)) violations.push("temperature must be a number from 0 to 2");
	if (args.think !== void 0 && typeof args.think !== "boolean") violations.push("think must be a boolean");
	return violations;
}

/**
 * Register the local Ollama chat tool.
 * @param ctx - host services; `tools` is the registration surface.
 * @param config - optional row config overriding the endpoint and defaults.
 */
function apply(ctx, config) {
	const settings = settingsOf(config);
	ctx.tools.register({
		name: "ollama_chat",
		description: "Run one prompt on the local Ollama model, which runs on this machine's GPU without network access, and return its reply. Use it to draft, summarise, translate, classify, or extract with a local 9B model, and to keep bulky intermediate text out of this conversation: send the long text here and keep only the short answer. It is a single stateless call, so the whole task must be in the prompt; it cannot see this conversation. Thinking is off by default because the installed thinking models spend roughly 2000 tokens reasoning before answering; pass think=true only when the task really needs step-by-step reasoning.",
		parameters: {
			type: "object",
			properties: {
				prompt: {
					type: "string",
					description: "The complete instruction, including any text to operate on. The local model sees nothing else from this session."
				},
				model: {
					type: "string",
					description: `Installed model id. Defaults to ${settings.defaultModel}; ornith-1.5:9b is the other local option and answers faster.`
				},
				system: {
					type: "string",
					description: "Optional system prompt that sets the role or the output format."
				},
				maxTokens: {
					type: "integer",
					description: `Cap on reply tokens, 1 to 8192. Defaults to ${settings.defaultMaxTokens}. A thinking model needs about 3000 to finish reasoning and still answer.`
				},
				temperature: {
					type: "number",
					description: "0 to 2. Leave unset to use the model's own setting; lower values make the reply more deterministic."
				},
				think: {
					type: "boolean",
					description: "Let a thinking model reason before answering. Default false. Turning it on costs roughly 2000 extra tokens and 30 or more seconds."
				}
			},
			required: ["prompt"]
		},
		output: {
			schema: {
				type: "object",
				additionalProperties: false,
				properties: {
					text: { type: "string" },
					model: { type: "string" },
					outputTokens: { type: "integer" },
					promptTokens: { type: "integer" },
					tokensPerSecond: { type: "number" },
					doneReason: { type: "string" },
					note: { type: "string" }
				},
				required: ["text", "model", "outputTokens"]
			},
			render: (_args, value) => {
				const meta = [value.model, `${value.outputTokens} tok`];
				if (typeof value.tokensPerSecond === "number") meta.push(`${value.tokensPerSecond} tok/s`);
				if (value.doneReason !== void 0) meta.push(value.doneReason);
				const blocks = [{
					type: "text",
					text: value.text.trim().length > 0 ? value.text : "(no reply text)"
				}];
				if (value.note !== void 0) blocks.push({
					type: "text",
					text: value.note
				});
				blocks.push({
					type: "text",
					text: `[${meta.join(" · ")}]`
				});
				return blocks;
			}
		},
		async execute(args, exec) {
			const violations = violationsOf(args ?? {});
			if (violations.length > 0) throw new Error(`invalid arguments: ${violations.join("; ")}`);
			const prompt = args.prompt.trim();
			const model = typeof args.model === "string" && args.model.trim().length > 0 ? args.model.trim() : settings.defaultModel;
			const maxTokens = args.maxTokens === void 0 ? settings.defaultMaxTokens : args.maxTokens;
			const messages = [];
			if (typeof args.system === "string" && args.system.trim().length > 0) messages.push({
				role: "system",
				content: args.system.trim()
			});
			messages.push({
				role: "user",
				content: prompt
			});
			const options = { num_predict: maxTokens };
			if (args.temperature !== void 0) options.temperature = args.temperature;
			const result = await postJson(settings, "/api/chat", {
				model,
				messages,
				stream: false,
				think: args.think === true,
				keep_alive: settings.keepAlive,
				options
			}, exec?.signal);
			return chatValue(result, model);
		}
	});
}

export { apply, inject, name };
