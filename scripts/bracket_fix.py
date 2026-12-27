#!/usr/bin/env python3
"""清理 Pandoc 方括号残留（Calibre HTMLZ -> Markdown 转换的副产物）。

背景
----
原书 EPUB 里脚注/索引页码是 ``<span class="underline">1</span>`` 这类结构。
Calibre 先转 HTMLZ 再转 Markdown 时，会被写成::

    ^[[[[[33 ]{.underline}]]]]{.small}^      # 正文脚注
    [[[337]{.underline}]]                    # 索引页码
    [[[插图致谢]]{.italic}]                   # 目录条目

Pandoc 渲染后，这些多余的方括号变成**字面量**显示在正文里，
例如脚注显示成 ``[[[1]]]``（原书只显示上标 ``1``）。

判定原则
--------
原书英文版正文中字面方括号只有 46 对，且**全部**是补注类内容
（``[with]``、``[but]``、``[October–November 2017]``）。
因此：

* 紧贴 ``<span>`` / ``<a>`` 标签边界的方括号串 -> 残留，删除；
* 整个 ``<span>`` 内容被 ``[X]`` 包裹            -> 残留，去掉方括号；
* 合法补注（裸文本、成对出现）                    -> 保留。

最后再做一次栈式配对，只删除孤立（无法配对）的方括号，保证不会误伤成对补注。

用法::

    from bracket_fix import fix_html_brackets
    html, n = fix_html_brackets(html)
"""

import re

RULES = [
    # 紧贴开标签的 [ 串
    (re.compile(r'\[+(<(?:span|a)\b)'), r'\1'),
    # 紧贴闭标签的 ] 串
    (re.compile(r'(</(?:span|a)>)\]+'), r'\1'),
    # span 内容整体被 [ ] 包裹（目录条目）
    (re.compile(r'(<span class="(?:italic|bold|small|small1|calibre10|calibre11|calibre12)">)'
                r'\[([^\[\]<>]+)\](</span>)'), r'\1\2\3'),
    # 空列表项（会导致目录编号整体错位）
    (re.compile(r'<li class="calibre8"></li>\s*'), ''),
    # 坏链接残迹： ] [[[text]]](url)  /  [[text]]
    (re.compile(r'\]\[\[\[([^\[\]<>]+)\]\]\]\([^)]*\)'), r'\1'),
    (re.compile(r'\[\[([^\[\]<>]+)\]\]'), r'\1'),
    (re.compile(r'\[\s*\]\s*(?=<span)'), ''),
    (re.compile(r'\[\[\s*\]\]\]\([^)]*\)'), ''),
    (re.compile(r'\(https?://[^)\s]*\)(?=</p>)'), ''),
    # 图注： "1. Moscow, ca 1950." 被写成 "[ 莫斯科，]{.italic}ca ..."
    (re.compile(r'\[([^\[\]<>]+)\](?=<span class="italic">)'), r'\1'),
    # 版权页/索引零星残留
    (re.compile(r'\[(p\. [\d–\-,\s]+)\]'), r'\1'),
    (re.compile(r'R\[(\d+)\]'), r'R\1'),
    (re.compile(r'\[([^\[\]<>]+)\](?=<span class="bold">)'), r'\1'),
]


def drop_unpaired_brackets(t):
    """删除某个文本节点内无法配对的孤立方括号。

    合法补注总是成对出现，因此只删孤立的。
    """
    parts = re.split(r'(<[^>]+>)', t)
    removed = 0
    for i, p in enumerate(parts):
        if p.startswith('<'):
            continue
        stack, drop = [], set()
        for j, ch in enumerate(p):
            if ch == '[':
                stack.append(j)
            elif ch == ']':
                if stack:
                    stack.pop()
                else:
                    drop.add(j)
        drop.update(stack)
        if drop:
            parts[i] = ''.join(c for j, c in enumerate(p) if j not in drop)
            removed += len(drop)
    return ''.join(parts), removed


def fix_html_brackets(html):
    """清理 HTML 中的方括号残留，返回 (新 HTML, 修改处数)。"""
    n = 0
    for rx, rep in RULES:
        html, k = rx.subn(rep, html)
        n += k
    html, k = drop_unpaired_brackets(html)
    n += k
    return html, n


if __name__ == '__main__':
    import sys

    for path in sys.argv[1:]:
        with open(path, encoding='utf-8') as f:
            src = f.read()
        out, n = fix_html_brackets(src)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print(f"{path}: {n} 处")
