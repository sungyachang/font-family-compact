"""Package validated TW families and the pinned reader's EPUB fixture."""

import hashlib
import json
import runpy
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from matrix import CONFIGS

from font_family_compact.family import slug


def package(matrix, output):
    output.mkdir(parents=True)
    guide = Path("docs/X3.zh-TW.md")
    (output / guide.name).write_bytes(guide.read_bytes())
    epub = output / "fallback-test.epub"
    runpy.run_path("build/witch/tools/intra-family/prepare.py")["epub"](epub)
    manifest = {"reader_sdk": Path("build/revisions").read_text().splitlines(), "sets": {}}
    for config in CONFIGS:
        sets = manifest["sets"][config] = {}
        with ZipFile(output / (config + ".zip"), "x") as z:
            for p in (epub, guide):
                z.writestr(ZipInfo(p.name), p.read_bytes(), compress_type=ZIP_DEFLATED)
            for donor in ("EBGaramond", "Alegreya"):
                src = matrix / f"GenKiMin{donor}TW-{config}"
                report = json.loads((src / "result.json").read_text())
                folder = slug(report["family"])
                sets[folder] = {k: report[k] for k in ("faces", "warnings", "profile")}
                sets[folder]["minimum_pages"] = report["after"]["minimum"]
                expected = {
                    item["file"]: item["after"]["sha256"] for item in report["faces"].values()
                }
                for name in [*expected, "OFL.txt"]:
                    data = (src / folder / name).read_bytes()
                    if name in expected and hashlib.sha256(data).hexdigest() != expected[name]:
                        raise ValueError("Font checksum mismatch")
                    path = Path("fonts") / folder / name
                    z.writestr(ZipInfo(path.as_posix()), data, compress_type=ZIP_DEFLATED)
                    if config == "four":
                        (output / path).parent.mkdir(parents=True, exist_ok=True)
                        (output / path).write_bytes(data)
        with ZipFile(output / (config + ".zip")) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP validation failed")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checksums = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(output)}\n"
        for p in sorted(output.rglob("*"))
        if p.is_file()
    ]
    (output / "SHA256SUMS").write_text("".join(checksums))


if __name__ == "__main__":
    package(*map(Path, sys.argv[1:]))
