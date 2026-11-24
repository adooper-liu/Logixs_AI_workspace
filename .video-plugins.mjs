import { writeFile } from 'node:fs/promises';

const url = 'https://fastly.jsdelivr.net/npm/dsh-plugin-catalog/index.json';
const r = await fetch(url, { headers: { 'user-agent': 'dsh-index-check' } });
const doc = JSON.parse(await r.text());
await writeFile('D:\\Logix _aii\\.dsh-plugin-catalog.json', JSON.stringify(doc));
const plugins = doc.plugins || [];
console.log('total', plugins.length);

const kw = [
  'video', '视频', '短视频', '剪辑', '混剪', '字幕', '成片', '口播', '数字人', 'avatar',
  'tiktok', '抖音', 'douyin', '快手', '小红书', 'xiaohongshu', '视频号', 'youtube', 'bilibili', 'b站',
  '直播', '带货', '变现', 'monetiz', '配音', 'tts', 'voice', 'seedance', '即梦', '可灵', 'kling', 'sora', 'veo', 'runway',
];

const norm = (p) => {
  const s = [p.name, p.title, p.description, (p.categories || []).join(' '), (p.labels || p.tags || []).join(' ')]
    .filter(Boolean).join(' ').toLowerCase();
  return s;
};

const hits = plugins.map((p) => {
  const s = norm(p);
  let score = 0;
  const matched = [];
  for (const k of kw) if (s.includes(k.toLowerCase())) { score++; matched.push(k); }
  return { p, score, matched };
}).filter((x) => x.score > 0).sort((a, b) => b.score - a.score);

console.log('matches', hits.length);
for (const { p, score, matched } of hits.slice(0, 60)) {
  const src = p.source || {};
  const repo = src.repository || src.repo || (src.npm && src.npm.name) || '';
  const desc = String(p.description || '').replace(/\s+/g, ' ').slice(0, 120);
  console.log(`${score}\t${p.name}\t${String(p.title || '').slice(0, 40)}\t${desc}\t${matched.slice(0, 6).join(',')}`);
}
