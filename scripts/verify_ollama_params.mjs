// 验证 pi-ai 是否真的下发 reasoning_effort:"none"
// 本地 11436 抓包代理 -> 转发到 11435，记录请求体
import http from 'node:http';
import fs from 'node:fs';

const LOG = 'D:/Logixs_AI_workspace/captured_request.json';
const PI = 'file:///C:/Users/adoop/AppData/Local/Programs/DeepSeek%20Harness/resources/app.asar/dsh/node_modules/@earendil-works/pi-ai/dist/api/openai-completions.js';

const MODEL_ID = process.argv[2] || 'qwen3.5:9b-dsh';

const body = {
  id: MODEL_ID,
  provider: 'ollama-local',
  api: 'openai-completions',
  baseUrl: 'http://127.0.0.1:11436/v1',
  name: 'Qwen3.5 9B (32K · DSH)',
  reasoning: true,
  thinkingLevelMap: {
    off: 'none', medium: 'medium', high: 'high',
    minimal: null, low: null, xhigh: null, max: null,
  },
  input: ['text'],
  contextWindow: 32768,
  maxTokens: 8192,
  compat: {},
};

let captured = null;

const proxy = http.createServer((req, res) => {
  let chunks = [];
  req.on('data', (c) => chunks.push(c));
  req.on('end', () => {
    const raw = Buffer.concat(chunks).toString('utf8');
    captured = { path: req.url, raw };
    try { fs.writeFileSync(LOG, JSON.stringify(captured, null, 2)); } catch (e) {}

    const up = http.request(
      { host: '127.0.0.1', port: 11435, path: req.url, method: req.method, headers: { ...req.headers, host: '127.0.0.1:11435' } },
      (r) => {
        res.writeHead(r.statusCode || 502, r.headers);
        r.pipe(res);
      }
    );
    up.on('error', (e) => { res.writeHead(502); res.end('proxy error ' + e.message); });
    up.end(raw);
  });
});

await new Promise((r) => proxy.listen(11436, '127.0.0.1', r));
console.log('proxy listening on 11436');

const { streamSimple } = await import(PI);

const t0 = Date.now();
let text = '';
let err = null;
try {
  const stream = streamSimple(body, {
    messages: [{ role: 'user', content: [{ type: 'text', text: '用一句话说明什么是熵。' }] }],
  }, {
    reasoningEffort: 'off',
    maxTokens: 512,
    apiKey: 'ollama',
    temperature: 0.6,
  });
  for await (const ev of stream) {
    if (ev && ev.type === 'text_delta' && ev.delta) text += ev.delta;
    else if (ev && ev.type === 'error') err = ev.error?.message ?? JSON.stringify(ev);
  }
} catch (e) {
  err = e.message;
}
const elapsed = (Date.now() - t0) / 1000;

console.log('elapsed_s=' + elapsed.toFixed(2));
console.log('error=' + (err ?? 'none'));
console.log('text=' + JSON.stringify(text.slice(0, 200)));

if (captured) {
  const parsed = JSON.parse(captured.raw);
  console.log('--- captured request body keys ---');
  console.log(Object.keys(parsed).join(','));
  console.log('reasoning_effort=' + JSON.stringify(parsed.reasoning_effort));
  console.log('max_completion_tokens=' + JSON.stringify(parsed.max_completion_tokens) + ' max_tokens=' + JSON.stringify(parsed.max_tokens));
  console.log('enable_thinking=' + JSON.stringify(parsed.enable_thinking));
  console.log('thinking=' + JSON.stringify(parsed.thinking));
  console.log('model=' + JSON.stringify(parsed.model));
} else {
  console.log('NO REQUEST CAPTURED');
}

proxy.close();
process.exit(0);
