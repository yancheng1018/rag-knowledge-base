# retrieval-generation · handoff（RUN2 完成；待 review/人工验收）
session:（review 按会话 DB 补）
> 证据：report.md、gate.json、eval-record-sanguo-10q-recheck2.md；首轮失败复盘见 gate.json.first_attempt。

## 状态
- RUN2 全量 10/10 200；7 项门槛全过：answer_ok .8 / fact .9 / citation 1.0 / recall@5 1.0 / recall@10 1.0 / MRR .7 / context .95；verify pass。
- q9 通过；q10 仍错（ordered=false，刘备在前）——已知 qwen2.5 同回目排序上限，不宣称通过；q6 仍 context 失败（不在范围）。
- 首轮 q2 502 根因=Ollama 显存挤压（4m50s/500，0.3 tok/s，GPU 7809/8192）；修复=keep_alive=0s + max_loaded_models=1，5/5 稳定性回路通过后重跑。
- 代码/测试/卡片/文档未 commit；卡已重传（doc f168483d…/1035；points 2916）。

## 已裁决（勿再问）
- plan.v2 唯一规格；D1–D9；绝对门槛、10 题全计；q10 观察项不计通过；temp=0；server 300/client 360；不重传卡片；不换模型/不再调 prompt/数据。
- held-out h2 通过；h1 漏三顾、h3 有推断——记遗留，不阻塞本次。

## 下一步
- review（max）读 report/gate/eval record；通过后进入人工验收；不 commit 直到用户确认。
- 遗留：q10 同回目排序、h1 多查询覆盖、h3 忠实度、生产 60s 与复评 300s 口径差、多查询仅末冒号枚举。

## 产物
- docs/context/eval-record-sanguo-10q-recheck2.md；data/eval/sanguo-10q-recheck2.json（gitignore）；stage/{gate.json,report.md,stage.json,handoff.md}。
