# For every 行 in the voiceover, synthesise the exact shot text three ways with the film's voice and rate:
#   a = as it is sent today, b = that 行 written 航 (only reading: hang2), c = that 行 written 形 (only reading: xing2)
# and store audio + word boundaries. The comparison is done by cmp.py; nobody has to listen.
import asyncio, json, io, re, sys, edge_tts
VOICE, RATE = 'zh-CN-YunxiNeural', '+8%'
vo = json.load(io.open('build/vo.json', encoding='utf-8'))
SAY = eval(re.search(r"^SAY=(\{.*\})$", io.open('gen_vo.py', encoding='utf-8').read(), flags=re.M).group(1))
out = sys.argv[1]
async def tts(text, path):
    for k in range(5):
        try:
            c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary='WordBoundary'); w = []; a = b''
            async for ch in c.stream():
                if ch['type'] == 'audio': a += ch['data']
                elif ch['type'] == 'WordBoundary': w.append([ch['offset'] / 1e7, ch['duration'] / 1e7, ch['text']])
            if a and w: open(path, 'wb').write(a); return w
        except Exception as e: await asyncio.sleep(2 + 2 * k)
    raise SystemExit('tts failed')
async def main():
    items = []
    for s in vo:
        sent = s['text']
        for k, x in SAY.items(): sent = sent.replace(k, x)
        for m in re.finditer('[行航]', sent):
            i = m.start(); tag = 's%02d_%03d' % (s['n'], i); it = {'shot': s['n'], 'i': i, 'ctx': sent[max(0, i - 6):i + 5], 'v': {}}
            for name, ch in (('a', sent[i]), ('a2', sent[i]), ('b', '航'), ('c', '形')):
                t = sent[:i] + ch + sent[i + 1:]; it['v'][name] = {'text': t, 'words': await tts(t, '%s/%s_%s.mp3' % (out, tag, name))}
            items.append(it); print(tag, it['ctx'])
    json.dump(items, io.open(out + '/items.json', 'w', encoding='utf-8'), ensure_ascii=False)
asyncio.run(main())
