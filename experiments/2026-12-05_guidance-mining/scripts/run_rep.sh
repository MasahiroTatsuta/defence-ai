#!/bin/bash
# 再現用：accepted の output_root から試合を集め、collect2 と deaths を流す
G=/private/tmp/claude-501/s/948434886420/scratchpad/guid
cd /Users/masahiro/dev/defence-ai/experiments
for d in "$@"; do
  roots=$(python3 -c "
import json,glob
for f in sorted(glob.glob('$d/accepted/*.json')):print(json.load(open(f))['output_root'])")
  tag=$(basename $d)
  nice -n 10 /Users/masahiro/dev/defence-ai/.venv/bin/python $G/collect2.py $G/${tag}_missiles2.json $roots > $G/${tag}_collect.log 2>&1
  nice -n 10 python3 $G/deaths.py $G/${tag}_deaths.json $roots > $G/${tag}_deaths.log 2>&1
  echo "done $tag $(cat $G/${tag}_collect.log | tail -1)"
done
