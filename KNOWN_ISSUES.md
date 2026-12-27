# translate-book 输出缺陷与修复档案

> **用途**：每翻译完一本书，构建出 EPUB 后，对照本表逐条自检，避免重复踩坑。
> **编号规则**：`TB-NNN`（TB = translate-book），编号一经分配永不复用。
> **读取方式**：`SKILL.md` 第 5 节有指针；本文件是详细档案。
> **当前版本**：随《红木》一书修复，见文末「参考案例」。

---

## 一览表

| 编号 | 严重度 | 症状 | 根因 | 状态 |
|---|---|---|---|---|
| **TB-001** | 高 | 宽屏阅读器里正文只占左半边，右侧整片空白 | `template_ebook.html` 的 `body{max-width:800px; margin:0 auto}`；Calibre 转 EPUB 时把 `margin:0 auto` 改写成 `margin:0 5pt`，居中被破坏，正文被钉死在左侧固定 800px 宽 | ✅ 已修进技能（模板） |
| **TB-002** | 高 | 脚注渲染成字面量 `[[[1]]]`（原书是上标 `1`）；索引页码 `[[337]]`；目录条目 `[插图致谢]` `[[地图]]` | Calibre HTMLZ→Markdown 把原书 `<span class="underline">1</span>` 写成 `^[[[[[1 ]{.underline}]]]]{.small}^`，Pandoc 把多余的方括号当字面量输出 | ✅ 已修进技能（`bracket_fix.py` + `merge_and_build.py`） |
| **TB-003** | 中 | EPUB 目录导航与正文标题对不上（最严重时只有 1 条「開始」） | `calibre_html_publish.py` 没传 `--level1-toc/--level2-toc`，依赖 Calibre 自动探测；实测漏掉 5 个真实章节 | ✅ 已修进技能（`calibre_html_publish.py`） |
| **TB-004** | 低 | 封面被替换成 Calibre 生成的通用封面 | 未把原书封面传给 Calibre | ✅ 技能支持 `--cover`，**调用方需记得传** |
| **TB-005** | 中 | 译文里的斜体 / 下划线 / 小字号全部丢失 | 模板只定义了 `em,i`，没有 Pandoc 输出的 `.italic/.bold/.underline/.small` 规则 | ✅ 已修进技能（模板） |
| **TB-006** | 中 | 斜体全部失效（某书实测 399 处） | 原书 CSS 类名是 `.ital` 而非 `.italic`；模板只映射了后者。**不同书类名不同**，源文用哪个 Pandoc 就输出哪个 | ✅ 已修进技能（两个模板） |
| **TB-007** | **高** | **整章尾注全部丢失**（某书 244 KB / 约 2.4 万词的 endnotes 一条不剩） | Pandoc 的 HTML reader 遇到 `role="doc-endnotes"` 会丢弃其内部的 `<ol>`，只保留 `<h2>` 小标题 | ✅ 已修进技能（`convert.py`） |

---

## TB-001　正文只显示左半边（`max-width` 在 EPUB 里失效）

**症状**
在 Apple Books 等阅读器里，正文挤在左边，右边整片空白。窗口越宽越明显。
手机（< 800px 宽）上看不出来。

**根因**
模板里写的是：

```css
body { max-width: 800px; margin: 0 auto; padding: 2rem 1.5rem; }
```

这在一张网页里是「居中定宽栏」，没问题。但 Calibre 转 EPUB 时**把 `margin: 0 auto` 改写成了 `margin: 0 5pt`**（`auto` 被丢掉），于是定宽栏不再居中而是靠左固定。
另外 Calibre 还会把 `padding: 2rem 1.5rem` 压成 `padding: 2rem 0`，左右内边距也没了。

生成的 `stylesheet.css` 里：

```css
.calibre1 {            /* <body class="calibre1">，全书 34 个正文文件都用它 */
  max-width: 800px;    /* ← 罪魁祸首 */
  margin: 0 5pt;       /* ← 不是 auto，所以靠左 */
  padding: 2rem 0;
}
```

**修复**
EPUB 的正文不应该设 `max-width`，也不该自己居中——边距交给阅读器控制。模板改成：

```css
body { margin: 0; padding: 0; }   /* 不设 max-width */
```

**实测效果**（同一页面，Chromium 渲染）

| 视口 | 修复前 | 修复后 |
|---|---|---|
| 1400px | 正文 800px（57%），右侧空 593px | 1400px（100%），右侧空 0px |
| 390px（iPhone） | 377px（97%） | 390px（100%），无回归 |

**验证方法**
```bash
# 包内唯一约束正文宽度的规则应该只剩图片的 max-width:100%
unzip -p book.epub stylesheet.css | grep -n 'max-width'
```

---

## TB-002　脚注 / 索引页码 / 目录出现字面量方括号

**症状**
正文里的脚注显示成 `[[[1]]]`（原书只显示上标 `1`）；索引页码显示成 `[[337]]`；目录条目显示成 `[插图致谢]`、`[[地图]]`。
某书实测：正文 3359 处脚注标记全部如此，另有索引约 2400 处、目录四十余条。

**根因**
Calibre 的 HTMLZ→Markdown 转换会把带下划线的脚注编号写成：

```markdown
^[[[[[33 ]{.underline}]]]]{.small}^        # 正文脚注
[[[337]{.underline}]]                      # 索引页码
[[[插图致谢]]{.italic}]                     # 目录条目
```

`{.underline}` / `{.italic}` 是 Pandoc 的括号跨度语法，逗号外的那些方括号是**多余的字面量**，Pandoc 照原样输出。

**修复**
新增 `scripts/bracket_fix.py`，并在 `merge_and_build.py` 生成 `book_doc.html` 之后自动调用。
用完再把结果逐字节比对过：用该模块处理原始 EPUB，34 个 HTML 文件与手工修复结果**完全一致**。

**关键：不要误删有意义的方括号。**
原书英文版正文里的字面方括号只有 46 对，且**全部**是补注类内容：

* 译者/编者补注：`[with]`、`[but]`、`[is]`、`[and an]`
* 参考文献里的历法换算日期：`[October–November 2017]`

对应译文里的 `[但]`、`[尽管]`、`[以及]`、`[TNA]`、`[CSIS]`、`[2017年5月18日]` 等**必须保留**。
清理规则因此分两层：

1. **结构规则**（只删紧贴标签边界的）——紧贴 `<span>`/`<a>` 的 `[`/`]` 串、整个 `<span>` 内容被 `[X]` 包裹、跨行的坏链接残迹；
2. **兜底规则**——栈式配对，**只删无法配对的孤立括号**。合法补注总是成对出现，因此绝不会被误伤。

另外要删掉目录页里那个空的 `<li class="calibre8"></li>`，否则整份目录编号会从 2 开始错位。

**验证方法**
```bash
python3 scripts/bracket_fix.py *.html          # 可直接对解包后的 HTML 批量跑
# 自检：包内 [[[ / ]]] 应为 0，且方括号左右数量配平
```

参考量级：某书中英文原书 46 对合法方括号；清理前译文 6017 个含方括号片段，清理后 60/60 配平且全部合法。

---

## TB-003　EPUB 目录导航缺失章节（依赖 Calibre 自动探测不可靠）

**症状**
EPUB 内置目录（导航）与正文标题对不上，阅读器里点目录跳不到某些章节。
首次发现时为极端情形：`nav.xhtml` 只有一条「開始」，25 个章节一条都没有。
受文档结构影响，自动探测的结果并不稳定——复现测试中它给出 30 条。

**根因**
`scripts/calibre_html_publish.py` 调 `ebook-convert` 时只传了 `--epub-version 3` 和 `--cover`，
**没有传目录 XPath**，于是完全依赖 Calibre 的 HTML 目录探测启发式。

**实测对比**（同一份 `book_doc.html`，34 个 `<h1>`，Calibre 9.15.0）

| 调用方式 | nav 条目 | 结果 |
|---|---|---|
| 不传 XPath（原行为） | 30 | **漏掉 5 个真实章节**：书名、关于作者、目录、正文插图、彩页；另多出 1 个「封面」 |
| `--level1-toc '//h:h1' --level2-toc '//h:h2'` | 34 | 与 34 个 `<h1>` 逐一对应，无遗漏无多余 |

**修复（已合进技能）**
`calibre_html_publish.py` 的 `epub` 分支现在固定带上：

```python
"--epub-version", "3",
"--level1-toc", "//h:h1",
"--level2-toc", "//h:h2",
```

模板里章节标题就是 `<h1 class="title">`、小节是 `<h2>`，所以这组 XPath 与
`template_ebook.html` 的结构是配套的。**若以后改了标题层级，这里要同步改。**

**验证方法**
```bash
# nav 条目数应等于书内 <h1> 数量（+ <h2> 数量），且逐条对得上
unzip -p book.epub nav.xhtml | grep -c '<a [^>]*href='
grep -c '<h1' book_doc.html
```

---

## TB-004　封面被换成 Calibre 的通用封面

**症状**
EPUB 封面不是原书封面，而是 Calibre 渲染的通用样式（且体积明显偏小）。

**修复**
构建时传原书封面：`merge_and_build.py --cover cover.jpeg`。
转换脚本不要漏掉 `--preserve-cover-aspect-ratio`，否则封面会被拉伸。

**验证方法**
```bash
unzip -p book.epub content.opf | grep -E 'name="cover"|properties="cover-image"'
unzip -l book.epub | grep -i 'cover\.'      # 字节数应与原书封面一致
```

---

## TB-005　斜体 / 下划线 / 小字号丢失

**症状**
译文里该有斜体、下划线的地方全是普通文字。

**根因**
Pandoc 把 `{.italic}`、`{.underline}`、`{.small}`、`{.bold}` 输出成 `<span class="italic">` 等，
但 `template_ebook.html` 只定义了 `em, i`，没有这些类，于是样式全丢。

**修复**
`template_ebook.html` 补上 `.italic / .bold / .underline / .small` 与 `sup` 规则（已修进技能）。
调用方若另有注入 `<style>` 的逻辑也不冲突（重复规则无害）。

**验证方法**
```bash
# 注意：Calibre 会重命名它不认识的类名（本案例 .underline 被改成 .calibre12），
# 所以查“声明”而不是查类名。
unzip -p book.epub stylesheet.css \
  | grep -nE 'font-style: italic|text-decoration: underline|font-weight: bold|font-size: 0\.7'
```

本案例实测：`.italic`（744 处）、`.bold`（493 处）、`.small`（345 处）保留原类名，
下划线被 Calibre 重命名为 `.calibre12`（344 处），四种样式均正常生效。

**另一处易漏点**：`merge_and_build.py` 用 `book.html`（web 模板）还是 `book_doc.html`
（ebook 模板）交给 Calibre，决定用哪份样式。EPUB 必须走 `book_doc.html`。

---

## TB-006　斜体失效——原书类名不是 `.italic`

**症状**
译文里本该是斜体的书名、期刊名、强调词全是普通文字。不报错，只能靠肉眼或数数发现。

**根因**
TB-005 只映射了 `.italic / .bold / .underline / .small`，但**类名来自原书 CSS**，每本书都不一样：

| 原书 | Pandoc 输出的类名 |
|---|---|
| 《红木》 | `.italic` `.bold` `.small` |
| 《尤里卡机器》 | `.ital`（399 处）、`.bold1`、`.charoverride1/2`、`.drop-cap`、`.san`、`.spl`、`.nor` |

模板没定义的类，CSS 直接被忽略，样式静默丢失。

**修复**
两个模板都补上别名映射（`.ital, .charoverride, .charoverride1, .charoverride2` 等）。
`.drop-cap` 显式还原为普通文本——中文没有首字下沉，否则首个汉字会被孤立。

**每本书开工前先数类名**
```bash
# 翻译前扫一遍源 chunk，把出现的类名都记下来
grep -oh '{\.\w\+}' Eureka_temp/chunk*.md | sort | uniq -c | sort -rn
```
发现模板里没有的类，先补 CSS 再开翻。**事后补 CSS 需要重新构建，但不烧 token。**

**验证方法**
```bash
unzip -p book.epub stylesheet.css | grep -c 'font-style: italic'
```

---

## TB-007　整章尾注丢失——`role="doc-endnotes"` 让 Pandoc 吞掉列表

**症状**
书末 NOTES / Endnotes 章节只剩下一个个小标题（`INTRODUCTION`、`CHAPTER 1`…），
**一条注释正文都没有**。不报错、不警告，只有对照原书才会发现。

某书实测：原书 `endnotes.xhtml` 有 **243,841 字节**（约 2.4 万词），切块后只剩 10 个
37–88 字节的空标题块，直接丢了一整章内容。

**根因**
Pandoc 的 HTML reader 把 `role="doc-endnotes"` 当作 endnote 容器处理，
但 markdown 输出端无法承载，于是**丢弃容器内的 `<ol>` 列表**，只保留 `<h2>`。
定位过程：

```bash
# 1. Calibre 中间产物里注释还在
grep -c 'Farewell Address to the Nation' <temp>/input.html   # -> 1
# 2. Pandoc 之后没了
grep -c 'Farewell Address to the Nation' <temp>/input.md     # -> 0
```

最小复现（逐个排除验证）：

| 结构 | 列表是否保留 |
|---|---|
| `<h2>` + `<ol>`（无容器） | ✅ |
| `<div>` / `<section>` 包一层 | ✅ |
| `<section role="doc-chapter">` | ✅ |
| `<section role="doc-footnotes">` | ✅ |
| **`<section role="doc-endnotes">`** | ❌ 整段丢失 |
| 同上去掉 `role` 属性 | ✅ 同一片段输出从 309 B 变成 17,753 B |

**修复（已合进技能）**
`convert.py` 在调用 Pandoc 前，先把输入 HTML 里的 `role="doc-endnotes"`（单双引号都覆盖）
删掉，写一个临时副本去转换，结束后清理。只删这一种角色，其余 `role` 一律不动。

**验证方法**
```bash
# 分块后确认注释正文确实进来了
grep -l '任意一条注释里的独有短语' <temp>/chunk*.md
# convert.py 应打印
#   Stripped role=doc-endnotes (pandoc drops endnote lists in that container)
```

**注意**：现代 EPUB3 普遍使用这个 ARIA 角色。**改动前翻的书如果也有尾注，很可能同样丢过**，
只是当时没对照原书检查。

---

## 非虚构类排版（`template_nonfiction.html`）

非虚构与小说需要不同的版式骨架。2026-10-03 新增 `scripts/template_nonfiction.html`，
`merge_and_build.py` 相应增加 `--template` 参数（接受 `scripts/` 下的文件名或绝对路径，缺省仍是
`template_ebook.html`）。

| 维度 | `template_ebook.html`（通用/小说） | `template_nonfiction.html`（非虚构） |
|---|---|---|
| 正文字体 | 无衬线 | 衬线（宋体栈） |
| 行距 | 1.7 | 1.6（信息密度更高） |
| 段落 | 段间留白，不缩进 | 首行缩进 2em，段间不留白（中文书籍惯例） |
| 章标题 | 左对齐 + 蓝色下划线 | 居中、强制另起一页、无装饰线 |
| 引文块 | 彩色背景 + 斜体 | 左侧竖线 + 缩进，不用斜体（中文斜体可读性差） |
| 图片 | 圆角 + 投影 | 无圆角无投影，图注居中排小字 |
| 参考文献 | 无特殊处理 | `p.bib` 悬挂缩进 |

**注**：`p.bib` / `p.fm` / `p.copy` 这类类名需要知道"这段属于哪个章节"，纯 CSS 表达不了
V2 的中文非虚构工程使用 --template template_nonfiction.html 后，构建脚本在生成 book_doc.html 和打包之间自动运行 typeset_nonfiction.py。参考文献里与本书一级标题一致的分节名标记为 bib-section，其余按 bib 处理。不再按其他书的固定映射改章名。检查扉页和参考文献，章名不一致时按原文核实并局部修订。

**TB-003 提醒**：两个模板的章节标题都是 `<h1>`、小节都是 `<h2>`，
所以 `--level1-toc '//h:h1' --level2-toc '//h:h2'` 对二者通用。

---

## 构建后自检清单（每本书都跑一遍）

```bash
E=book.epub

# TB-001 宽度：除图片 max-width:100% 外不应有别的宽度约束
unzip -p $E stylesheet.css | grep -n 'max-width'

# TB-002 方括号残留：应为 0
python3 - "$E" <<'PY'
import sys, zipfile, re
z = zipfile.ZipFile(sys.argv[1])
t = ''.join(re.sub(r'<[^>]+>', '', z.read(n).decode('utf-8','ignore'))
            for n in z.namelist() if n.endswith('.html'))
print('[[[ =', t.count('[[['), ' ]]] =', t.count(']]]'))
print('[ =', t.count('['), ' ] =', t.count(']'), '(应配平)')
PY

# TB-003 目录导航条目数（应 >= 章节数 + 1）
unzip -p $E nav.xhtml | grep -c '<a [^>]*href='

# TB-004 封面（应指向 properties="cover-image" 的那项，且字节数与原书封面一致）
unzip -p $E content.opf | grep -E 'name="cover"|properties="cover-image"'
unzip -l $E | grep -i 'cover\.'

# TB-005 样式（Calibre 会重命名类名，查声明不查类名）
unzip -p $E stylesheet.css \
  | grep -nE 'font-style: italic|text-decoration: underline|font-weight: bold|font-size: 0\.7'

# 包规范：mimetype 必须是第一条且不压缩
unzip -l $E | head -3
python3 -c "import zipfile,sys; i=zipfile.ZipFile('$E').infolist()[0]; \
print(i.filename, 'stored OK' if i.filename=='mimetype' and i.compress_type==0 else 'BAD')"
```

### 参考案例的实测结果

在 `红木.epub` 上跑完上述全部检查：

| 检查 | 结果 |
|---|---|
| TB-001 | 仅剩 `max-width: 100%`（图片），✅ |
| TB-002 | `[[[` = 0，`]]]` = 0，方括号 60 / 60 配平，✅ |
| TB-003 | nav 导航 35 条，✅ |
| TB-004 | `cover.jpeg` 295,974 字节，与原书封面一致，✅ |
| TB-005 | italic / bold / small / underline 声明均在，✅ |
| 包规范 | 102 条目，`mimetype` 首位且 stored，✅ |

---

## 参考案例

| 项 | 值 |
|---|---|
| 书名 | 《红木：冷战最非凡间谍不为人知的故事》（Redwood, Ben Macintyre） |
| 源文件 | `Redwood.epub`（英文，9.1 MB） |
| 交付文件 | `Redwood_temp/红木.epub` |
| EPUB `dc:identifier` | `uuid:83a97f97-9fcf-405e-bbb1-185b4716a825` |
| sha256 | `865b832a7d0479ef5ce888218e8560065c55b1a5648c7a8896a6c812384f9fc9` |
| 字节数 | 8,820,897 |
| 修复日期 | 2026-09-20 |
| 本轮修复 | TB-001、TB-002、TB-005；随后把 TB-003 也合进了技能（TB-004 属调用方传参） |
| 清理量 | 方括号残留 6867 处；正文 232,619 汉字一字未改（未重新翻译） |
| 最终状态 | 102 个包条目；nav 35 条；60 张图；`[[[`/`]]]` 残留 0；方括号 60/60 配平；Calibre 可正常读取 |

> 注：本案例的 EPUB 是在 TB-003 修进技能**之前**用显式 XPath 重转出来的，
> 所以它的 nav 是正确的；技能里 `calibre_html_publish.py` 的改动已用同一份
> `book_doc.html` 复现验证过（34 个 `<h1>` → nav 34 条）。

### 案例二：《尤里卡机器》（非虚构，首本使用非虚构模板）

| 项 | 值 |
|---|---|
| 书名 | 《尤里卡机器：为什么人工智能是开启科学发现新时代的钥匙》（The Eureka Machine, Richard Socher） |
| 源文件 | `The Eureka Machine.epub`（英文，2.0 MB） |
| 交付文件 | `尤里卡机器.epub` |
| EPUB `dc:identifier` | `uuid:b3959123-d5be-40a5-8fdd-ff3d55fc52a8` |
| sha256 | `5470eb64c456fcf0dc321d4fc5784ac3a3714ad2450fc4bfde4d9544c4bac9bc` |
| 字节数 | 2,430,194 |
| 块数 | 144 → 预检合并后 **140**（详见下） |
| 术语表 | 378 条（初始 113 → 子代理反馈自动扩充） |
| 修复日期 | 2026-10-03 |
| 本轮修复 | TB-006；新增 `template_nonfiction.html` 与 `merge_and_build.py --template` |
| 最终状态 | 80 个包条目；nav 71 条；5 张图；`[[[`/`]]]` 残留 0；方括号 1/1 配平；封面 521,969 字节与原图一致 |

**翻译前预检发现的四类问题**（值得做成通用检查项）：

1. **章节标题被拆成两块** —— Calibre 把 `CHAPTER 1` 和章名输出成两个独立 `#` 标题，
   其中 3 个章名块只有 18~33 字节。合并为一条 `# 第N章　章名` 后删掉空块（144 → 141）。
   不处理的话 EPUB 目录里每章会多出一条空条目。
2. **纸质版目录块** —— `# CONTENTS` 带 261 个页码条目，EPUB 会自己生成导航，整块删除。
3. **Calibre 阅读器导航残迹** —— `# Navigation` 块本身是垃圾，但同一块后面跟着**真正的献词页**，
   只能剥掉列表、不能整块删。
4. **语言元数据判错** —— `config.txt` 里 `source_language=zh`（实际是英文），`convert.py`
   对英文书的语言识别不可靠，**生成前务必核对**。

**另一处坑**：`merge_and_build.py` 有图片引用数校验，会逐块比对源文与译文的 `<img src>` 与
`![](path)` 数量。若人工删除了译文里的插图（如出版社 logo 广告页），**必须同步删掉源块里的引用**
并重建 `manifest.json`，否则构建直接失败。这个校验是好设计，不要绕过它。
