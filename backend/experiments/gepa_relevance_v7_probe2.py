"""Cross-check a generic equipment-publicity rule from candidate C."""
import argparse
import json
import os
from pathlib import Path

import gepa_relevance_v7_probe as probe

probe.OUT = probe.run.OUT / 'targeted-revision2'
probe.SEED_HASH = 'f75f17072772a7979ddd2eafa1775c897249b1e04327222818ba7e9cdcb45fb4'
probe.RULE = '''
【装备和技术应用综合稿的内容价值复核】
若全文按一个地区或机构的工作成绩串联多种装备和多个应用例子，每一段只是“用了什么、能做什么、效果多少”的简要介绍，整体仍是装备展示和工作宣传，不因堆叠多个AI、机器人、无人机、数字平台名词或个案而收录。短句交代观察、拍摄、回传、报警、定位、远程指挥等常规使用动作，不足以等同于对技术机制或应用过程的实质展开。
可收的技术应用介绍应让读者获得具体且值得追踪的技术信息，例如实现机制、实际部署与运行方法、关键应用环节、技术限制或有用的评测发现。不是要求篇幅长或必须公开底层算法，技术为主体的短稿也可有实质信息。
直接研究或规范具体技术的专项材料独立按实质内容判断，不能与只讲政务/警务组织改革作用的综合稿混同。
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    earlier = json.loads((probe.run.OUT/'targeted-revision/report.json').read_text(encoding='utf-8'))
    probe.PREVIOUS_COST = earlier['cost_peak_upper_estimate_cny']
    probe.OUT.mkdir(exist_ok=True)
    probe.run.freeze(probe.OUT/'wrapper-manifest.json', dict(wrapper_sha256=probe.ex.sha(Path(__file__)),
        evaluator_sha256=probe.ex.sha(Path(probe.__file__)), previous_cost=probe.PREVIOUS_COST))
    lock = probe.OUT/'.run.lock'
    fd = os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        probe.main()
    finally:
        lock.unlink()
