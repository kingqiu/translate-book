#!/usr/bin/env python3
"""book_doc.html 排版后处理（非虚构版式）。

merge_and_build.py 只负责把 markdown 套进模板；有些版式需要知道"这段属于哪个章节"，
而纯 CSS 无法表达（没有 :has() 之类的祖先/后续选择器可用）。这里按文档位置补类名：

  * 参考文献区（h1「参考文献」到下一个 h1 之间）
      - 分节标签（导论 / 第N章 …）  -> class="bib-section"
      - 其余每一条引文              -> class="bib"（悬挂缩进）
  * 正文之前的扉页
      - 献词                        -> class="fm"
      - 版权页等其余信息            -> class="copy"

仅根据本书现有标题标记参考文献分节。保留所有正文和标题原文。
"""
import re
import sys
from pathlib import Path

FM_MARKERS = ('献给我',)


def text_of(html_fragment):
    return re.sub(r'<[^>]+>', '', html_fragment).strip()


def add_class(p_tag, cls):
    """给 <p> 开标签加类名，已存在则合并。"""
    m = re.match(r'<p(\s[^>]*)?>', p_tag)
    if not m:
        return p_tag
    attrs = m.group(1) or ''
    cm = re.search(r'class="([^"]*)"', attrs)
    if cm:
        classes = cm.group(1).split()
        if cls not in classes:
            classes.append(cls)
        new_attrs = attrs[:cm.start()] + f'class="{" ".join(classes)}"' + attrs[cm.end():]
    else:
        new_attrs = attrs + f' class="{cls}"'
    return f'<p{new_attrs}>'


def process(path):
    html = Path(path).read_text(encoding='utf-8')
    stats = {'bib': 0, 'bib_section': 0, 'fm': 0, 'copy': 0, 'renamed': 0}

    h1s = [(m.start(), text_of(m.group(1)))
           for m in re.finditer(r'<h1[^>]*>(.*?)</h1>', html, re.S)]
    titles = {t for _, t in h1s}
    if not h1s:
        print('  no <h1> found; nothing to do')
        return stats

    # ---- 1. 参考文献区 -------------------------------------------------
    bib_start = next((p for p, t in h1s if t == '参考文献'), None)
    if bib_start is not None:
        after = [p for p, t in h1s if p > bib_start]
        bib_end = after[0] if after else len(html)
        seg = html[bib_start:bib_end]

        def tag_bib(m):
            body = m.group(2)
            t = text_of(body)
            if t and t in titles:
                stats['bib_section'] += 1
                return add_class(m.group(1), 'bib-section') + body + '</p>'
            stats['bib'] += 1
            return add_class(m.group(1), 'bib') + body + '</p>'

        seg = re.sub(r'(<p(?:\s[^>]*)?>)(.*?)</p>', tag_bib, seg, flags=re.S)
        html = html[:bib_start] + seg + html[bib_end:]

    # ---- 2. 正文之前的扉页 ---------------------------------------------
    body_start = next((p for p, t in h1s if t == '引言'), None)
    if body_start is not None:
        head, tail = html[:body_start], html[body_start:]

        def tag_fm(m):
            t = text_of(m.group(2))
            if any(k in t for k in FM_MARKERS):
                stats['fm'] += 1
                return add_class(m.group(1), 'fm') + m.group(2) + '</p>'
            stats['copy'] += 1
            return add_class(m.group(1), 'copy') + m.group(2) + '</p>'

        head = re.sub(r'(<p(?:\s[^>]*)?>)(.*?)</p>', tag_fm, head, flags=re.S)
        html = head + tail

    Path(path).write_text(html, encoding='utf-8')
    return stats


if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv) > 1 else 'book_doc.html'
    s = process(p)
    print(f'  bib={s["bib"]} bib-section={s["bib_section"]} fm={s["fm"]} '
          f'copy={s["copy"]} 章名归一={s["renamed"]}')
