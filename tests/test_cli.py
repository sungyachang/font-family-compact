import json

import pytest
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from font_family_compact.cli import main, parser, run
from font_family_compact.compact import shape
from font_family_compact.family import STYLES


def make(folder, index, ttf=True):
    role = STYLES[index]
    italic = index & 2
    path = folder / ("Demo-" + role + (".ttf" if ttf else ".otf"))
    b = FontBuilder(1000, isTTF=ttf)
    chars = (
        "".join(map(chr, range(32, 127))) + "中日月天文漢字，。「」é́Ω" + ("臺" if italic else "")
    )
    cmap = {ord(c): f"u{ord(c):04X}" for c in chars}
    order = [".notdef", *cmap.values(), "ffi", "variant"]
    b.setupGlyphOrder(order)
    b.setupCharacterMap(cmap, uvs=[(ord("月"), 0xE0100, "variant"), (ord("天"), 0xFE00, None)])
    outlines = {}
    for g in order:
        pen = TTGlyphPen(None) if ttf else T2CharStringPen(500, None)
        pen.moveTo((0, 0))
        pen.lineTo((200 if italic and g == cmap[ord("日")] else 100, 600))
        pen.lineTo((250, 0))
        pen.closePath()
        outlines[g] = pen.glyph() if ttf else pen.getCharString()
    if ttf:
        b.setupGlyf(outlines)
    else:
        b.setupCFF("Demo-" + role, {"FullName": "Demo " + role, "FamilyName": "Demo"}, outlines, {})
    b.setupHorizontalMetrics(
        {g: (700 if italic and g == cmap[ord("文")] else 500, 0) for g in order}
    )
    b.setupHorizontalHeader(ascent=800, descent=-200)
    b.setupNameTable(
        dict(
            familyName="Demo",
            styleName=role,
            psName="Demo-" + role,
            licenseDescription="Fixture license",
            copyright="Test",
        )
    )
    b.setupOS2(usWeightClass=700 if index & 1 else 400, fsSelection=[64, 32, 1, 33][index])
    b.setupPost(italicAngle=-10 if italic else 0)
    b.font["head"].macStyle = index
    addOpenTypeFeaturesFromString(
        b.font,
        "feature liga { sub u0066 u0066 u0069 by ffi; } liga; feature kern { pos u0041 u0056 -50; } kern;",
    )
    b.save(path)
    return path


@pytest.mark.parametrize("ttf", [True, False])
def test_four(tmp_path, ttf):
    source = [make(tmp_path, i, ttf) for i in range(4)]
    originals = [p.read_bytes() for p in source]
    args = [str(tmp_path), "-o", str(tmp_path / "out"), "--report", str(tmp_path / "report.json")]
    assert main(args) == 0
    r = json.loads((tmp_path / "report.json").read_text())
    assert r["family"] == "Demo Compact"
    for i, role in enumerate(STYLES):
        item = r["faces"][role]
        p = tmp_path / "out/DemoCompact" / item["file"]
        f = TTFont(p)
        assert ("glyf" in f) == ttf
        assert f["head"].macStyle == i
        assert f["name"].getDebugName(13) == "Fixture license"
        assert f["name"].getDebugName(6) == "DemoCompact-" + role
        if not ttf:
            assert f["CFF "].cff.fontNames[0] == "DemoCompact-" + role
        assert item["removed"] == (3 if i & 2 else 0)
        m = f.getBestCmap()
        assert (ord("中") in m) == (not i & 2)
        assert all(ord(c) in m for c in "日文月天，。「」Ωé́")
        if i & 2:
            assert ord("臺") in m
        assert len(shape(p.read_bytes(), "ffi", {})) == 1
        assert shape(p.read_bytes(), "AV", {})[0][2] == 450
    assert [p.read_bytes() for p in source] == originals
    assert main(args[:3]) == 1
    assert main([*args[:2], str(tmp_path / "copy")]) == 0
    for p in (tmp_path / "out/DemoCompact").iterdir():
        assert p.read_bytes() == (tmp_path / "copy/DemoCompact" / p.name).read_bytes()


@pytest.mark.parametrize("roles,removed", [((0, 2), 3), ((0, 1, 2), 3), ((0, 2, 3), 3)])
def test_synthetic(tmp_path, roles, removed):
    for i in roles:
        make(tmp_path, i)
    result = run(parser().parse_args([str(tmp_path), "--dry-run", "--keep-name"]))
    assert result["family"] == "Demo"
    assert sum(v["removed"] for v in result["faces"].values()) == removed
    assert any("Bold" in w for w in result["warnings"])


@pytest.mark.parametrize("ttf", [True, False])
def test_two_file_output(tmp_path, ttf):
    sources = [make(tmp_path, i, ttf) for i in (0, 2)]
    original = [p.read_bytes() for p in sources]
    args = [str(tmp_path)]
    preview = run(parser().parse_args([*args, "--dry-run"]))
    legacy = run(parser().parse_args([*args, "--dry-run", "--allow-synthetic-risk"]))
    assert preview["faces"] == legacy["faces"]
    assert not (tmp_path / "out").exists()
    for folder, options in [("out", []), ("full", ["--keep-full-italic"])]:
        dest = tmp_path / folder
        report = run(parser().parse_args([*args, "-o", str(dest), *options]))
        assert report["faces"]["Regular"]["removed"] == 0
        assert report["faces"]["Italic"]["removed"] == (0 if options else 3)
        for role, face in report["faces"].items():
            with TTFont(dest / "DemoCompact" / face["file"]) as font:
                cmap = font.getBestCmap()
                assert (ord("中") in cmap) == (role == "Regular" or bool(options))
                assert all(ord(c) in cmap for c in "AV，。」")
                if role == "Italic":
                    assert ord("臺") in cmap
    assert [p.read_bytes() for p in sources] == original


def test_overrides(tmp_path):
    for i in (0, 2):
        make(tmp_path, i)
    text = tmp_path / "keep.txt"
    text.write_text("字")
    args = [
        str(tmp_path),
        "--keep-text",
        str(text),
        "--keep-unicodes",
        "U+4E2D-4E2E",
        "--dry-run",
    ]
    assert run(parser().parse_args(args))["faces"]["Italic"]["removed"] == 1
    assert (
        run(parser().parse_args(args + ["--profile", "western"]))["faces"]["Italic"]["removed"] == 4
    )
    assert main(args + ["--keep-unicodes", "DFFF"]) == 1
    assert main(args + ["--keep-unicodes", "FFFF-00"]) == 1


def test_license_and_safety(tmp_path):
    r, i = [make(tmp_path, j) for j in (0, 2)]
    (tmp_path / "OFL.txt").write_text("Copyright X with Reserved Font Name 'Demo'.")
    out = tmp_path / "out"
    args = ["--regular", str(r), "--italic", str(i), "-o", str(out)]
    assert main(args) == 1
    assert main(args + ["--keep-name"]) == 1
    assert not out.exists()
    assert main(args + ["--family-name", "Reader", "--report", str(r)]) == 1
    assert main(args + ["--family-name", "Reader"]) == 0
    assert (out / "Reader/OFL.txt").read_bytes() == (tmp_path / "OFL.txt").read_bytes()
    (out / "Link").symlink_to(tmp_path, target_is_directory=True)
    assert main(args + ["--family-name", "Link"]) == 1


def test_invalid(tmp_path):
    r = make(tmp_path, 0)
    assert main([str(tmp_path), "--dry-run"]) == 1
    i = make(tmp_path, 2)
    assert main(["--regular", str(i), "--italic", str(r), "--dry-run"]) == 1
    (tmp_path / "duplicate.ttf").write_bytes(i.read_bytes())
    assert main([str(tmp_path), "--dry-run"]) == 1
    i.write_bytes(b"ttcf")
    assert main(["--regular", str(r), "--italic", str(i), "--dry-run"]) == 1


def test_localization_and_unchanged_uprights(tmp_path):
    for i in range(4):
        path = make(tmp_path, i)
        f = TTFont(path)
        f["name"].setName("測試明體", 16, 3, 1, 0x404)
        f["name"].setName("測試明體", 1, 3, 1, 0x404)
        f["name"].setName("授權資訊", 13, 3, 1, 0x404)
        f.save(path)
    for flags, dir_name, family in (
        ([], "DemoCompact", "測試明體 Compact"),
        (["--keep-name"], "Demo", "測試明體"),
    ):
        out = tmp_path / "output"
        assert main([str(tmp_path), "-o", str(out), *flags]) == 0
        for role in STYLES:
            p = out / dir_name / f"{dir_name}-{role}.ttf"
            f = TTFont(p)
            assert f["name"].getName(1, 3, 1, 0x404).toUnicode() == family
            assert f["name"].getName(13, 3, 1, 0x404).toUnicode() == "授權資訊"
            if flags and role in ("Regular", "Bold"):
                assert p.read_bytes() == (tmp_path / p.name).read_bytes()


def test_ascii_guard_and_weight(tmp_path):
    for i in range(3):
        make(tmp_path, i)
    p = tmp_path / "Demo-Italic.ttf"
    f = TTFont(p)
    f["OS/2"].usWeightClass = 450
    f.save(p)
    args = [str(tmp_path), "-o", str(tmp_path / "output")]
    with pytest.raises(ValueError, match="Weight mismatch"):
        run(parser().parse_args(args))
    f["OS/2"].usWeightClass = 400
    for t in f["cmap"].tables:
        t.cmap.pop(32, None)
    f.save(p)
    with pytest.raises(ValueError, match="printable ASCII"):
        run(parser().parse_args(args))
    assert not (tmp_path / "output").exists()


def test_composite_uses_local_ids(tmp_path):
    for i in range(3):
        path = make(tmp_path, i)
        f = TTFont(path)
        name = f.getBestCmap()[ord("中")]
        pen = TTGlyphPen(f.getGlyphSet())
        pen.addComponent(f.getBestCmap()[ord("日")], (1, 0, 0, 1, 0, 0))
        f["glyf"][name] = pen.glyph()
        f.save(path)
    result = run(parser().parse_args([str(tmp_path), "--dry-run"]))
    assert result["faces"]["Italic"]["removed"] == 2
