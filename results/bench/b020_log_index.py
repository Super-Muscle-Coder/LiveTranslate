import json,glob,os,csv,re
R="E:/LiveTranslate/results/bench"; idx={}
for k in ["vi","en","ru"]:
  for f in ["off","on"]:
    n=f"{k}_{f}"; d=glob.glob(f"E:/LiveTranslate_work/out_b020_{n}/*/")
    assert len(d)==1; d=d[0].rstrip("/\\").replace("\\","/")
    rows=list(csv.DictReader(open(f"{R}/b020_mem_{n}.csv")))
    ws=max(float(r["ws_mb"]) for r in rows); cm=max(float(r["commit_mb"]) for r in rows)
    paths={"run_dir":d,"log_events":d+"/log_events.jsonl","resource_samples":d+"/resource_samples.jsonl","run_manifest":d+"/run_manifest.json",
      "runs_json":f"{R}/b020_runs_{n}.json","stderr":f"{R}/b020_stderr_{n}.txt","mem_csv":f"{R}/b020_mem_{n}.csv","order":f"{R}/b020_orders/order_{n}.json","blocked_score":f"{R}/b020_scores_{n}.json"}
    for p in paths.values(): assert os.path.exists(p),p
    idx[n]={"set":f"v5test-{k}-longform-v3","flag":f,"paths":paths,"ws_peak_mb":ws,"commit_peak_mb":cm,
            "priority_seen":sorted({r["priority"] for r in rows}),"mem_samples":len(rows)}
json.dump(idx,open(f"{R}/b020_log_index.json","w"),indent=1)
for n,v in idx.items(): print(n,v["ws_peak_mb"],v["commit_peak_mb"],v["priority_seen"],os.path.getsize(v["paths"]["stderr"]),open(v["paths"]["blocked_score"]).read())
