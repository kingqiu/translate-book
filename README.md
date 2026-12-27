# translate-book

**给 Codex 用的整书翻译 Skill · V2.0**

用 Codex 翻译整本书，也可以只译几段或几章。先通过试译确定作者的口吻和关键术语，后续章节沿用这些约定。中断后可以续译，改动某个译名时可以只复核相关段落。

- **输入** 支持 EPUB、DOCX 和有文字层的 PDF，默认译成简体中文，可指定其他目标语言。
- **输出** 可生成 EPUB、DOCX、PDF 和 HTML，同时保留合并后的 Markdown 译稿。

[安装](#安装) · [使用示例](#使用示例) · [文体与译法](#文体与译法) · [翻译流程](#翻译流程) · [工程与成品](#工程与成品) · [命令行检查](#命令行检查) · [常见问题](#常见问题)

安装后，在 Codex 中附上一本英文书，用这段话开始试译。

```text
$translate-book 请读这本书的目录、序言和有代表性的章节。
选一段最能体现作者口吻的原文，再选一段最难译的，给我看中英对照。
说明哪些术语和译法会影响全书。先只做试译，等我确认。
```

分析、试译、正式翻译和审校都由当前 Codex 模型完成。Python 脚本负责转换、分块、记录进度、检查结构和排版导出。**无需配置 DeepSeek 或其他翻译服务的 API Key。** 使用时仍需可用的 Codex 会话，涉及保密资料时请先确认当前环境允许处理这些内容。

## 安装

以下命令适用于 macOS 的 zsh 或 Bash。已在 macOS 上用 Python 3.13、Pandoc 3.7 和 Calibre 9.15 验证过安装与示例导出。

### 1. 准备环境

先确认 Codex 能读取本地文件并执行命令。还需要 Git、带 `venv` 和 `pip` 的 Python 3、Pandoc，以及 Calibre 提供的 `ebook-convert`。建议使用 Python 3.12 或 3.13。

使用 Homebrew 时，按需安装缺少的工具。其他系统请先通过对应的包管理器安装这些依赖。

```bash
brew install git python@3.13 pandoc
brew install --cask calibre
```

### 2. 下载 Skill 并安装 Python 依赖

在终端执行以下命令。默认安装到 `~/.codex/skills/translate-book`，已设置 `CODEX_HOME` 时会使用该目录下的 `skills/translate-book`。Python 依赖单独放在用户目录，无需手动激活虚拟环境。使用 Python 3.12 时，把命令中的 `python3.13` 换为 `python3.12`。

```bash
(
  set -e
  S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
  V="$HOME/.local/share/translate-book/venv"
  if [ -e "$S" ] || [ -e "$V" ]; then
    echo "已存在 Skill 目录或虚拟环境，请先检查现有安装。"
    exit 1
  fi
  mkdir -p "$(dirname "$S")" "$(dirname "$V")"
  git clone https://github.com/kingqiu/translate-book.git "$S"
  python3.13 -m venv "$V"
  "$V/bin/python3" -m pip install pypandoc beautifulsoup4 markdown
)
```

如果已安装，直接做下一步检查。更新方式见[常见问题](#常见问题)。

### 3. 检查安装

```bash
(
  set -e
  S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
  P="$HOME/.local/share/translate-book/venv/bin/python3"
  test -f "$S/SKILL.md"
  "$P" -c 'import pypandoc, bs4, markdown
print("Pandoc", pypandoc.get_pandoc_version())'
  if command -v ebook-convert >/dev/null; then
    ebook-convert --version
  elif [ -x /Applications/calibre.app/Contents/MacOS/ebook-convert ]; then
    /Applications/calibre.app/Contents/MacOS/ebook-convert --version
  else
    echo "未找到 Calibre 的 ebook-convert"
    exit 1
  fi
  "$P" "$S/scripts/convert.py" --help >/dev/null
  "$P" "$S/scripts/merge_and_build.py" --help >/dev/null
  echo "依赖和脚本检查通过"
)
```

看到两个版本号和“依赖和脚本检查通过”后，新开一个 Codex 会话，输入 `$translate-book` 选择「整书翻译」。若列表里没有，重启 Codex 并检查 `SKILL.md` 是否直接位于 `translate-book/` 下。

## 使用示例

下面的指令发给 Codex 即可。可以直接附上文件，也可以把示例中的路径换成当前工作区里的实际文件。建议在独立的书稿目录里工作，把原书、译稿和中间文件放在 Skill 仓库之外。

### 先估算工作量

```text
$translate-book 分析 input/Example.epub，列出章节、正文规模、图表与注释情况。
告诉我适合哪类翻译规则、预计分成多少块，指出最难处理的部分。先不要翻译。
```

### 直接翻译整书

```text
$translate-book 把 input/Example.epub 全书译成简体中文，面向有编程基础的读者。
先用定义和操作步骤各一段校准译法，然后直接继续全书，最多同时处理 4 块。
保留代码、命令和变量名，核对数字与单位，用非虚构模板导出 EPUB 和 PDF。
```

### 先看两章样书，再完成全书

想看实际排版，可以指定完整章节和成品格式。选章导出时应单独处理选定范围，保留全书工程的原始清单。

```text
$translate-book 请把附件前两章译成简体中文，给普通读者看。
保留第一人称和访谈中的口语。机构首次出现附原名，后文用简称。
只交付这两章和对应注释的 EPUB，保留工程，等我确认译风。
```

确认样章后，在同一会话里继续。若换了会话，请附上原书和已有工程路径。

```text
$translate-book 沿用样章的译风、术语和版式，完成剩余章节。
包括序言、图注、附录和书末注释。保留已确认的两章，合成一本中文 EPUB。
请检查目录、图片、脚注跳转与返回，把成品放到 outputs/，列出仍需核对的地方。
```

### 中断后继续或局部改稿

```text
$translate-book 原书是 input/Example.epub，已有工程是 work/Example_temp/。
先核对原书和当前进度，保留我已修改的段落。只补缺稿、复核受影响的块，
完成后导出 DOCX 和 EPUB。
```

```text
$translate-book 请检查第三章里 agent 的译法。程序里的 agent 译作“智能体”，
出版合同里译作“经纪人”。先列出需要修改的位置，只改第三章并检查前后衔接。
其他章节如有同类问题，先列给我看。
```

## 文体与译法

同一个词在不同章节可能有不同含义，一句话里的限定词也可能改变整段结论。以设备说明里的这句话为例。

> The lamp lights up only if both doors are closed.
>
> 只有两扇门都关上，指示灯才会亮。

原文说，亮灯时两扇门一定都已关上。若写成“只要两扇门都关上，指示灯就会亮”，就多了一项原文没有给出的保证。审校时要把这种条件关系和数字、术语一起核对。

Skill 内置八类[文体规则](references/genres)。一本书可以有主类和副类，还能针对某个章节或段落单独指定规则。

| 类型 | 翻译时重点看什么 |
| --- | --- |
| [科技与工程](references/genres/technology.md) | 区分必要条件、充分条件和例外，保留单位、变量、公式及代码。 |
| [科普](references/genres/popular-science.md) | 跟随作者的解释顺序，保留比喻、估算和实验结论各自的边界。 |
| [小说与文学](references/genres/fiction.md) | 分辨叙述者、内心活动和对白，保留人物口吻、停顿及尚未揭晓的身份。 |
| [历史与史学](references/genres/history.md) | 按时代处理地名、官职和纪年，分清史料原话、后人转述与作者推测。 |
| [传记与回忆录](references/genres/biography.md) | 区分当年的见闻和事后的回望，保留称谓变化、迟疑与记忆的不确定性。 |
| [商业与管理](references/genres/business.md) | 核对金额、财年、比较基准和决策主体，分清目标、预测和实际结果。 |
| [哲学与社会科学](references/genres/philosophy.md) | 追踪概念定义、量词、引述层次与反驳对象，保持论证次序。 |
| [心理学与个人成长](references/genres/psychology.md) | 区分日常感受、研究发现与临床术语，保留建议力度和练习条件。 |

例如，翻译一部计算机行业口述史时，可以按历史类整理时间线，按传记类保留受访者的语气，只在解释算法的段落加入科技类规则。你也可以直接描述期望的阅读感受，让 Codex 根据正文选择规则。

## 翻译流程

1. **核对原书与范围。** 区分估算、试译、选章和整书。首次转换时，Calibre 提取 HTML 和图片，Pandoc 生成 Markdown。脚本优先在标题和段落边界切分，默认目标为每块约 6,000 个字符。一个章节可能跨多个块。
2. **读样本，定下本书译法。** Codex 阅读目录、序言、正文首尾及有代表性的中间段落，确定读者、叙述声音、句法、称谓和特殊段落的处理方式。遇到年代变更或人物关系揭晓，会记录依据和生效范围。[书籍分析与试译](references/book-analysis.md)
3. **建立术语表并试译。** 为固定术语指定译名，给多义词记录对应语境，标明人物称谓及需原样保留的内容。通常选择两到三段完整原文，逐句核对后再进入正式翻译。仅要求试译时到此为止。[术语与档案](references/terminology.md)
4. **按块翻译。** 每块只带入适用的文体规则、档案、命中术语和相邻片段。小说或开启防剧透时会隐藏下一块摘录。环境允许时使用同一模型并行翻译，默认并发上限为 8，也可以指定串行。每批结束后统一核对新译名和冲突，保留人工定译。[通用翻译原则](references/translation-principles.md) · [中文行文](references/chinese-style.md)
5. **完成三遍审校。** 第一遍对照原译，查漏译、主语、数字、否定和脚注。第二遍按文体检查语气、证据与逻辑。第三遍按全书顺序检查接缝、术语、时间线、目录与注释。脚本会标出疑点，具体语义由 Codex 回到原文判断。[审校与修订](references/translation-review.md)
6. **合并、排版、验证。** 先确认审校记录仍对应当前稿件，再按清单顺序合并译文并导出。最后核对封面、目录、正文图、注释与索引，在目标阅读器中抽查显示和跳转。原作疑误、未解决项和没有实际验证的部分应在交付时另列。

## 工程与成品

假设输入文件是 `input/Example.epub`，工作目录设为 `work/`，转换后会生成 `work/Example_temp/`。**想保留续译能力，请保存整个工程目录和原书。** 只留最终的电子书会丢失术语依据、分块进度和审校记录。

| 工程内的文件 | 用途 |
| --- | --- |
| `source_fingerprint.json`、`config.txt`、`manifest.json` | 确认原书、语言、分块顺序和文件对应关系 |
| `input.md`、`chunk0001.md`、`images/` | 转换后的原文、分块和提取到的图片 |
| `translation_profile.json`、`dossiers.json`、`glossary.json` | 本书译法、分阶段生效的人物与概念档案、术语表 |
| `pilot.json` | 试译片段、原译对照和选择依据 |
| `output_chunk0001.md`、`output_chunk0001.meta.json` | 分块译文与另存的术语观察、冲突证据 |
| `run_state.json`、`translation_review.json`、`whole_review.json` | 续译状态、逐块审校和全书复核记录 |
| `revisions/`、`history/` | 局部修订候选稿与替换前的备份，发生修订时生成 |

完整构建默认把以下文件写入工程目录。需要指定成品名称或单独的交付目录时，在请求中告诉 Codex 即可。

| 文件 | 适合的用途 |
| --- | --- |
| `output.md` | 留存合并译稿，搜索术语或比较版本 |
| `book.html` | 浏览器阅读，检查全书结构 |
| `book_doc.html` | 检查电子书和文档转换前的版式 |
| `book.docx` | 编辑、批注和人工校对 |
| `book.epub` | 在电子书阅读器里调整字号、翻页和查阅目录 |
| `book.pdf` | 检查固定分页或打印 |

默认使用[通用电子书模板](scripts/template_ebook.html)。参考文献和图注较多的书可选[非虚构模板](scripts/template_nonfiction.html)。如需保留原封面，请明确提出，并让 Codex 检查导出后的实际封面。

## 命令行检查

日常使用只需和 Codex 对话。下面的命令用于验证环境、查看进度或重新排版。**单独执行转换脚本不会产生译文。**

<details>
<summary>用两句自写的英文测试导入，无需准备书稿</summary>

在可写的书稿工作区运行。每次都会在 `work/` 下新建一个独立示例目录，测试上文的亮灯条件和数字下限。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
P="$HOME/.local/share/translate-book/venv/bin/python3"
mkdir -p "$PWD/work"
WORK="$(mktemp -d "$PWD/work/translate-book-demo.XXXXXX")"
FILE="$WORK/Demo.epub"
D="$WORK/Demo_temp"
printf '%s\n' '# Status lamp' '' \
  'The lamp lights up only if both doors are closed.' '' \
  'The controller runs 12 checks. At least 2 must pass.' \
  | pandoc -f markdown -t epub --metadata title=Demo -o "$FILE"
"$P" "$S/scripts/convert.py" "$FILE" --olang zh --temp-root "$WORK"
"$P" "$S/scripts/book_profile.py" sample "$D"
"$P" "$S/scripts/run_state.py" plan "$D"
```

看到 `chunk0001` 和 `translate`，表示原文已成功分块，等待翻译。运行 `cat "$D/chunk0001.md"` 应能看到标题、亮灯条件和检查数量。此时还没有术语表与审校记录，需要把工程交给 Codex 继续处理。

</details>

<details>
<summary>检查已有 V2 工程的进度</summary>

在书稿工作区执行，将 `D` 换成自己的工程路径。工程应已完成本书译法和术语表的初始化。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
P="$HOME/.local/share/translate-book/venv/bin/python3"
D="$PWD/work/Example_temp"

"$P" "$S/scripts/quality.py" queue "$D"
"$P" "$S/scripts/merge_meta.py" status "$D"
"$P" "$S/scripts/run_state.py" status "$D"
```

| 队列状态 | 如何处理 |
| --- | --- |
| `translate` | 还没有译稿，补译该块。 |
| `review` | 已有译稿，需要依据当前规则复核。先读现稿，尽可能复用。 |
| `revise` | 已发现问题或译稿为空，检查原因并局部修订。 |
| `passed` | 本块已通过当前规则下的审校，可复用。全书仍需检查前后衔接。 |

中断后还要检查是否有未合并、缺失或格式错误的 `.meta.json`。详情见[观察记录](references/observations.md)与[冲突合并](references/merge.md)。

</details>

<details>
<summary>对已完成全书审校的中文工程重新排版</summary>

将 `D`、书名、作者和模板换成本书的实际值。重新构建会更新工程目录内的成品，已手工编辑的成品建议另存。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
P="$HOME/.local/share/translate-book/venv/bin/python3"
D="$PWD/work/Example_temp"

"$P" "$S/scripts/quality.py" verify "$D" &&
  "$P" "$S/scripts/merge_and_build.py" --temp-dir "$D" \
    --title "指示灯使用说明" --author "示例作者" --template template_nonfiction.html
```

- `--cover` 接受本地封面图片路径，用于 EPUB。
- `--export-name` 指定额外副本的文件名主干，省略扩展名和目录。所有格式成功后才会生成这些副本。
- 默认保留中间稿。`--cleanup` 会在成功后删除原文分块、译文分块等文件，需要续译或校订时请勿使用。

若 `verify` 提示记录已过期，先让 Codex 检查变动并重新审校相关内容。完整工作顺序见 [SKILL.md](SKILL.md)。

</details>

## 常见问题

### 已经安装过，怎么更新？

通过 `git clone` 安装的版本可以用下面的命令更新。它会检查安装目录，已跟踪的文件有本地改动时会停下来。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/translate-book"
if [ ! -d "$S/.git" ]; then
  echo "未找到此 Skill 的 Git 仓库，请检查安装路径。"
elif git -C "$S" diff --quiet HEAD --; then
  git -C "$S" pull --ff-only
else
  git -C "$S" status --short
fi
```

手工复制的安装目录可能没有 Git 记录。请先备份自定义文件，再单独下载新版本并比较差异。更新规则后继续旧工程时，先检查哪些译稿需要重新核对。

### 找不到 Pandoc、Calibre 或 Python 包怎么办？

- `pypandoc` 负责从 Python 调用 Pandoc。请分别检查 `pandoc --version` 和安装步骤里虚拟环境的依赖检查结果。
- macOS 已装 Calibre 但终端找不到命令时，可直接运行 `/Applications/calibre.app/Contents/MacOS/ebook-convert --version`。脚本也会检查这个路径。
- 如果终端能运行而 Codex 找不到，请在 Codex 会话里检查同一组路径，确认它使用的是安装依赖时的 Python 解释器。

### 扫描版 PDF 或多栏书稿能直接翻译吗？

当前流程没有内置文字识别（OCR）。纯扫描件请先识别文字，再检查阅读顺序。即使 PDF 可以选中文字，转换也可能引入断行、页码或多余的方括号。先抽查 `input.md` 中的正文、图注和注释。若同时有结构清楚的 EPUB 或 DOCX，建议优先使用。

### 同名书、修订版或另一种目标语言如何处理？

每个版本和目标语言使用独立工作目录。同名输入默认对应同一个 `书名_temp/`，原书内容不同会触发指纹检查。不要删除旧清单来绕过检查。首次转换还会在输入文件旁生成同名 `.htmlz`，成功后删除它。若该目录只读或已有同名文件，请先把原书复制到独立的可写目录。

### 导出的封面、注释或排版有问题怎么办？

先对照原书检查 `input.md`，再检查 `output.md` 和 `book_doc.html`，确定问题出在提取、翻译还是排版。针对目录缺项、脚注方括号、斜体丢失、尾注缺失等问题，参见[已知问题与排查方法](KNOWN_ISSUES.md)。涉及具体图片和跳转的书稿仍需在阅读器里验证。

## 许可

本仓库的代码和说明采用 [MIT 许可证](LICENSE)。请自行确认书稿的使用和译本的分发权限。提交改动时，请将原书、译稿、术语档案和导出文件留在仓库之外。
