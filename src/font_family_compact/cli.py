import argparse
import json
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .compact import convert
from .family import STYLES, discover, licenses, slug


def parser():
    p = argparse.ArgumentParser(
        prog="font-family-compact",
        description="Remove redundant mappings from static italic fonts for readers with upright fallback.",
    )
    p.add_argument("directory", type=Path, nargs="?")
    for role in STYLES:
        p.add_argument(
            "--" + role.replace("BoldItalic", "Bold-Italic").lower(), type=Path, dest=role
        )
    p.add_argument("-o", "--output", type=Path)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--family-name")
    group.add_argument("--keep-name", action="store_true")
    p.add_argument(
        "--profile",
        choices=("cjk", "western"),
        default="cjk",
        help="western also replaces differing non-Western glyphs",
    )
    p.add_argument("--keep-unicodes", action="append", default=[], metavar="U+XXXX-YYYY,...")
    p.add_argument("--keep-text", action="append", default=[], type=Path)
    p.add_argument("--license", action="append", default=[], type=Path)
    two = p.add_mutually_exclusive_group()
    two.add_argument(
        "--keep-full-italic",
        action="store_true",
        help="keep Italic complete in Regular + Italic families for older readers",
    )
    two.add_argument(
        "--allow-synthetic-risk",
        action="store_true",
        help=argparse.SUPPRESS,  # Accepted for compatibility with 0.1.0.
    )
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--report", type=Path)
    return p


def protected_set(args):
    keep = set()
    for path in args.keep_text:
        keep.update(map(ord, path.read_text(encoding="utf8")))
    for spec in args.keep_unicodes:
        for r in spec.split(","):
            match = re.fullmatch(
                r"(?:U\+)?([\da-f]{1,6})(?:-(?:U\+)?([\da-f]{1,6}))?", r.strip(), re.I
            )
            if not match:
                raise ValueError(f"Invalid Unicode range: {r}")
            a, b = int(match[1], 16), int(match[2] or match[1], 16)
            if not a <= b <= 0x10FFFF or a <= 0xDFFF and b >= 0xD800:
                raise ValueError(f"Invalid Unicode range: {r}")
            keep.update(range(a, b + 1))
    return keep


def run(args):
    warnings = []
    name, files = discover(args, warnings)
    if args.family_name is not None and (
        not args.family_name.strip() or not args.family_name.isprintable()
    ):
        raise ValueError("Invalid family name")
    family = args.family_name or (name if args.keep_name else name + " Compact")
    directory = slug(family)
    if not args.dry_run and not args.output:
        raise ValueError("Specify --output DIR")
    target = args.output / directory if args.output else None
    if not args.dry_run and os.path.lexists(target):
        raise ValueError(f"Output already exists: {target}")
    if args.report and (args.dry_run or os.path.lexists(args.report)):
        raise ValueError("Report needs a new file and a non-dry run")
    if args.report and (
        args.report.resolve() == target.resolve()
        or target.resolve() in args.report.resolve().parents
    ):
        raise ValueError("Report must be outside the family directory")
    docs = licenses(files, args.license, family, warnings)
    if args.keep_name:
        warnings.append(
            "Original name may conflict with installed fonts or caches. Verify license permissions."
        )
    refs = {"Italic": "Regular", "BoldItalic": "Bold"}
    if len(files) == 2:
        if args.keep_full_italic:
            refs.clear()
        else:
            warnings.append(
                "Synthetic BoldItalic needs upright fallback too. Use --keep-full-italic "
                "for two-file families on older readers."
            )
    elif "Bold" not in files:
        warnings.append("Bold may resolve to Regular. Keeping BoldItalic intact.")
    elif "BoldItalic" not in files:
        warnings.append("Without a BoldItalic file, the reader may synthesize the missing style.")
    keep = protected_set(args)
    faces = {}
    for role in STYLES:
        if role not in files:
            continue
        data, info = convert(
            files[role], files.get(refs.get(role)), role, family, args, keep, warnings
        )
        if info["file"] in docs:
            raise ValueError("Output filename conflicts with license")
        docs[info["file"]] = data
        faces[role] = info
    if any(face["removed"] for face in faces.values()):
        warnings.append(
            "Requires upright fallback within each family. Other readers or rendering paths may lose glyphs."
        )
    totals = {
        phase: {
            key: sum(item[phase][key] for item in faces.values())
            for key in ("bytes", "glyphs", "mappings")
        }
        for phase in ("before", "after")
    }
    report = dict(
        family=family, profile=args.profile, faces=faces, warnings=warnings, totals=totals
    )
    if not args.dry_run:
        args.output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.output) as folder:
            for filename, data in docs.items():
                (Path(folder) / filename).write_bytes(data)
            if os.path.lexists(target):
                raise ValueError(f"Output already exists: {target}")
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                with args.report.open("x", encoding="utf8") as f:
                    json.dump(report, f, ensure_ascii=False, indent=2)
            Path(folder).rename(target)
    return report


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        report = run(args)
    except Exception as e:  # Font parsers expose several unrelated exception types.
        print(f"error: {e or type(e).__name__}", file=sys.stderr)
        return 1
    print(report["family"], "(dry run)" if args.dry_run else args.output / slug(report["family"]))
    old = new = 0
    for role, face in report["faces"].items():
        a, b = face["before"], face["after"]
        old += a["bytes"]
        new += b["bytes"]
        print(
            f"{role:12} {a['bytes']:>10,} -> {b['bytes']:>10,} bytes   {a['glyphs']:>6,} -> {b['glyphs']:>6,} glyphs   {face['removed']} mappings removed"
        )
    print(f"Total {old:,} -> {new:,} bytes ({1 - new / old:.1%} saved)")
    for warning in report["warnings"]:
        print("warning:", warning, file=sys.stderr)
    return 0
