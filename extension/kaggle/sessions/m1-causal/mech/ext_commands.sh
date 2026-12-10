#!/bin/bash
# written by mech/ext_causal.py prepare; ACTX is the tool, MODEL the GGUF file
set -euo pipefail
cd "$(dirname "$0")/../.."
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_cross.prompts --out runs/acts/ext_cross --tokens " true| false" --mode replace --layers 18,19,20,21,22,23,24,25,26,27,28,29,30,41 --vec runs/acts/ext_cross.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_within.prompts --out runs/acts/ext_within --tokens " true| false" --mode replace --layers 18,19,20,21,22,23,24,25,26,27,28,29,30,41 --vec runs/acts/ext_within.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_reverse_gate.prompts --out runs/acts/ext_reverse_gate --tokens " true| false" --mode replace --layers 0,3,6,9,12,15,18,21,24,27,30,33,36,39,41 --vec runs/acts/ext_reverse_gate.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_reverse_point.prompts --out runs/acts/ext_reverse_point --tokens " true| false" --mode replace --layers 0,3,6,9,12,15,18,21,24,27,30,33,36,39,41 --vec runs/acts/ext_reverse_point.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_steer.prompts --out runs/acts/ext_steer_L18 --tokens " true| false" --mode add --layer 18 --alpha 1 --vec runs/acts/ext_steer_L18.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_steer.prompts --out runs/acts/ext_steer_L24 --tokens " true| false" --mode add --layer 24 --alpha 1 --vec runs/acts/ext_steer_L24.vec.f32 --vec-per-prompt --no-acts
"$ACTX" --model "$MODEL" --prompts runs/acts/ext_steer.prompts --out runs/acts/ext_steer_L30 --tokens " true| false" --mode add --layer 30 --alpha 1 --vec runs/acts/ext_steer_L30.vec.f32 --vec-per-prompt --no-acts
