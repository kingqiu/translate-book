"""Book-specific translation instructions. Only the current Codex session interprets text."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import tempfile

from chunk_context import get_neighbor_context
from glossary import load_glossary, format_terms_for_prompt, select_terms_for_chunk
from manifest import load_manifest

ROOT = Path(__file__).resolve().parent.parent / 'references'
GENRES = ('technology', 'popular-science', 'fiction', 'history', 'business',
          'philosophy', 'biography', 'psychology')
PROFILE = 'translation_profile.json'
DOSSIERS = 'dossiers.json'


def read(path):
    return path.read_text(encoding='utf-8')


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def write_json(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(f.name, path)


def require(test, why):
    if not test:
        raise ValueError(why)


def filled(s):
    return isinstance(s, str) and s.strip()


def chunk_ids(d):
    manifest = load_manifest(d)
    if manifest is None:
        ids = sorted(p.stem for p in d.glob('chunk*.md'))
    else:
        ids = []
        for row in sorted(manifest['chunks'], key=lambda x: x['order']):
            cid = row['id']
            require(row['source_file'] == f'{cid}.md' and row['output_file'] == f'output_{cid}.md',
                    f'Unexpected filenames for {cid}')
            ids.append(cid)
        require(len(ids) == manifest['chunk_count'], 'Chunk count mismatch')
    require(ids and len(set(ids)) == len(ids) and all(re.fullmatch(r'chunk\d+', c) for c in ids),
            'Check chunk IDs and manifest')
    return ids


def sample(d):
    ids = chunk_ids(d)
    selected = dict.fromkeys(ids[round((len(ids)-1)*k/4)] for k in range(5))
    heads, best = [], {}
    patterns = {'dialogue': r'["“「«]|^—', 'technical': r'`|\d[%％]|[=≥≤]',
                'quotation': r'^>|[\[【]\d+[\]】]', 'front': r'(?i)^(?:#+\s*)?(preface|introduction|contents|序言|前言|目录)\b'}
    for cid in ids:
        text = read(d / f'{cid}.md')
        for title in re.findall(r'^#{1,6}\s+(.+)$', text, re.M):
            heads.append([cid, title[:120]])
        for key, pattern in patterns.items():
            n = len(re.findall(pattern, text, re.M))
            if n > best.get(key, (0,))[0]:
                best[key] = (n, cid)
                if key == 'front':
                    selected.setdefault(cid, None)
    for _, cid in best.values():
        selected[cid] = None
    return dict(total=len(ids), outline=heads, suggested=list(selected),
                signals={k:v[1] for k,v in best.items()})


def scope(row, ids):
    start = ids.index(row.get('from', ids[0]))
    end = ids.index(row.get('to', ids[-1]))
    require(start <= end, 'Inverted chunk scope')
    return ids[start:end+1]


def load_book(directory):
    d = Path(directory)
    if not (d / PROFILE).exists():
        return None
    p = json.loads(read(d / PROFILE))
    ids = chunk_ids(d)
    require(isinstance(p, dict) and p.get('version') == 2, 'Expected translation_profile version 2')
    for k in ('target_lang', 'audience', 'voice', 'syntax', 'policy'):
        require(filled(p.get(k)), f'Missing profile field {k}')
    require(p.get('primary') in GENRES, 'Unknown primary genre')
    secondary = p.get('secondary', [])
    require(isinstance(secondary, list) and all(g in GENRES for g in secondary), 'Invalid secondary genres')
    require(isinstance(p.get('sections', []), list), 'Invalid sections')
    require(isinstance(p.get('sampled'), list) and p['sampled'] and all(c in ids for c in p['sampled']),
            'List the sampled chunks')
    config = d / 'config.txt'
    if config.exists():
        lang = re.search(r'(?m)^output_lang=(.+)$', read(config))
        if lang:
            require(p['target_lang'] == lang[1].strip(), 'Profile and config target languages differ')
    by_id = {cid: {'sections': [], 'dossiers': []} for cid in ids}
    for section in p.get('sections', []):
        require(isinstance(section, dict) and filled(section.get('rule')), 'Section needs a rule')
        require(isinstance(section.get('genres', []), list) and
                all(g in GENRES for g in section.get('genres', [])), 'Invalid local genres')
        for cid in scope(section, ids):
            by_id[cid]['sections'].append(section)
    entries = json.loads(read(d / DOSSIERS)) if (d / DOSSIERS).exists() else []
    require(isinstance(entries, list), 'dossiers.json must be an array')
    for row in entries:
        require(isinstance(row, dict) and row.get('kind') in ('person','concept','history'), 'Invalid dossier')
        require(all(filled(row.get(k)) for k in ('name', 'rule', 'evidence')), 'Incomplete dossier')
        require(row.get('from') in ids and row.get('evidence') in ids, 'Missing start/evidence chunk')
        require(ids.index(row['evidence']) <= ids.index(row['from']), 'Future evidence in dossier')
        for cid in scope(row, ids):
            by_id[cid]['dossiers'].append(row)
    return dict(path=d, profile=p, scoped=by_id, references={})


def active(book, cid):
    p = book['profile']
    local = book['scoped'][cid]
    genres = [p['primary']] + p.get('secondary', [])
    for row in local['sections']:
        genres.extend(row.get('genres', []))
    refs = ['translation-principles.md']
    if p['target_lang'].lower().startswith('zh'):
        refs.append('chinese-style.md')
    refs.extend('genres/'+g+'.md' for g in dict.fromkeys(genres))
    common = {k:v for k,v in p.items() if k not in ('sampled','sections','analysis')}
    cache = book['references']
    for f in refs:
        if f not in cache:
            cache[f] = read(ROOT/f)
    return dict(book=common, **local, rules={f:cache[f] for f in refs})


def signature(book, cid):
    if book is None:
        return None
    return digest(active(book, cid))


def local_terms(g, text):
    # Profiled runs use every actual hit. Frequency changes alone must not invalidate old work.
    if not g:
        return []
    return sorted(select_terms_for_chunk(g, text, top_n=0, max_terms=len(g['terms'])), key=lambda t:t['id'])


def packet(d, cid):
    book = load_book(d)
    require(book and cid in book['scoped'], 'Profile or chunk missing')
    context = active(book, cid)
    source = read(d/f'{cid}.md')
    terms = local_terms(load_glossary(d/'glossary.json'), source)
    context['terms'] = format_terms_for_prompt(terms)
    n = get_neighbor_context(d, cid+'.md', chars=800)
    if 'genres/fiction.md' in context['rules'] or book['profile'].get('avoid_spoilers'):
        n['next_excerpt'] = ''
    context['read_only_neighbors'] = n
    context['source_path'] = str((d/f'{cid}.md').resolve())
    context['output_path'] = str((d/f'output_{cid}.md').resolve())
    return context


def pilot_key(book):
    # A scoped change triggers local review, not a fresh book-wide pilot.
    p = book['profile']
    cid = next(iter(book['scoped']))
    common = active(book, cid)['book']
    names = ['translation-principles.md'] + ['genres/'+g+'.md' for g in [p['primary']]+p.get('secondary', [])]
    if p['target_lang'].lower().startswith('zh'):
        names.append('chinese-style.md')
    return digest([common, [read(ROOT/f) for f in names]])


def check_pilot(book):
    d = book['path']
    trial = json.loads(read(d/'pilot.json'))
    require(isinstance(trial, dict) and trial.get('profile_key') == pilot_key(book),
            'Pilot does not match current book policy')
    samples = trial.get('samples')
    require(isinstance(samples, list) and 1 <= len(samples) <= 3, 'Expected 1–3 pilot passages')
    if len(samples) < 2:
        require(filled(trial.get('short_reason')), 'Explain single passage for short input')
    seen = set()
    for item in samples:
        require(isinstance(item, dict) and all(filled(item.get(k)) for k in ('source','translation','review')),
                'Each pilot needs source, translation and review')
        cid = item.get('chunk')
        require(cid in book['scoped'] and item['source'] in read(d/f'{cid}.md'), 'Pilot source not found')
        require(item['source'] not in seen, 'Duplicate pilot passage')
        seen.add(item['source'])
    require(trial.get('passed') is True, 'Pilot review has not passed')
    return digest(trial)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cmd', choices=['sample','validate','packet','pilot'])
    parser.add_argument('directory', type=Path)
    parser.add_argument('chunk', nargs='?')
    a = parser.parse_args()
    if a.cmd == 'sample':
        result = sample(a.directory)
    elif a.cmd == 'packet':
        result = packet(a.directory, a.chunk)
    else:
        book = load_book(a.directory)
        require(book, 'Missing translation_profile.json')
        result = dict(chunks=len(book['scoped']), profile_key=pilot_key(book))
        if a.cmd == 'pilot':
            result['pilot_hash'] = check_pilot(book)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SystemExit(str(e))
