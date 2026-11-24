"""B-020: build 6 test orders from dev orders. Changes only data path, clip ids (from wav file names), prefix paths/label."""
import json, os, glob, re
R="E:/LiveTranslate/results/bench"; D="E:/LiveTranslateData/datasets"
for k in ["vi","en","ru"]:
    ds=f"{D}/v5test-{k}-longform-v3"
    for p in ["manifest","answer_key"]:
        pass
    assert os.path.isfile(ds+"/dataset_manifest.json") and os.path.isfile(ds+"/answer_key.json")
    ids=sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(ds+"/audio/*.wav"))
    assert len(ids)==40 and ids==[f"{k}-test-{i:03d}" for i in range(1,41)], (k,len(ids))
    for flag,src in [("off",f"{R}/b015_orders/v3_order_{k}.json"),("on",f"{R}/b019b_orders/order_{k}_on.json")]:
        o=json.load(open(src))
        o["dataset_dir"]=ds; o["clip_ids"]=ids
        n=f"{k}_{flag}"
        o["engine_data_root"]=f"E:/LiveTranslate_work/engine_data_b020_{n}"
        o["out_dir"]=f"E:/LiveTranslate_work/out_b020_{n}"
        o["label"]=f"b020-{k}_{flag}"
        out=f"{R}/b020_orders/order_{n}.json"
        assert not os.path.exists(out)
        json.dump(o,open(out,"w"),indent=1)
        print(out)
