"""Compare rebuilt files under data/<slug>/ with data/MANIFEST.json (sha256), for the rebuild of 16 Dec 2026.
python shacheck.py <data_root> <out.tsv> <slug> [<slug> ...]      prints per-file status: match / MISMATCH / missing / extra
"""
import hashlib, json, sys
from pathlib import Path

data, out, slugs = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
man = {i["path"]: i for i in json.loads((data / "MANIFEST.json").read_text())["files"]}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


rows = []
for s in slugs:
    want = {k: v for k, v in man.items() if k.startswith(s + "/")}
    have = {p.relative_to(data).as_posix(): p for p in (data / s).rglob("*") if p.is_file()} if (data / s).exists() else {}
    for k, v in sorted(want.items()):
        if k not in have:
            rows.append((k, "missing", v.get("bytes"), "", v.get("component")))
        else:
            h = sha(have[k]); st = "match" if h == v["sha256"] else "MISMATCH"
            rows.append((k, st, v.get("bytes"), have[k].stat().st_size, v.get("component")))
    for k in sorted(set(have) - set(want)):
        rows.append((k, "extra", "", have[k].stat().st_size, ""))
out.write_text("path\tstatus\tmanifest_bytes\tbytes_now\tcomponent\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
from collections import Counter
for s in slugs:
    print(s, dict(Counter(r[1] for r in rows if r[0].startswith(s + "/"))))
