"""Create a local-only CID fixture. Italic slots intentionally reuse upright outlines."""

import shutil
import sys
from pathlib import Path

from font_family_compact.family import STYLES, open_font, rename


def fixture(source, dest):
    dest.mkdir(parents=True)
    shutil.copyfile(source / "SIL_Open_Font_License_1.1.txt", dest / "OFL.txt")
    for index, role in enumerate(STYLES):
        weight = "B" if index & 1 else "R"
        with open_font(source / f"otf/TW/GenKiMin2TW-{weight}.otf") as f:
            f["head"].macStyle = index
            f["OS/2"].fsSelection = (
                (f["OS/2"].fsSelection & ~97)
                | (32 if index & 1 else 0)
                | (1 if index & 2 else 0)
                | (64 if not index else 0)
            )
            rename(f, "CID Fixture", role, False, False)
            f.save(dest / f"CIDFixture-{role}.otf")


if __name__ == "__main__":
    fixture(*map(Path, sys.argv[1:]))
