// 用插件自身的 Config schema 校验 cordis.patch.yml 的 llm-pi-ai 配置
import fs from 'node:fs';
import path from 'node:path';

const YAML_DIR = 'C:/Users/adoop/AppData/Local/Programs/DeepSeek Harness/resources/app.asar/dsh/node_modules/yaml';
const PLUGIN = 'file:///C:/Users/adoop/AppData/Local/Programs/DeepSeek%20Harness/resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-llm-pi-ai/lib/index.js';

const yamlMod = await import('file:///' + YAML_DIR.replace(/\\/g, '/') + '/dist/index.js').catch(async () => {
  return await import('file:///' + YAML_DIR.replace(/\\/g, '/') + '/index.js');
});
const YAML = yamlMod.default ?? yamlMod;

const profileDir = process.env.DSH_PROFILE_DIR || 'C:/Users/adoop/.dsh/profiles/desktop';
const file = path.join(profileDir, 'cordis.patch.yml');
const text = fs.readFileSync(file, 'utf8');
const doc = YAML.parse(text);

const entry = (doc || []).find((e) => e && e.id === 'llm-pi-ai');
if (!entry) {
  console.log('NO llm-pi-ai entry');
  process.exit(0);
}

const { Config } = await import(PLUGIN);
console.log('schema type:', typeof Config);

try {
  const parsed = Config(entry.config);
  console.log('SCHEMA_VALID: yes');
  console.log('parsed type:', typeof parsed, 'isArray:', Array.isArray(parsed));
  console.log('parsed keys:', parsed ? Object.keys(parsed).join(',') : '(null)');
  const providers = parsed && parsed.providers;
  console.log('providers keys:', providers ? Object.keys(providers).join(',') : '(none)');
  let route = null;
  if (providers) {
    if (typeof providers.get === 'function') route = providers.get('ollama-local');
    if (!route && providers['ollama-local']) route = providers['ollama-local'];
  }
  console.log('ollama-local found:', !!route);
  if (route) {
    console.log('ollama-local keys:', Object.keys(route).join(','));
    const models = route.models;
    const first = Array.isArray(models) ? models[0] : (models && typeof models.get === 'function' ? models.get(0) : null);
    console.log('model[0]:', JSON.stringify(first));
    console.log('reasoningEfforts:', JSON.stringify(first && first.reasoningEfforts));
  }
} catch (e) {
  console.log('SCHEMA_VALID: no');
  console.log(String(e && e.message ? e.message : e).slice(0, 1200));
}
