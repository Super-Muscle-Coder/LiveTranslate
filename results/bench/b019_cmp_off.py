import json,glob
def finals(p, clips):
    ev=[json.loads(l) for l in open(p,encoding='utf8')]
    man=json.load(open(p.replace('log_events.jsonl','run_manifest.json')))
    off=[c for c in man['clip_offsets'] if c['clip_id'] in clips]
    end=max(c['end_stream_ms'] for c in off)
    f=[e for e in ev if e['event']=='final_emitted' and e['stream_ms'] is not None and e['stream_ms']<=end+3000]
    return [e['text'] for e in f]
a=glob.glob('E:/LiveTranslate_work/out_b015v3_vi/*/log_events.jsonl')[0]
b=glob.glob('E:/LiveTranslate_work/out_b019_check_off/*/log_events.jsonl')[0]
ids={'vi-dev-001','vi-dev-002'}
fa,fb=finals(a,ids),finals(b,ids)
print(len(fa),len(fb)); same=sum(x==y for x,y in zip(fa,fb)); print('identical by position',same,'of',min(len(fa),len(fb)))
for x,y in zip(fa,fb):
    if x!=y: print('A:',ascii(x)[:90]);print('B:',ascii(y)[:90])
