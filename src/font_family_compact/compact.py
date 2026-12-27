"""Select replaceable mappings, subset, then independently verify the serialized face."""

import hashlib
import io
import unicodedata as ud

import uharfbuzz as hb
from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.unicodedata import script

from .family import open_font, rename, slug


def variations(f):
    return {
        (base, selector): glyph
        for t in f["cmap"].tables
        if t.format == 14
        for selector, pairs in t.uvsDict.items()
        for base, glyph in pairs
    }


def protected(cp, profile):
    char = chr(cp)
    if cp < 128 or ud.category(char)[0] in "PMZC" or 0xFB00 <= cp <= 0xFB06:
        return True
    if profile == "western":
        return script(char) == "Latn"
    return script(char) not in {"Hani", "Hira", "Kana", "Hang", "Bopo"}


class Face:
    def __init__(self, f):
        self.f = f
        self.map = f.getBestCmap()
        if not self.map or any(
            t.cmap and any(self.map.get(c) != g for c, g in t.cmap.items())
            for t in f["cmap"].tables
            if t.isUnicode() and t.format != 14
        ):
            raise ValueError("Missing or inconsistent Unicode cmap")
        self.h = f["hmtx"].metrics
        self.v = f["vmtx"].metrics if "vmtx" in f else {}
        self.order = f.getGlyphOrder()
        self.glyphs = f.getGlyphSet()
        self.glyf = f.get("glyf")
        self.uvs = variations(f)
        self.simple_cff = None
        if "CFF " in f:
            top = f["CFF "].cff.topDictIndex[0]
            # A single CID dictionary with no subroutines makes each program self-contained.
            if hasattr(top, "ROS") and len(top.FDArray) == 1 and not top.GlobalSubrs:
                fd = top.FDArray[0]
                if not getattr(fd.Private, "Subrs", None):
                    self.simple_cff = (
                        top.FontMatrix,
                        getattr(fd, "FontMatrix", None),
                        fd.Private.rawDict,
                        top.CharStrings,
                    )

    def metrics(self, g):
        return self.h[g], self.v.get(g), self.f["VORG"][g] if "VORG" in self.f else None

    def outline(self, g):
        pen = DecomposingRecordingPen(self.glyphs)
        self.glyphs[g].draw(pen)
        return pen.value

    def equal(self, g, other, h):
        if self.metrics(g) != other.metrics(h):
            return False
        if self.glyf is not None and other.glyf is not None:
            a, b = self.glyf.glyphs[g], other.glyf.glyphs[h]
            # Equal simple glyph data is conclusive. Composite IDs are font-local.
            if (
                hasattr(a, "data")
                and hasattr(b, "data")
                and a.data == b.data
                and a.data[:2] != b"\xff\xff"
            ):
                return True
        if self.simple_cff and other.simple_cff and self.simple_cff[:3] == other.simple_cff[:3]:
            a = self.simple_cff[3][g].bytecode
            if a is not None and a == other.simple_cff[3][h].bytecode:
                return True
        return self.outline(g) == other.outline(h)


def select(face, ref, profile, keep, warnings):
    if face.f["head"].unitsPerEm != ref.f["head"].unitsPerEm:
        raise ValueError("Mismatched units per em")
    candidates = (face.map.keys() & ref.map.keys()) - keep - {c for c, s in face.uvs}
    drop = set()
    different = 0
    for c in candidates:
        if protected(c, profile):
            continue
        g, h = face.map[c], ref.map[c]
        if not face.equal(g, ref, h):
            different += 1
            if profile == "cjk":
                continue
        drop.add(c)
    if different:
        action = "Kept" if profile == "cjk" else "Replaced"
        warnings.append(f"{action} {different} mappings with different outlines or metrics")
    return drop


def shrink(f, face, drop):
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.name_legacy = opts.legacy_kern = opts.notdef_outline = opts.glyph_names = True
    opts.bidi_closure = False
    opts.retain_all_variation_sequences = True
    worker = subset.Subsetter(options=opts)
    worker.populate(unicodes=(face.map.keys() - drop) | {vs for c, vs in face.uvs})
    worker.subset(f)


def shape(raw, text, features):
    font = hb.Font(hb.Face(raw))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [
        (i.codepoint, i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def verify(before, after, raw, out, drop, order):
    if before.map.keys() - drop != after.map.keys() or before.uvs.keys() != after.uvs.keys():
        raise ValueError("Unicode coverage changed unexpectedly")
    for tag in ("glyf", "CFF "):
        if (tag in before.f) != (tag in after.f):
            raise ValueError("Outline format changed")
    for r in before.f["name"].names:
        if r.nameID in (0, 7, 8, 9, 10, 11, 12, 13, 14):
            saved = after.f["name"].getName(r.nameID, r.platformID, r.platEncID, r.langID)
            if not saved or saved.toUnicode() != r.toUnicode():
                raise ValueError(f"Lost name record {r.nameID}")
    if len(order) != len(after.order):
        raise ValueError("Glyph count changed on serialization")
    for c, g in after.map.items():
        if order[after.f.getGlyphID(g)] != before.map[c]:
            raise ValueError(f"Remapped U+{c:04X}")
    for pair, g in after.uvs.items():
        if (order[after.f.getGlyphID(g)] if g else None) != before.uvs[pair]:
            raise ValueError("Variation sequence changed")
    for tag, fields in (
        ("head", ["unitsPerEm", "macStyle"]),
        ("hhea", ["ascent", "descent", "lineGap"]),
        ("vhea", ["ascent", "descent", "lineGap"]),
        ("post", ["italicAngle"]),
        (
            "OS/2",
            [
                "usWeightClass",
                "fsSelection",
                "sTypoAscender",
                "sTypoDescender",
                "sTypoLineGap",
                "usWinAscent",
                "usWinDescent",
            ],
        ),
    ):
        if tag in before.f and any(
            getattr(before.f[tag], k) != getattr(after.f[tag], k) for k in fields
        ):
            raise ValueError(f"{tag} style or line metrics changed")
    if not drop:
        for tag in before.f.reader.keys():
            if (
                tag not in ("name", "head", "DSIG", "CFF ")
                and before.f.reader[tag] != after.f.reader[tag]
            ):
                raise ValueError(f"Unexpected change to {tag}")
    if drop or "CFF " in before.f and before.f.reader["CFF "] != after.f.reader["CFF "]:
        for g, h in zip(order, after.order):
            if not before.equal(g, after, h):
                raise ValueError(f"Changed outline or metrics for {g}")
    if drop:
        for text in ("AVATAR To office ffi fi fl", "café e\u0301 A\u0308", "“ÀV” — …！，「」。"):
            for features in ({}, {"liga": False, "kern": False}):
                for_original = shape(raw, text, features)
                for_subset = shape(out, text, features)
                if [(before.order[g], *v) for g, *v in for_original] != [
                    (order[g], *v) for g, *v in for_subset
                ]:
                    raise ValueError(f"Shaping changed for {text!r}")


def stats(data, f):
    return dict(
        bytes=len(data),
        glyphs=f["maxp"].numGlyphs,
        mappings=len(f.getBestCmap()),
        sha256=hashlib.sha256(data).hexdigest(),
    )


def convert(path, reference, role, family, args, keep, warnings):
    raw = path.read_bytes()
    original = open_font(io.BytesIO(raw))
    before = Face(original)
    drop = set()
    if reference:
        with open_font(reference) as ref:
            drop = select(before, Face(ref), args.profile, keep, warnings)
            if drop and not set(range(32, 127)) <= before.map.keys() & ref.getBestCmap().keys():
                raise ValueError("Fallback requires printable ASCII in both faces")
    # Reopen lazily so untouched tables are copied verbatim.
    f = open_font(io.BytesIO(raw))
    if "DSIG" in f and (drop or not args.keep_name):
        warnings.append(f"Removed invalidated DSIG from {role}")
        del f["DSIG"]
    if drop:
        shrink(f, before, drop)
    order = f.getGlyphOrder() if drop else before.order
    rename(f, family, role, args.keep_name, not args.family_name)
    stream = io.BytesIO()
    f.save(stream)
    out = stream.getvalue() if drop or not args.keep_name else raw
    after = Face(open_font(io.BytesIO(out)))
    verify(before, after, raw, out, drop, order)
    if not args.keep_name:
        names = after.f["name"]
        if "CFF " in f and after.f["CFF "].cff.fontNames[0] != slug(family) + "-" + role:
            raise ValueError("PostScript name mismatch")
        if names.getDebugName(16) != family or names.getDebugName(6) != slug(family) + "-" + role:
            raise ValueError("Family name verification failed")
    ext = ".ttf" if "glyf" in f else ".otf"
    return out, dict(
        file=slug(family) + "-" + role + ext,
        before=stats(raw, original),
        after=stats(out, after.f),
        removed=len(drop),
    )
