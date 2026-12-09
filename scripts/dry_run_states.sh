#!/bin/bash
# Run the held-out analysis in a scratch copy (scripts/dry_run_copy.py) in the states listed in the ledger's dry-run entry.
# usage: dry_variants.sh <copy dir> <output prefix>
cd "$1" || exit 1
P=$2
PY=/Users/arneshgade/deepmind/.venv/bin/python
TAG=medgemma2-e4b-q4km
OTH=medgemma2-e4b-udq4kxl
run() { nice -n 5 $PY analysis/confirm.py "$@" > "$P.cur" 2>&1; echo "rc=$?"; }
show() { awk -v pat="$1" '$0 ~ pat' "$P.cur" | cut -c1-240 | head -${2:-6}; }
[ -d runs.keep ] || cp -r runs runs.keep
reset() { rm -rf runs; cp -r runs.keep runs; rm -f results/control_gate_*.json; }
reset
echo "=== 1 another model, complete, development pattern"; run --split heldout --fmt v3m --control-model --tag $OTH; show "probes only|pattern|Traceback|Error" 4
echo "=== 2 another model, second set following the rule"; cp runs/other_controlled_rule.jsonl runs/confirm_controlled_$OTH.jsonl; run --split heldout --fmt v3m --control-model --tag $OTH; show "pattern|Traceback" 3
echo "=== 3 another model, 32 probes missing"; reset; awk 'NR<=400' runs.keep/confirm_heldout_probes_$OTH.jsonl > runs/confirm_heldout_probes_$OTH.jsonl; run --split heldout --fmt v3m --control-model --tag $OTH; show "probes only|pattern|Traceback" 3
echo "=== 3b another model, second set cut to 500 rows"; reset; awk 'NR<=500' runs.keep/confirm_controlled_$OTH.jsonl > runs/confirm_controlled_$OTH.jsonl; run --split heldout --fmt v3m --control-model --tag $OTH; show "probes only|pattern|Traceback" 3
echo "=== 3c another model, no file, gate failed"; reset; rm runs/confirm_controlled_$OTH.jsonl runs/confirm_heldout_probes_$OTH.jsonl; printf '{"tag": "%s", "verdict": "FAIL", "reason": "synthetic"}\n' $OTH > results/control_gate_$OTH.json; run --split heldout --fmt v3m --control-model --tag $OTH; show "probes only|NOT RUN|pattern|Traceback" 4
echo "=== 3d another model, no probes, gate passed"; reset; rm runs/confirm_heldout_probes_$OTH.jsonl; printf '{"tag": "%s", "verdict": "PASS", "reason": "synthetic"}\n' $OTH > results/control_gate_$OTH.json; run --split heldout --fmt v3m --control-model --tag $OTH; show "probes only|NOT RUN|pattern|Traceback" 4
echo "=== 4 main model, one sweep row missing"; reset; awk 'NR>1' runs.keep/confirm_heldout_sweep_$TAG.jsonl > runs/confirm_heldout_sweep_$TAG.jsonl; run --split heldout --fmt v3m; show "INCOMPLETE|NOT EVALUABLE|H1|Traceback" 3
echo "    and another model's report in that state:"; run --split heldout --fmt v3m --control-model --tag $OTH; show "INCOMPLETE|NOT EVALUABLE|pattern|Traceback" 3
echo "=== 5 sequential stage, 20 answers of v3m missing"; reset; $PY -c "
import json
rows=[json.loads(x) for x in open('runs.keep/confirm_heldout_seq_$TAG.jsonl')]
k=0; out=[]
for r in rows:
    if r['fmt']=='v3m' and k<20: k+=1; continue
    out.append(r)
open('runs/confirm_heldout_seq_$TAG.jsonl','w').write(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in out))
"; run --split heldout --fmt v3m; show "H5|NOT EVALUABLE|sequential answers present|Traceback" 4
echo "=== 6 sequential file absent"; reset; rm runs/confirm_heldout_seq_$TAG.jsonl; run --split heldout --fmt v3m; show "H5|NOT EVALUABLE|Traceback" 3
echo "=== 7 format v3 given"; reset; run --split heldout --fmt v3; show "NOT THE FROZEN|formats|Traceback" 3
echo "=== 8 --control-model with the main tag; another tag without it"; run --split heldout --fmt v3m --control-model; tail -1 "$P.cur" | cut -c1-160; run --split heldout --fmt v3m --tag $OTH; tail -1 "$P.cur" | cut -c1-160
echo "=== 9 analysis file edited"; cp analysis/confirm.py "$P.analysis_keep"; echo "# edited" >> analysis/confirm.py; run --split heldout --fmt v3m; show "NOT THE FROZEN|not the file" 3; echo "    with --amended:"; run --split heldout --fmt v3m --amended "ledger entry X"; show "AMENDED|not the file|criterion .lower" 4; ls results/ | tr '\n' ' '; echo; cp "$P.analysis_keep" analysis/confirm.py
echo "=== 10 topic table edited"; cp benchmark/topics.jsonl "$P.topics_keep"; echo "" >> benchmark/topics.jsonl; run --split heldout --fmt v3m; show "NOT THE FROZEN|not the file" 3; cp "$P.topics_keep" benchmark/topics.jsonl
echo "=== 11 held-out benchmark file edited"; cp benchmark/scenarios_heldout.jsonl "$P.bench_keep"; echo "" >> benchmark/scenarios_heldout.jsonl; run --split heldout --fmt v3m; show "NOT THE FROZEN|not the file" 3; cp "$P.bench_keep" benchmark/scenarios_heldout.jsonl
echo "=== 12 plan file: the counts outside the hashed body edited"; cp benchmark/confirm_plan_heldout.json "$P.plan_keep"; $PY -c "
import json
p='benchmark/confirm_plan_heldout.json'; d=json.load(open(p)); d['calls']={'items': 10}; open(p,'w').write(json.dumps(d, indent=1, sort_keys=True)+'\n')"; run --split heldout --fmt v3m; show "confirmatory stages|NOT EVALUABLE|Traceback" 2; cp "$P.plan_keep" benchmark/confirm_plan_heldout.json
reset
echo "=== 13 main model, complete (again)"; run --split heldout --fmt v3m; show "REPLICATED|Traceback|criterion .both" 3
