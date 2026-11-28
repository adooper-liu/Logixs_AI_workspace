import { readFile } from 'node:fs/promises';

const doc = JSON.parse(await readFile('D:\\Logixs_AI_workspace\\.dsh-plugin-catalog.json', 'utf8'));
const plugins = doc.plugins || [];
const pick = (v) => (v && typeof v === 'object' ? (v.zh || v.en || Object.values(v)[0] || '') : String(v || ''));
const text = (p) => [p.name, pick(p.title), pick(p.description), pick(p.summary), (p.categories || []).map(pick).join(' '), (p.labels || p.tags || []).map(pick).join(' ')].join(' ').toLowerCase();

const stages = {
  '生成/数字人': ['视频生成', '文生视频', '图生视频', 'seedance', '即梦', '可灵', 'kling', 'sora', 'veo', 'doubao-video', '数字人', 'digital human', 'avatar video'],
  '配音/字幕': ['tts', '配音', '语音合成', '字幕', 'subtitle', 'caption', 'whisper', 'asr'],
  '剪辑/成片': ['剪辑', '混剪', '成片', 'render', 'ffmpeg', 'storyboard', '分镜', 'video pipeline', '视频流水线'],
  '发布/分发': ['发布', 'publish', '抖音', 'douyin', '视频号', '小红书', 'tiktok', 'youtube', 'bilibili', 'b站', '上传', 'upload', '矩阵'],
  '变现/带货': ['带货', '挂车', '选品', '变现', 'monetiz', '电商', '私域', '转化', '直播'],
  '数据/优化': ['数据', 'analytics', '播放量', '榜单', '热榜', 'trend', 'insight', '复盘'],
};

const byName = new Map();
for (const p of plugins) {
  const t = text(p);
  const stagesHit = Object.entries(stages).filter(([, kws]) => kws.some((k) => t.includes(k.toLowerCase()))).map(([s]) => s);
  const isVideo = /视频|video|短视频|tiktok|douyin|抖音/.test(t);
  if (!isVideo && !stagesHit.includes('发布/分发') && !stagesHit.includes('变现/带货')) continue;
  byName.set(p.name, { p, t, stagesHit, desc: pick(p.description).replace(/\s+/g, ' ').slice(0, 150) });
}

const cands = [...byName.values()];
const dl = new Map();
await Promise.all(cands.map(async (c) => {
  try {
    const r = await fetch('https://api.npmjs.org/downloads/point/last-month/' + encodeURIComponent(c.p.name).replace('%40', '@'));
    const j = await r.json();
    dl.set(c.p.name, j.downloads || 0);
  } catch { dl.set(c.p.name, -1); }
}));

cands.sort((a, b) => (dl.get(b.p.name) || 0) - (dl.get(a.p.name) || 0));
console.log('candidates', cands.length);
for (const c of cands.slice(0, 35)) {
  console.log([dl.get(c.p.name), c.p.name, c.stagesHit.join('+'), c.desc].join(' | '));
}
const out = cands.map((c) => ({ name: c.p.name, dl: dl.get(c.p.name), stages: c.stagesHit, desc: c.desc, source: c.p.source }));
await import('node:fs/promises').then((fs) => fs.writeFile('D:\\Logixs_AI_workspace\\.video-candidates.json', JSON.stringify(out, null, 1)));
