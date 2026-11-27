# 把六节课的讲稿与截图复制到项目课程目录
import shutil
from pathlib import Path

src = Path(r'C:\Users\adoop\AppData\Local\MinitabBridge')
dst = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\课程')
shot_dst = dst / '课堂截图'
shot_dst.mkdir(parents=True, exist_ok=True)

lessons = {
    'm1-measurement': 'M1-课堂实录.md',
    'm2-stability':   'M2-课堂实录.md',
    'm3-capability':  'M3-课堂实录.md',
    'm4-rootcause':   'M4-课堂实录.md',
    'm5-doe':         'M5-课堂实录.md',
    'm6-ppap':        'M6-课堂实录.md',
}

for slug, out in lessons.items():
    md_file = src / 'lessons' / (slug + '.md')
    if not md_file.exists():
        print('missing:', md_file)
        continue
    text = md_file.read_text(encoding='utf-8').replace('](../shots/', '](课堂截图/')
    (dst / out).write_text(text, encoding='utf-8')
    for p in (src / 'shots').glob(slug + '_*.png'):
        shutil.copy2(p, shot_dst / p.name)
    print('ok:', out)

print('shots:', len(list(shot_dst.glob('*.png'))))
