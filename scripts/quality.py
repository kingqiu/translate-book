"""Local structural checks, edition-safe revisions and explicit Codex review records."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import book_profile as bp
from book_profile import read, digest, write_json, require, filled
from glossary import load_glossary, term_hash
from manifest import file_hash, read_output_text, load_manifest
from meta import load_meta
import run_state

REVIEW = 'translation_review.json'
WHOLE = 'whole_review.json'
STRUCTURE = {
    'headings': r'(?m)^(#{1,6})[ \t]+',
    'destinations': r'!?\[[^\]\n]*\]\(\s*<?([^>\s)]+)',
    'images': r'!\[[^\]\n]*\]\(\s*<?([^>\s)]+)',
    'html_refs': r"""(?i)\b(?:src|href|id)\s*=\s*["']([^"']+)["']""",
    'anchors': r'\{#([^\s}]+)',
    'footnotes': r'\[\^([^\]\n]+)\]',
    'code': r'(?ms)^```[^\n]*\n.*?^```|^~~~[^\n]*\n.*?^~~~|`[^`\n]+`',
    'math': r'(?s)\$\$.*?\$\$|\\\(.*?\\\)|\\\[.*?\\\]|\$[^\s$][^\n$]*?\$',
    'numbers': r'(?<![A-Za-z0-9])[-+−]?\d+(?:[.,]\d+)*[%％]?',
}


def checks(src, out, terms, zh):
    flags = {}
    for k, rx in STRUCTURE.items():
        a, b = re.findall(rx, src), re.findall(rx, out)
        if k == 'numbers':
            a, b = ([x.replace('％','%').replace('−','-') for x in v] for v in (a,b))
        if (a != b if k == 'headings' else Counter(a) != Counter(b)):
            flags[k] = dict(lost=list((Counter(a)-Counter(b)).elements())[:8],
                            added=list((Counter(b)-Counter(a)).elements())[:8])
    a, b = (re.split(r'\n\s*\n', x.strip()) for x in (src, out))
    if len(a) != len(b):
        flags['paragraphs'] = [len(a),len(b)]
    if len(src)>120 and (len(out) < len(src)*0.12 or len(out)>len(src)*4):
        flags['length'] = [len(src),len(out)]
    if zh:
        # Match scope per paragraph when possible, so nearby negatives do not mask lost qualifications.
        pairs = list(zip(a,b)) if len(a)==len(b) else [(src,out)]
        for k, en, cn in (
            ('not_necessarily', r"\b(?:not necessarily|need not|doesn['’]t necessarily|cannot guarantee)\b",
             '未必|不一定|并非必然|不必然|未见得|不见得|无法保证|不能保证|不保证|不必|不一定会|可能不'),
            ('only_if', r'\bonly if\b', '只有|仅当|仅在|才|前提|必须|除非'),
            ('lower_bound', r'\bat least\b', '至少|不低于|不少于|及以上|以上|最少|≥'),
            ('upper_bound', r'\bat most\b', '至多|不超过|最多|及以下|以下|≤'),
        ):
            affected = [i for i,(left,right) in enumerate(pairs,1)
                        if re.search(en,left,re.I) and not re.search(cn,right)]
            if affected:
                flags[k] = affected
        for kind, en, cn in (
            ('negative', r"\b(?:not|no|never|neither|without|cannot|unless)\b|n['’]t\b", '不|没|未|无|非|否|除非|别|莫|难以|不能|缺乏|从未'),
            ('qualification',r'\b(?:may|might|could|perhaps|probably|possibly|suggests?|apparently|allegedly)\b',
             '可能|或|也许|大概|似|据|看[来出]|表明|暗示|提示|推测|恐怕|可以|能|未必|不一定|有望|说不定')):
            n = len(re.findall(en, src, re.I))
            if n > len(re.findall(cn, out)):
                flags[kind] = n
        if re.search('[A-Za-z]{3}',src) and not re.search('[\u3400-\u9fff]',out):
            flags['no_chinese'] = True
    for term in terms:
        mode = term.get('mode','fixed')
        if mode == 'fixed' and term['target'] not in out:
            flags.setdefault('fixed', []).append(term['source'])
        if mode == 'verbatim':
            for form in [term['source']] + term.get('aliases', []):
                if src.count(form) != out.count(form):
                    flags.setdefault('verbatim', []).append(form)
        if mode in ('contextual','person'):
            flags.setdefault('verify_context', []).append(term['source'])
    return flags


def records(d):
    p = d/REVIEW
    return json.loads(read(p)) if p.exists() else {}


def scan(d):
    book = bp.load_book(d)
    require(book, 'Profile required')
    g = load_glossary(d/'glossary.json')
    reviewed = records(d)
    ids = list(book['scoped'])
    outputs = {c:read_output_text(d/f'output_{c}.md') or '' for c in ids}
    manifest = load_manifest(d)
    hashes = {r['id']:r.get('source_hash') for r in manifest['chunks']} if manifest else {}
    rubric = read(bp.ROOT/'translation-review.md')
    report = {}
    for i,c in enumerate(ids):
        source = d/f'{c}.md'
        require(not hashes.get(c) or hashes[c] == file_hash(source), f'{c}: source differs from manifest')
        src, out = read(source), outputs[c]
        if not out.strip():
            report[c] = {'state':'missing_or_blank'}
            continue
        terms = bp.local_terms(g, src)
        flags = checks(src,out,terms,book['profile']['target_lang'].lower().startswith('zh'))
        prev = outputs[ids[i-1]][-350:] if i else ''
        nxt = outputs[ids[i+1]][:350] if i+1<len(ids) else ''
        if prev and len(out.strip()) >= 20 and prev.strip().endswith(out.strip()[:20]):
            flags['boundary_repeat'] = True
        key = digest([src, out, bp.signature(book,c), [term_hash(t) for t in terms], rubric, flags])
        prior = reviewed.get(c,{})
        state = prior.get('state','review') if prior.get('key') == key else 'review'
        report[c] = dict(state=state, key=key, flags=flags, boundary_key=digest([prev,out[:350],out[-350:],nxt]))
        if state == 'revise':
            report[c]['reason'] = prior.get('reason')
    return report


def review(d, data):
    require(isinstance(data, dict) and data, 'Expected reviews keyed by chunk')
    report = scan(d)
    result = records(d)
    passed = []
    for cid, finding in data.items():
        row = report[cid]
        require(isinstance(finding,dict) and row.get('key') and finding.get('key') == row['key'],
                f'{cid}: stale review or missing output')
        require(finding.get('state') in ('passed','revise'), 'Expected passed or revise')
        require(all(filled(finding.get(k)) for k in ('fidelity','genre')), 'Give fidelity and genre findings')
        if finding['state'] == 'passed':
            require(all(filled(finding.get('resolved',{}).get(k)) for k in row['flags']),
                    f'{cid}: explain each flag before accepting')
            passed.append(cid)
        else:
            require(filled(finding.get('reason')), 'Give repair reason')
        result[cid] = finding
    if passed:
        run_state.record_chunks(str(d), passed)
    write_json(d/REVIEW, result)
    return {'passed': passed, 'revise':sorted(set(data)-set(passed))}


def queue(d):
    report = scan(d)
    plan = run_state.plan(str(d))
    todo = set(plan['review_chunk_ids'] + plan['translation_chunk_ids'])
    actions = {'translate':[], 'review':[], 'revise':[], 'passed':[]}
    for cid,row in report.items():
        if row['state'] == 'missing_or_blank':
            action = 'translate' if not (d/f'output_{cid}.md').exists() else 'revise'
        elif row['state'] == 'revise':
            action = 'revise'
        elif row['state'] == 'review' or cid in todo:
            action = 'review'
        else:
            action = 'passed'
        actions[action].append(cid)
    return actions


def replace(d, cid, expected):
    """Publish a reviewed repair from a separate candidate, preserving the previous pair."""
    require(cid in bp.chunk_ids(d), 'Unknown chunk')
    old = d/f'output_{cid}.md'
    candidate = d/'revisions'/f'output_{cid}.md'
    require(old.is_file() and not old.is_symlink() and file_hash(old) == expected, 'Draft changed; compare again')
    require(not candidate.is_symlink() and read(candidate).strip(), 'Empty or invalid candidate')
    require(file_hash(candidate) != expected,'No change')
    meta = candidate.with_suffix('.meta.json')
    load_meta(meta)
    folder = d/'history'
    folder.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix=cid+'-',dir=folder))
    for f in [old, old.with_suffix('.meta.json'), d/'run_state.json', d/REVIEW, d/WHOLE]:
        if f.exists():
            shutil.copy2(f, dest/f.name)
    require(file_hash(old) == expected,'Draft changed during backup')
    candidate.replace(old)
    meta.replace(old.with_suffix('.meta.json'))
    return dict(backup=str(dest), next='scan and review the revised chunk, then check adjacent boundaries')


def whole_key(d):
    book = bp.load_book(d)
    require(book, 'Profile required')
    pilot = bp.check_pilot(book)
    report = scan(d)
    incomplete = [c for c,r in report.items() if r['state'] != 'passed']
    require(not incomplete, f'Pending chunk reviews: {incomplete[:12]}')
    state = run_state.plan(str(d))
    require(len(state['unchanged_chunk_ids']) == len(report), 'Pending source, policy or output changes')
    return digest([pilot, [[c,row['key'],row['boundary_key']] for c,row in report.items()]])


def approve(d, data):
    key = whole_key(d)
    require(isinstance(data,dict) and data.get('key')==key and data.get('passed') is True,
            'Stale or incomplete whole-book review')
    require(all(filled(data.get(k)) for k in ('continuity','terminology','headings','voice')),
            'Document continuity, terminology, headings and voice')
    write_json(d/WHOLE,data)
    return {'ready':True}


def verify(d):
    saved = json.loads(read(d/WHOLE))
    require(saved.get('key')==whole_key(d) and saved.get('passed') is True, 'Whole-book review stale')
    return {'ready':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cmd',choices=['scan','review','queue','replace','whole-key','approve','verify'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--chunk',help='Limit scan to one chunk, or select revision target')
    parser.add_argument('--expected',help='SHA-256 of existing translation before repair')
    a=parser.parse_args()
    d=a.directory
    if a.cmd in ('review','approve'):
        result = (review if a.cmd=='review' else approve)(d,json.load(sys.stdin))
    elif a.cmd=='replace':
        result=replace(d,a.chunk,a.expected)
    elif a.cmd=='whole-key':
        result={'key':whole_key(d)}
    else:
        result={'verify':verify,'queue':queue,'scan':scan}[a.cmd](d)
    if a.cmd=='scan' and a.chunk:
        result={a.chunk:result[a.chunk]}
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError) as e:
        raise SystemExit(str(e))
