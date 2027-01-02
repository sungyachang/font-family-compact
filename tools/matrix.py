"""Run real families through the CLI and the experimental host loader."""

import argparse
import csv
import hashlib
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from font_family_compact.cli import parser, run
from font_family_compact.family import STYLES, slug

CONFIGS = {
    "four": (0, 1, 2, 3),
    "three": (0, 1, 2),
    "no-bold": (0, 2, 3),
    "two": (0, 2),
    "risk": (0, 2),
    "western": (0, 1, 2, 3),
}
BUDGET = 3014656
HOST = Path("build/host/ttf_font/IntraFamilyBench")


def measure(paths, text):
    cmd = [HOST, str(BUDGET), text, *[paths.get(s, "-") for s in STYLES]]
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(str(cmd) + result.stderr + result.stdout[-300:])
    rows = {k: [] for k in ("minimum", "sd", "load", "glyph", "shape")}
    for line in result.stdout.splitlines():
        label, *numbers = line.split()
        rows[label].append(list(map(int, numbers)))
    rows["minimum"] = rows["minimum"][0][0]
    if not rows["glyph"]:
        raise ValueError("No glyph observations")
    return rows


def compare(a, b, config):
    if a["shape"] != b["shape"]:
        raise ValueError("Reader kerning, ligature or native style changed")
    baseline = {(pt, s, c): metrics for pt, s, c, *metrics in a["glyph"]}
    count = missing = 0
    for pt, s, c, slot, *metrics in b["glyph"]:
        old = baseline[pt, s, c]
        if old[0] < 0:
            if slot >= 0:
                raise ValueError("Unexpected restoration")
            continue
        if slot < 0:
            if config != "risk" or s != 3 or c < 128:
                raise ValueError(f"New missing glyph U+{c:04X}, style {s}")
            missing += 1
        elif slot != old[0]:
            if not s & 2 or slot != s & 1 or [slot, *metrics] != baseline[pt, slot, c]:
                raise ValueError(f"Incorrect upright fallback U+{c:04X}")
            if metrics[:2] != old[1:3] and config != "western":
                raise ValueError(f"Reader advance changed U+{c:04X}")
            count += 1
        elif metrics != old[1:]:
            raise ValueError(f"Reader rendering changed U+{c:04X} {old} vs {metrics}")
    return count, missing


def test_case(task):
    folder, license_file, config, root = task
    key = folder.name + "-" + config
    out = root / key
    args = ["-o", str(out), "--license", str(license_file)]
    paths = {}
    for index in CONFIGS[config]:
        role = STYLES[index]
        (path,) = [p for p in folder.glob("*-" + role + ".*") if p.suffix in (".otf", ".ttf")]
        paths[role] = path
        args.extend(["--" + role.replace("BoldItalic", "Bold-Italic").lower(), str(path)])
    if folder.name == "OpenDyslexic":
        args.extend(["--family-name", "Reader Test"])
    if config == "two":  # Preserve the full-italic control for the historical reader.
        args.append("--keep-full-italic")
    if config == "western":
        args.extend(["--profile", "western"])
    report = run(parser().parse_args(args))
    faces = report["faces"]
    for role, p in paths.items():
        if hashlib.sha256(p.read_bytes()).hexdigest() != faces[role]["before"]["sha256"]:
            raise ValueError("Source changed")
    target = out / slug(report["family"])
    text = "AVATARofficefficaféQaz123"
    if folder.name != "OpenDyslexic":
        text += "臺灣繁體中文閱讀測試，春天。漢字排版與換行！「ABC」"
    before = measure(paths, text)
    after = measure({s: target / info["file"] for s, info in faces.items()}, text)
    routed, missing = compare(before, after, config)
    if folder.name != "OpenDyslexic":
        if config != "two" and not routed or config == "risk" and not missing:
            raise ValueError("Expected routing not observed")
        if config == "four" and not 0 < after["minimum"] <= 32 < before["minimum"]:
            raise ValueError("Unexpected MMU threshold")
    report.update(before=before, after=after)
    (out / "result.json").write_text(json.dumps(report, ensure_ascii=False))
    print(key, before["minimum"], after["minimum"], routed, missing, flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("eb", type=Path)
    p.add_argument("alegreya", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("-j", type=int, default=3)
    args = p.parse_args()
    tasks = []
    for repo in (args.eb, args.alegreya):
        for suffix in ("TW", "TC", "TW-K10"):
            folder = repo / "build/fonts" / (repo.name.replace("-", "") + suffix)
            for config in CONFIGS if suffix == "TW" else ["four"]:
                tasks.append((folder, repo / "OFL.txt", config, args.output))
    for folder in (
        Path("build/cid"),
        Path("build/witch/lib/EpdFont/builtinFonts/source/OpenDyslexic"),
    ):
        for config in CONFIGS if folder.name == "cid" else ["four"]:
            tasks.append((folder, folder / "OFL.txt", config, args.output))
    args.output.mkdir(parents=True)
    with ProcessPoolExecutor(args.j) as pool:
        jobs = [pool.submit(test_case, t) for t in tasks]
        for job in jobs:
            job.result()
    rows = []
    for folder, _, config, root in tasks:
        directory = root / (folder.name + "-" + config)
        report = json.loads((directory / "result.json").read_text())
        row = dict(family=folder.name, config=config)
        for label in ("before", "after"):
            for field in ("bytes", "glyphs", "mappings"):
                row[label + "_" + field] = sum(v[label][field] for v in report["faces"].values())
            row[label + "_pages"] = report[label]["minimum"]
            row[label + "_log32"] = next(
                log for pages, loaded, log in report[label]["load"] if pages == 32
            )
        row["routed"], row["new_missing"] = compare(report["before"], report["after"], config)
        rows.append(row)
    with (args.output / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (args.output / "results.md").open("w") as md:
        md.write("# Witch Reader host results\n\n")
        md.write(
            "Reader and SDK revisions "
            + ", ".join(Path("build/revisions").read_text().splitlines())
            + ".\n\n"
        )
        md.write(
            f"Single-family simulation with {BUDGET:,} bytes, zero reserved pages. Log size at 32 pages is zero for rejected families. Counts sum all physical faces. Routed and missing count repeated observations at 10, 12, 16 and 18 pt. The risk rows deliberately reproduce synthetic BoldItalic failures. See [method and configuration keys](../README.md#reader-integration).\n\n"
        )
        md.write(
            "| Family | Set | Bytes before → after | Glyphs before → after | Min pages | Log KiB at 32 after | Routed | New missing |\n|---|---|---:|---:|---:|---:|---:|---:|\n"
        )
        for r in rows:
            md.write(
                "| {family} | {config} | {before_bytes:,} → {after_bytes:,} | {before_glyphs:,} → {after_glyphs:,} | {before_pages} → {after_pages} | {log} | {routed} | {new_missing} |\n".format(
                    **r, log=r["after_log32"] // 1024
                )
            )
    (args.output / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
