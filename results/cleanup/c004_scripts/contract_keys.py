import sys, importlib, tomllib
sys.path.insert(0, r"E:\LiveTranslate\bench"); sys.path.insert(0, r"E:\LiveTranslate\bench\tests\contract")
from contract_types import object_keys, common_types
types = common_types()
MAP = {  # const -> contract type
 "DIRECTION_KEYS":"direction","TUNING_KEYS":"session_tuning","CLIP_OFFSET_KEYS":"clip_offset","SESSION_SUMMARY_KEYS":"session_summary",
 "RUN_MANIFEST_KEYS":"run_manifest","WEB_REPLAY_ORDER_KEYS":"web_replay_order","WEB_READY_INFO_KEYS":"web_ready_info","RESOURCE_SAMPLE_KEYS":"resource_sample",
 "ORDER_KEYS":None,"MANIFEST_KEYS":None,"ENGINE_ORDER_KEYS":"text_translation_order","QUERY_KEYS":None,"PERCENTILE_KEYS":"percentile_pair",
 "LATENCY_KEYS":"latency_stats","RESOURCE_KEYS":"resource_stats","CLIP_SCORE_KEYS":"clip_score","RUN_SCORE_KEYS":"run_score",
 "SENTENCE_SCORE_KEYS":"text_sentence_score","STATS_KEYS":"text_score_stats","TEXT_SCORE_KEYS":"text_score","REPORT_KEYS":"findings_report","SUGGESTION_KEYS":"suggestion"}
OVR = {("run_text_eval","ORDER_KEYS"):"text_eval_order",("run_text_eval","MANIFEST_KEYS"):"text_eval_manifest",("run_text_eval","QUERY_KEYS"):"text_eval_query",
       ("score_text_eval","ORDER_KEYS"):"text_score_order",("summarize_runs","ORDER_KEYS"):"summary_order",("score_run","QUERY_KEYS"):"score_query"}
ok=bad=0
for wf in ["run_replay","run_text_eval","score_run","score_text_eval","summarize_runs","validate_dataset","build_pack"]:
    m = importlib.import_module(f"workflows.{wf}.entities")
    for name in dir(m):
        if name.endswith("_KEYS") and name.isupper():
            t = OVR.get((wf,name), MAP.get(name))
            if t is None: print("UNMAPPED", wf, name); continue
            want = object_keys(t); got = list(getattr(m,name))
            if want==got: ok+=1
            else: bad+=1; print("MISMATCH", wf, name, t, "\n  contract:", want, "\n  code    :", got)
print("const checks ok", ok, "bad", bad)
# toml lists
def tl(wf): return tomllib.load(open(rf"E:\LiveTranslate\bench\workflows\{wf}\configs.toml","rb"))
def walk(d,pre=""):
    for k,v in d.items():
        if isinstance(v,dict): yield from walk(v,pre+k+".")
        elif k.endswith("_keys") and isinstance(v,list): yield pre+k, v
TM={"manifest_keys":"dataset_manifest","clip_keys":"dataset_clip","term_keys":"term_reference","sentence_keys":"text_eval_sentence","summary_keys":"text_translation_summary",
    "result_keys":"text_translation_result","item_keys":"text_translation_item","order_keys":None,"report_keys":"findings_report","suggestion_keys":"suggestion","meta_keys":"text_score_meta"}
for wf in ["run_replay","run_text_eval","score_run","score_text_eval","summarize_runs","validate_dataset"]:
    for k,v in walk(tl(wf)):
        base=k.split(".")[-1]; t=TM.get(base)
        if wf=="score_text_eval" and base=="order_keys": t="text_score_order"
        if wf=="summarize_runs" and base=="order_keys": t="summary_order"
        if base=="tuning_keys": print("INFO", wf, k, v, "(not a contract type; keys of session_start detail)"); continue
        if t is None: print("UNMAPPED toml", wf, k); continue
        want=object_keys(t)
        print("toml", wf, k, "OK" if want==v else f"MISMATCH contract={want} code={v}")
