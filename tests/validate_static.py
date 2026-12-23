"""Checks that need no lab: topology, local links, CSV shape, ledger entries.

Run: python3 tests/validate_static.py
"""
from pathlib import Path
import csv, ipaddress, json, re, sys

ROOT = Path(__file__).resolve().parents[1]
STATUSES = {"NOT RUN", "PASS", "PREVENTED", "FAILED", "INCONCLUSIVE"}
NEEDED = ("start_utc", "end_utc", "source", "target", "evidence_id")


def topology():
    data = json.loads((ROOT / "config/topology.json").read_text(encoding="utf-8"))
    ips = [n["ip"] for n in data["nodes"]]
    if data["domain"] != "corp.lab.test":
        yield "unexpected domain"
    if len(ips) != len(set(ips)):
        yield "duplicate IP address"
    for n in data["nodes"]:
        ip = ipaddress.ip_address(n["ip"])
        if ip not in ipaddress.ip_network("10.77.0.0/16"):
            yield f"{n['name']}: outside the lab range"
        if ipaddress.ip_address(n["gateway"]) not in ipaddress.ip_network(f"{ip}/24", strict=False):
            yield f"{n['name']}: gateway is in another subnet"


def links():
    for file in ROOT.rglob("*.md"):
        for url in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
            if "://" not in url and not url.startswith("#") and not (file.parent / url.split("#")[0]).exists():
                yield f"{file.relative_to(ROOT)}: missing {url}"


def rows(file):
    with file.open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def csv_shape():
    for file in (ROOT / "templates").glob("*.csv"):
        data = rows(file)
        for i, row in enumerate(data, 1):
            if len(row) != len(data[0]):
                yield f"{file.name} line {i}: wrong number of columns"


def ledger():
    header, *body = rows(ROOT / "templates/execution-ledger.csv")
    # csv_shape already reports rows with missing columns.
    for row in (dict(zip(header, r)) for r in body if len(r) == len(header)):
        if row["status"] not in STATUSES:
            yield f"test {row['test_id']}: unknown status {row['status']!r}"
        elif row["retest_status"] not in STATUSES:
            yield f"test {row['test_id']}: unknown retest status {row['retest_status']!r}"
        elif row["status"] == "NOT RUN" and row["retest_status"] != "NOT RUN":
            yield f"test {row['test_id']}: retest recorded, but the test was not run"
        elif row["status"] != "NOT RUN" and (missing := [k for k in NEEDED if not row.get(k)]):
            yield f"test {row['test_id']}: {row['status']} without {', '.join(missing)}"


failed = False
for label, check in (("topology addresses", topology), ("local Markdown links", links),
                     ("CSV columns", csv_shape), ("ledger fields complete", ledger)):
    problems = list(check())
    failed |= bool(problems)
    print(("FAIL  " if problems else "PASS  ") + label)
    for p in problems:
        print("      " + p)
sys.exit(failed)
