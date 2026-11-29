// 离线验证插件：捕获注册的工具定义，然后真实调用一次
const mod = await import('file:///D:/Logixs_AI_workspace/projects/ollama-tool/index.js');

console.log('exports:', Object.keys(mod).join(','));
console.log('name:', mod.name, '| inject:', JSON.stringify(mod.inject));

let captured = null;
const ctx = {
  tools: {
    register(definition) {
      captured = definition;
      return () => {};
    },
  },
};

mod.apply(ctx, {});
if (!captured) {
  console.log('FAIL: tool was not registered');
  process.exit(1);
}
console.log('registered tool:', captured.name);
console.log('param keys:', Object.keys(captured.parameters.properties).join(','));
console.log('required:', JSON.stringify(captured.parameters.required));
console.log('output required:', JSON.stringify(captured.output.schema.required));

// 1) 参数校验路径
try {
  await captured.execute({ prompt: '   ' }, {});
  console.log('FAIL: empty prompt was accepted');
} catch (e) {
  console.log('empty prompt rejected:', e.message.slice(0, 60));
}
try {
  await captured.execute({ prompt: 'x', maxTokens: 99999 }, {});
  console.log('FAIL: bad maxTokens accepted');
} catch (e) {
  console.log('bad maxTokens rejected:', e.message.slice(0, 60));
}

// 2) 真实调用
const t0 = Date.now();
const value = await captured.execute({ prompt: '用一句话说明什么是熵。' }, {});
const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
console.log('--- call result ---');
console.log('elapsed_s:', elapsed);
console.log('value:', JSON.stringify(value, null, 1));
const blocks = captured.output.render({}, value);
console.log('render blocks:', blocks.map((b) => b.type).join(','));
console.log('rendered text:', JSON.stringify(blocks[0].text));
