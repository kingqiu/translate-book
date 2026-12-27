# 分析、归类和试译

## 读什么

先运行 book_profile.py sample。脚本读取全书标题并找出首尾、四分点、对白、引文、技术符号和前置章节候选。它只负责选样。由当前 Codex 实读目录、版权页标识、作者序言与代表性正文，辨别原书语言、作者和篇章功能。开头是目录、末尾是索引时补读真正的首末章。不同作者、叙述人、时代或语言各取样，不从标题或封面推定文风。转换元数据可能缺失或误标源语言，按实际正文辨认，并在 analysis 记录差异。必要时按关键词定位首次定义、场景切换或关系变化。

## 选哪一套规则

选择贯穿全书的主要写作任务。technology 解释机制、定义或实现，popular-science 用比喻引导外行，fiction 重构体验与叙事，history 基于史料解释过去，business 讨论经营判断，philosophy 展开概念论证或社会研究，biography 重建人生或回忆，psychology 讨论心理现象、研究与练习。跨界书可有副类，不强求凑满。无法完全归类时选功能最近的类型，写明适用边界、未覆盖处及置信程度。目录、索引、代码和文献按实际功能处理。

例如 AI 口述史可选 history 为主，biography 为副，仅在技术段叠加 technology。小说中的实验报告按技术规范核实数字，外围叙述维持人物视角。section 只在指定块、指定段落生效，多个范围重叠时在 rule 中注明段落起止语。不要把某个局部特征扩展到全书。

## 工程文件

在工程根目录写 translation_profile.json。下面仅展示字段，按本书重写。version 为协议版本。primary、secondary 与 sections.genres 使用上述英文标识，sampled 只填实读过的块。analysis 记录依据、限制及把握程度，供主代理查看，不发给子代理。所有影响译法的决定写进 voice、syntax、policy、sections 或独立档案。用户指定的语言变体、受众、格式与定译要写入实际生效字段。

~~~json
{
  "version": 2, "target_lang": "zh",
  "primary": "history", "secondary": ["biography"],
  "audience": "普通读者",
  "voice": "作者叙述克制，受访者保留犹豫与口语",
  "syntax": "分开转述与作者判断，保留插叙和时态线索",
  "policy": "简体中文。机构首次出现给出原名，后文用简称。引文保留来源。",
  "avoid_spoilers": true,
  "sampled": ["chunk0001", "chunk0002"],
  "analysis": "首章按档案纪年，第二章有受访者回忆与算法说明。",
  "sections": [
    {"from":"chunk0002","to":"chunk0002","genres":["technology"],"rule":"只在算法说明段保留变量和条件，访谈保留口语。"}
  ]
}
~~~

dossiers.json 为数组，无条目写 []。每条必须有证据块和生效起点，结束点可省略。若同块后半段才揭晓，明确限制触发句或下一块起生效。未证实的关系不入档。仅把当前时点可见的信息写入共享范围。私人信息和原书情节不写入通用 Skill、全局记忆或其他书的工程。

~~~json
[
  {"kind":"person","name":"Reed","evidence":"chunk0001","from":"chunk0001","to":"chunk0002","rule":"同事称里德，受访学生称里德老师；回答简短，避免添加解释。"},
  {"kind":"concept","name":"agent","evidence":"chunk0002","from":"chunk0002","rule":"作者在实验部分仅指能自行选择动作的程序，区别于模型。"},
  {"kind":"history","name":"研究所","evidence":"chunk0002","from":"chunk0002","rule":"更名之后才用新名，回述旧事保留当时名称。"}
]
~~~

## 试译和定稿

1. 先建立术语表。运行 validate 获取 profile_key。用 packet 读取适用规则，选两到三段短而完整的原文，覆盖主要文风和困难情形。短到只够一段时填写 short_reason。代表片段可来自同一块。
2. 在 pilot.json 中保存试译和原译对照判断。逐句核对遗漏、强度、主语、节奏及术语。失败时修订试译或规则，重新核对。不得循环改写以追求主观完美。关键风格尚有互斥选择或用户要求选样时才请用户决定。试译不要写进正式 output 文件。
3. 用 pilot 命令验证来源和版本。程序只核实记录，判断由 Codex 完成。全局策略改变重新试译。局部规则改变重新核对相应片段。仅要求试译时交付试译后停止。

~~~json
{"profile_key":"复制本次 validate 的值","passed":true,"samples":[
  {"chunk":"chunk0001","source":"原文逐字片段","translation":"译文","review":"解释原译比对结果和取舍"},
  {"chunk":"chunk0002","source":"另一段原文","translation":"译文","review":"说明条件、节奏或称谓的核对结果"}
]}
~~~
