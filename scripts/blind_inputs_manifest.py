"""Protocol A36 step (1): the inputs manifest of the blind fires, from results/a36/input_check.json.

python scripts/blind_inputs_manifest.py

Writes results/a36/inputs_manifest.json: per fire, the config, whether it can run, what is missing, and every input
file with its sha256 and size (as hashed by scripts/blind_input_check.py), plus the A37 box record.
"""
import json, os

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = json.load(open(os.path.join(REPO, "results", "a36", "input_check.json")))
B = json.load(open(os.path.join(REPO, "results", "a36", "boxes_a37.json")))
out = {}
for k, v in R.items():
    c = json.load(open(os.path.join(REPO, v["config"])))
    out[k] = dict(config=v["config"], runnable=v["runnable"], missing=v.get("missing", []), box=B[k],
                  ignition=dict(utc=c["ignition_utc"], lon=c["ignition"]["lon"], lat=c["ignition"]["lat"],
                                time_source=c["ignition_source"], point_source=c["ignition"]["source"]),
                  wind=c["wind"], inputs=v.get("inputs", []))
json.dump(out, open(os.path.join(REPO, "results", "a36", "inputs_manifest.json"), "w"), indent=1)
print({k: (v["runnable"], len(v["inputs"])) for k, v in out.items()})
