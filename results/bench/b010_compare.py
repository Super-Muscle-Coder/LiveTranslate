import json,glob,sys
O='E:/LiveTranslate_work/'
def items(d):
    r=json.load(open(glob.glob(d)[0]+'/text_translation_result.json',encoding='utf-8'))
    return {i['sentence_id'] if 'sentence_id' in i else i['index']:i['translation'] for i in r['items']}, r['items'][0].keys()
pairs=[('test vi->en',O+'out_b010/b010-test-vi-*',O+'out_s5/s5v3-vi-r0-*'),('test en->vi',O+'out_b010/b010-test-en-*',O+'out_s5/s5v3-en-r0-*'),
('dev vi->en',O+'out_b010/b010-dev-vi-*',O+'out/v3c-vi-1-r0-*'),('dev en->vi',O+'out_b010/b010-dev-en-*',O+'out/v3c-en-1-r0-*')]
for n,a,b in pairs:
    A,_=items(a);B,_=items(b)
    bad=[k for k in A if A[k]!=B.get(k)]
    print(f"{n}: {len(A)-len(bad)}/{len(A)} identical (ref has {len(B)}); mismatches={bad[:5]}")
