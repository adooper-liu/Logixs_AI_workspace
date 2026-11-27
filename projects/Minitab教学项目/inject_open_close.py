# 给 M1–M6 课程 JSON 注入开场与收尾台词
import json
from pathlib import Path

lessons_dir = Path(r'C:\Users\adoop\.agents\skills\minitab-automation\lessons')

text = {
    'm1-measurement': (
        "先用一个真事开场。去年客户退了两百六十件转向节，索赔八万八。我们查了三天，最后发现检具和产线用的不是同一把，"
        "GR&R 是 35%。也就是说，我们连“合格”都测不准。今天这节课只解决一件事：怎么判断一份数据、一把尺子，到底可不可信。",
        "记住一句话：GR&R 超过 30%，你的能力数据在客户眼里就是不可信的。下次做能力之前，先问一句：尺子准不准。"
    ),
    'm2-stability': (
        "控制图很多人会画，但真正的问题是：图没报警，过程就没问题吗？"
        "今天我们用一组真实数据，看一个“图很干净、问题却存在”的例子，也看看反应计划该怎么写。",
        "记住：控制图没报警，不等于过程没问题。分层、看趋势、写反应计划，这三件事比画图本身重要。"
    ),
    'm3-capability': (
        "Cpk 是客户最认的数字，也是最容易被误读的数字。今天看四个指数：Cp、Cpk、Pp、Ppk，"
        "搞清楚什么时候该调中心、什么时候该降波动，以及为什么预测 PPM 和实际 PPM 会对不上。",
        "记住：Cp 管宽度，Cpk 管中心；Cpk 和 Ppk 的差距，就是过程漂移的证据。"
    ),
    'm4-rootcause': (
        "根因分析最容易犯的错，是凭经验下结论。今天我们反过来：先用数据排除不可能，再谈原因。"
        "你会看到一个“整体显著、局部不显著”的反例，那是本课最值钱的部分。",
        "记住：整体分析会稀释局部效应。先分层，再检验，最后落到 8D 的证据链。"
    ),
    'm5-doe': (
        "试错法做试验，十几次才能碰对一次。今天看 DOE 怎么用 8 到 16 次试验，把关键因子和交互一次找出来。"
        "重点是两件事：怎么设计，以及怎么验证。",
        "记住：R-sq 高不等于模型可用；优化器给的最优参数，必须做验证试验。"
    ),
    'm6-ppap': (
        "PPAP 被退回，多数不是算错，是证据链不完整。今天我们把能力包拆成五段，逐段看缺什么；"
        "再看六个客户的要求怎么裁剪，最后用一次真实索赔讲证据怎么用。",
        "记住：数据只算一次，格式按客户换；能力包五段，缺一段就可能退回。"
    ),
}

for slug, (opening, closing) in text.items():
    f = lessons_dir / (slug + '.json')
    spec = json.loads(f.read_text(encoding='utf-8'))
    spec['opening'] = opening
    spec['closing'] = closing
    f.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'ok {slug}: +{len(opening) + len(closing)} 字')
