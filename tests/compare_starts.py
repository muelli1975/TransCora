"""Alternate two authenticated TransCora archives on one Windows desktop."""
import json
from pathlib import Path
from statistics import median
import sys
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path("checks/tests").resolve()))
import early_start as probe

before = Path("baseline/ui-package")
old = json.loads((before / "build.json").read_text(encoding="utf-8-sig"))
assert old["app"] == probe.APP == "TransCora" and old["version"] == probe.build["version"]
assert old["run"] != probe.build["run"] and old["mode"] == "regular"
baseline = Path("baseline/extracted").resolve()
archive, = before.glob("*.zip")
assert probe.digest(archive) == old["archive_sha256"]
with ZipFile(archive) as bundle:
    bundle.extractall(baseline)
apps = {"before": (baseline / old["executable"], old), "after": (probe.exe, probe.build)}
for exe, record in apps.values():
    assert probe.digest(exe) == record["exe_sha256"]

rows = []
try:
    for dpi in (96, 144, 120):
        probe.scale(dpi)
        assert probe.info()[:2] == (1920, 1080)
        for exe, _ in apps.values():
            (exe.parent / "settings.json").unlink(missing_ok=True)
        for position, key in enumerate(("before", "after", "after", "before",
                                        "after", "before", "before", "after")):
            exe, record = apps[key]
            saved = (exe.parent / "settings.json").is_file()
            assert saved == (position >= 2)
            row = dict(target=dpi, iteration=int(saved), version=key, run=record["run"],
                       position=position, existing=saved)
            with patch.object(probe, "exe", exe):
                try:
                    probe.measure(row, True)
                except ValueError as exc:
                    row["limit_error"] = str(exc)
            print("PAIR START", json.dumps(row), flush=True)
            rows.append(row)
finally:
    probe.scale(96)

for key, (exe, record) in apps.items():
    assert probe.digest(exe) == record["exe_sha256"]
    data = [r for r in rows if r["version"] == key]
    values = [r["visible"][0][0] for r in data if r["existing"]]
    print("PAIR STATS", key, "new settings", [r["visible"][0][0] for r in data if not r["existing"]],
          "restart median/max", median(values), max(values),
          "Tab median/max", median(r["tab_seconds"] for r in data), max(r["tab_seconds"] for r in data))
assert len(rows) == 24 and not any("limit_error" in row for row in rows)
