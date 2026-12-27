# 术语、档案和合并

沿用原 glossary.json v2，条目必填 id、source、target、gender、confidence。没有性别依据用 unknown，信心取 low、medium、high。每个源词或别名只能由一个条目拥有。一词多义在同一条目中维护。不要把具有不同历史身份的名字当作无条件互换的别名。保留既有手改项、id、证据和合并状态。旧 v1 会自动升级，先备份；有重复源词时先核实语义再合并，不能添加原文不存在的限定词骗过匹配。

~~~json
{
  "version":2, "high_frequency_top_n":20, "applied_meta_hashes":{},
  "terms":[
    {"gender":"unknown","confidence":"medium","id":"latency","source":"latency","target":"延迟","mode":"fixed","category":"concept","aliases":["Latency"]},
    {"gender":"unknown","confidence":"medium","id":"agent","source":"agent","target":"智能体","mode":"contextual","aliases":["agents"],"senses":[{"context":"AI 中选择行动的程序","target":"智能体"},{"context":"出版代理","target":"经纪人"}],"guidance":"同一句也要逐处辨义。"},
    {"gender":"unknown","confidence":"medium","id":"Reed","source":"Reed","target":"里德","mode":"person","senses":[{"context":"学生当面称呼","target":"里德老师"}]},
    {"gender":"unknown","confidence":"medium","id":"CUDA","source":"CUDA","target":"CUDA","mode":"verbatim"}
  ]
}
~~~

- 固定术语可省略 mode。多义条目 target 用于原有数据兼容，实际译法看 senses；至少两条有区别的语境。person 的 target 是姓名基准。verbatim 原样保留出现形式。guidance 是给译者的限制，notes 是内部记录。若本块有新义，按原文处理，单报依据。
- 从抽样、目录、人物表、作者术语表及首次定义提取，不要收录大量普通词。原文匹配区分大小写和屈折变化，补充真实出现的 aliases。单字中日韩词或无法逐字匹配的含义用档案指引。V2 的 packet 按本块实际命中收录，跨章常识用档案补充，不注入无关高频词。缩略语首次展开位置和昵称变化记录在有范围的档案里。
- 每批先核对译文并记录，再按 merge.md 合并观察。审查 auto_apply，普通词、错误别名、剧透或尚无依据的冲突不得直接采纳。未解决事项保留证据。空观察也须消费。更新术语后重新检查受影响的块。
- 新义经主代理核对后，主决策选 keep_current 或 record_in_notes，在 apply-merge 的同一 JSON 中附加 sense_updates 数组。每项指向现有或本批已创建的标准源词，chunk 必须是本次 consumed_chunk_ids 之一，evidence 为该块真实短引。将 fixed 升级为 contextual 时 add 同时写明旧义和新义。已有多义词只追加新义。重复语境不同译名会被拒绝，应比对证据后单独修订。人物剧情变化优先更新有起止范围的 dossiers，避免全书泄露。
~~~json
{"sense_updates":[{"source":"agent","mode":"contextual","chunk":"chunk0003","evidence":"an intelligence agent","add":[{"context":"情报机构人员","target":"情报人员"}]}]}
~~~
- 不要把既有多义、人名称谓或原样保留项改回单一译名。历史地名、概念演进与身份变化按时间写到 dossiers。只修改与证据直接相关的范围。批间写入由主代理串行执行，子代理不要写共享文件。
