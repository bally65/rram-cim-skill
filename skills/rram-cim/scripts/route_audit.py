#!/usr/bin/env python3
"""Summarize routing, geometry, timing and device evidence from the example flow."""

import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from cim_audit import finite, mapping, require


def read_timing(log):
    """Exclude trial estimates before the final interconnect extraction."""
    require("RCX-0443]" in log, "Missing completed interconnect extraction")
    final = log.rsplit("RCX-0443]", 1)[1]

    def last(pattern):
        items = re.findall(pattern, final)
        require(items, "Incomplete post-extraction timing report")
        return finite(items[-1])

    period = last(r"period_min\s*=\s*([-+.eE0-9]+)")
    setup = last(r"worst slack max\s+([-+.eE0-9]+)")
    hold = last(r"worst slack min\s+([-+.eE0-9]+)")
    require(period > 0, "Invalid minimum period")
    violations = final.count("(VIOLATED)")
    return dict(
        min_period_ns=period,
        setup_slack_ns=setup,
        hold_slack_ns=hold,
        reported_limit_violations=violations,
        limits_clear=violations == 0 and min(setup, hold) >= 0,
    )


def read_drc(report):
    root = ET.parse(report).getroot()
    items = root.find("items")
    require(
        root.tag == "report-database" and items is not None, "Unexpected geometry report format"
    )
    return len(items.findall("item"))


def check_map(records, d):
    summary = mapping(records)
    require(summary["addressed_bits"] == 128 * d, "Wrong number of application bits")
    if summary.get("reference_devices"):
        require(
            all(t["element"].startswith("am_") and "plate" in t for t in records),
            "Missing physical electrode labels",
        )
        return summary
    expected = {(a, b, s) for a in range(16 * d) for b in range(8) for s in (0, 1)}
    got = {(int(row["address"]), int(row["bit"]), int(row["side"])) for row in records}
    require(
        got == expected and len(records) == len(got), "Gaps or extra entries in the physical image"
    )
    for row in records:
        i, j, addr, b, side = (int(row[k]) for k in ("row", "column", "address", "bit", "side"))
        require(
            0 <= i < 4 * d and 0 <= j < 32 and addr == 4 * i + j % 4 and b == j // 4,
            "Physical mapping mismatch",
        )
        require(
            row["plate"] == f"am_sl{2 * i + side}" and row["element"] == f"am_r{i}_{j}_{side}",
            "Electrode mismatch",
        )
    return summary


def audit(shell):
    names = (
        "plan.json",
        "route.log",
        "violations.rpt",
        "routed.def",
        "chip.spef",
        "chip.cdl",
        "layout.gds",
        "flat.lyrdb",
        "research_TiOx.gds",
        "electrodes.csv",
        "flat/all.pex",
        "netmap.json",
    )
    evidence = {}
    for name in names:
        p = shell / name
        require(p.is_file(), f"Missing {name}")
        require(name == "violations.rpt" or p.stat().st_size > 0, f"Empty {name}")
        evidence[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    d = json.loads((shell / "plan.json").read_text())["d"]
    require(type(d) == int and d in (4, 5, 6, 7, 8), "Unsupported width")
    with (shell / "electrodes.csv").open(encoding="utf-8-sig", newline="") as f:
        summary = check_map(list(csv.DictReader(f)), d)
    require(
        bool(
            json.loads((shell / "plan.json").read_text()).get("single")
            or json.loads((shell / "plan.json").read_text()).get("folded")
        )
        == bool(summary.get("reference_devices")),
        "Configuration and map disagree",
    )
    netmap = json.loads((shell / "netmap.json").read_text())
    require(
        isinstance(netmap, dict)
        and len(netmap) > summary["devices"]
        and len(set(netmap.values())) == len(netmap),
        "Invalid net map",
    )
    log = (shell / "route.log").read_text()
    markers = re.findall(r"Number of violations = (\d+)", log)
    require(markers and "[ERROR " not in log, "Missing or failed detailed route")
    drc = read_drc(shell / "flat.lyrdb")
    detail = int(markers[-1])
    timing = read_timing(log)
    route_ok = detail == 0 and (shell / "violations.rpt").stat().st_size == 0
    return dict(
        **summary,
        netmap_entries=len(netmap),
        router_findings=detail,
        router_clear=route_ok,
        independent_cmos_findings=drc,
        post_route=timing,
        listed_checks_clear=route_ok and drc == 0 and timing["limits_clear"],
        sha256=evidence,
        scope="File audit only. Re-run connectivity and electrical simulations. Oxide integration, price, process signoff and endurance remain unverified.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shell", type=Path, help="The generated stage/shell directory")
    args = parser.parse_args()
    try:
        result = audit(args.shell)
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if not result["listed_checks_clear"]:
        raise SystemExit(1)
