"""Run one of data/_scripts/*.py for only some fires (16 Dec 2026 rebuild of the Almeda and Marshall inputs).

python only.py <slugs comma-separated> <script.py> [script args ...]

Every fetch script loops over common.FIRES, so it would rewrite every fire's files. This empties common.FIRES of the
other fires before the script is loaded. The scripts themselves are not changed.
"""
import runpy, sys
from pathlib import Path

SCRIPTS = Path("C:/Users/kylew/Desktop/FireSim/data/_scripts")
keep, script, rest = sys.argv[1].split(","), sys.argv[2], sys.argv[3:]
sys.path.insert(0, str(SCRIPTS))
import common  # noqa: E402

for k in list(common.FIRES):
    if k not in keep:
        del common.FIRES[k]
assert sorted(common.FIRES) == sorted(keep), common.FIRES
sys.argv = [str(SCRIPTS / script)] + rest
runpy.run_path(str(SCRIPTS / script), run_name="__main__")
