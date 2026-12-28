import asyncio, json, re, sys, os, io
import edge_tts
VOICE='zh-CN-YunxiNeural'; RATE='+8%'
src=io.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '脚本-v7.md'),encoding='utf-8').read().split('## 四、')[0]
shots=[(int(a),t.strip(),re.search('口播：(.*)',b).group(1).strip(),re.search('字幕：(.*)',b).group(1).strip())
       for a,t,b in re.findall(r'镜 (\d+) · ([^\n]+)\n(.*?)(?=\n镜 \d+ ·|\n### |\Z)',src,flags=re.S)]
# Spoken-only substitutions for polyphonic characters (subtitles keep the script text).
# 长得多: could be read zhang3; 常 is an unambiguous homophone of chang2.
# 一间隔出来: the engine segments 间隔 (jian4ge2); a space makes 间 a measure word (jian1).
# 二十行: 航 pins the reading to hang2 (not xing2).
# 走运营商 / 开视频会议: the engine segments 走运|营商 and 开视|频; a space restores the word boundary.
# 一行设置 / 这一行直接: the engine reads this 行 as xing2 (measured against 航 and 形 renderings); 航 pins hang2.
SAY={'长得多':'常得多','一间隔出来':'一间 隔出来','二十行':'二十航','走运营商':'走 运营商','开视频会议':'开 视频会议','一行设置':'一航设置','这一行直接':'这一航直接'}
ONLY=[int(x) for x in sys.argv[1:]]
async def one(n,text):
    for k,v in SAY.items(): text=text.replace(k,v)
    for attempt in range(5):
        try:
            c=edge_tts.Communicate(text,VOICE,rate=RATE,boundary='WordBoundary')
            words=[]; audio=b''
            async for ch in c.stream():
                if ch['type']=='audio': audio+=ch['data']
                elif ch['type']=='WordBoundary': words.append({'t':ch['offset']/1e7,'d':ch['duration']/1e7,'w':ch['text']})
            if audio and words:
                open('vo/shot%02d.mp3'%n,'wb').write(audio); return words
        except Exception as e:
            print('retry',n,attempt,type(e).__name__); await asyncio.sleep(2+attempt*2)
    raise SystemExit('failed shot %d'%n)
async def main():
    old={s['n']:s for s in json.load(io.open('build/vo.json',encoding='utf-8'))} if ONLY else {}
    out=[]
    for n,title,text,cap in shots:
        if ONLY and n not in ONLY: out.append(old[n]); continue
        w=await one(n,text); out.append({'n':n,'title':title,'text':text,'caption':cap,'words':w}); print(n,len(text),len(w),'%.2f'%(w[-1]['t']+w[-1]['d']), ' '.join(x['w'] for x in w))
    json.dump(out,io.open('build/vo.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
asyncio.run(main())
