import json, re, io, os
LEAD, TAIL, GAP_END = 0.30, 0.45, 2.8
vo = json.load(io.open('build/vo.json', encoding='utf-8'))
PUN = '，。：？、！；'
shots = []; t = 0.0
for s in vo:
    text = s['text']; words = s['words']
    # char -> time map
    ct = [None] * len(text); pos = 0; spans = []
    for w in words:
        tok = w['w']; i = text.find(tok, pos)
        if i < 0:  # tolerate spacing differences
            i = pos
            while i < len(text) and text[i] in PUN + ' 「」': i += 1
        n = len(tok)
        for k in range(n):
            if i + k < len(text): ct[i + k] = round(w['t'] + w['d'] * k / max(n, 1), 3)
        spans.append((i, i + n, w['t'], w['t'] + w['d'])); pos = i + n
    last = None
    for i in range(len(text) - 1, -1, -1):
        if ct[i] is None: ct[i] = last if last is not None else spans[-1][3]
        else: last = ct[i]
    # phrases
    phr = []; start = 0
    for i, ch in enumerate(text):
        if ch in PUN:
            seg = text[start:i].strip()
            if seg: phr.append([start, i, seg, ch])
            start = i + 1
    if text[start:].strip(): phr.append([start, len(text), text[start:].strip(), ''])
    # merge short neighbours (same sentence) up to 15 chars
    merged = []
    for p in phr:
        if merged and merged[-1][3] in '，、' and len(merged[-1][2]) + len(p[2]) <= 14:
            m = merged[-1]; m[1] = p[1]; m[2] = m[2] + '，' + p[2]; m[3] = p[3]
        else: merged.append(list(p))
    subs = []
    for a, b, seg, _ in merged:
        ws = [sp for sp in spans if sp[0] >= a and sp[0] < b]
        subs.append({'t0': round(ws[0][2], 3), 't1': round(ws[-1][3], 3), 'text': seg})
    for i in range(len(subs) - 1): subs[i]['t1'] = max(subs[i]['t1'], subs[i + 1]['t0'] - 0.04)
    subs[-1]['t1'] += 0.35
    lead = 0.45 if s['n'] == 1 else LEAD
    dur = spans[-1][3] + lead + (1.0 if s['n'] == 1 else TAIL)
    shots.append({'n': s['n'], 'start': round(t, 3), 'vo': round(t + lead, 3), 'dur': round(dur, 3), 'text': text, 'ct': ct, 'caption': s['caption'], 'subs': subs})
    t += dur
total = round(t + GAP_END, 3)
from pathlib import Path
R = str(Path(os.environ.get('CLAUDE_SAFETY_GUIDE', Path(__file__).resolve().parents[3]))) + '/'
nft = io.open(R + 'host/ubuntu/egress-guard.nft', encoding='utf-8').read().rstrip('\n').split('\n')
ut = [l for l in io.open('build/unittest.txt', encoding='utf-8').read().split('\n')]
tests = [re.sub(r' \(.*?\)', '', l) for l in ut if l.endswith('... ok')]
ran = [l for l in ut if l.startswith('Ran ')][0]
blocked = io.open('build/blocked.txt', encoding='utf-8').read().strip().split('\n')
passed = io.open('build/passed.txt', encoding='utf-8').read().strip().split('\n')
data = {'shots': shots, 'total': total, 'nft': nft, 'tests': tests, 'ran': ran, 'blocked': blocked, 'passed': passed,
        'help': json.load(open('web/assets/help-box.json')), 'table': json.load(open('web/assets/readme-table.json'))}
io.open('web/data.js', 'w', encoding='utf-8').write('window.DATA=' + json.dumps(data, ensure_ascii=False) + ';')
json.dump({'shots': [{k: s[k] for k in ('n', 'start', 'vo', 'dur')} for s in shots], 'total': total}, open('build/timing.json', 'w'))
print('total', total, len(nft), len(tests), ran)
for s in shots: print(s['n'], s['start'], s['dur'], ' | '.join(x['text'] for x in s['subs']))
