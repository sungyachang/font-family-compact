"""Identify static faces and keep family, style and license metadata coherent."""

import hashlib
import re
import unicodedata

from fontTools.ttLib import TTFont

STYLES = ("Regular", "Bold", "Italic", "BoldItalic")


def open_font(data):
    f = TTFont(data, recalcTimestamp=False, recalcBBoxes=False, lazy=True)
    if (
        f.flavor
        or any(k in f for k in ("fvar", "gvar", "CFF2"))
        or ("glyf" in f) == ("CFF " in f)
        or not all(k in f for k in ("name", "OS/2", "post", "cmap", "head", "hmtx"))
    ):
        f.close()
        raise ValueError("Expected a static glyf or CFF1 sfnt")
    return f


def preferred(names, typographic, legacy):
    # Avoid mixing a localized-only typographic record with an English legacy style.
    for n in (typographic, legacy):
        value = names.getName(n, 3, 1, 0x409) or names.getName(n, 3, 10, 0x409)
        if value:
            return value.toUnicode()
    return names.getDebugName(typographic) or names.getDebugName(legacy)


def identify(path, explicit=False):
    with open_font(path) as f:
        name = f["name"]
        family = preferred(name, 16, 1)
        if not family:
            raise ValueError(f"Missing family name: {path}")
        style = preferred(name, 17, 2) or ""
        suffix = re.split("[-_]", path.stem)[-1]
        if not explicit and re.search(
            "medium|light|thin|black|semibold|demibold|extrabold|condensed|expanded",
            style + suffix,
            re.I,
        ):
            return None
        metadata = f["OS/2"]
        flags = f["head"].macStyle
        bold = flags & 1 or metadata.fsSelection & 32 or metadata.usWeightClass >= 600
        italic = flags & 2 or metadata.fsSelection & 513 or f["post"].italicAngle

        def bits(s):
            return int("bold" in s.lower()) + 2 * bool(re.search("italic|oblique", s, re.I))

        named = bits(style)
        marked = int(bool(bold)) + 2 * bool(italic)
        if named and marked and named != marked and named | marked not in (named, marked):
            raise ValueError(f"Conflicting style metadata: {path}")
        role = named | marked
        if not explicit and suffix.lower() in {s.lower() for s in STYLES} and bits(suffix) != role:
            raise ValueError(f"Ambiguous filename and style: {path}. Specify files explicitly.")
        return family, STYLES[role], metadata.usWeightClass


def discover(args, warnings):
    chosen = {s: getattr(args, s) for s in STYLES if getattr(args, s)}
    if args.directory:
        if chosen:
            raise ValueError("Use a directory or individual files, not both")
        paths = [
            (None, p)
            for p in sorted(args.directory.iterdir())
            if p.suffix.lower() in (".ttf", ".otf")
        ]
    else:
        paths = chosen.items()
    files, weights, families = {}, {}, set()
    for requested, p in paths:
        info = identify(p, bool(requested))
        if not info:
            warnings.append(f"Ignored non-target style: {p.name}")
            continue
        family, role, weight = info
        if requested and requested != role:
            raise ValueError(f"{p.name} identifies as {role}, expected {requested}")
        if role in files:
            raise ValueError(f"Multiple candidates for {role}. Specify files explicitly.")
        files[role] = p
        weights[role] = weight
        families.add(family)
    if not {"Regular", "Italic"} <= files.keys() or len(families) != 1:
        raise ValueError("Supply Regular and Italic from a single family")
    for slant, upright in (("Italic", "Regular"), ("BoldItalic", "Bold")):
        if slant in files and upright in files and weights[slant] != weights[upright]:
            raise ValueError(f"Weight mismatch: {slant} vs {upright}")
    if "Bold" in files and weights["Bold"] <= weights["Regular"]:
        raise ValueError("Bold must be heavier than Regular")
    if "BoldItalic" in files and weights["BoldItalic"] <= weights["Italic"]:
        raise ValueError("BoldItalic must be heavier than Italic")
    return families.pop(), files


def slug(name):
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    stem = re.sub("[^A-Za-z0-9]", "", plain)
    if not stem or len(stem) > 50 or not name.isascii():
        stem = (stem[:40] or "Family") + hashlib.sha256(name.encode()).hexdigest()[:10]
    return stem


def licenses(files, extra, family, warnings):
    docs = {}
    extra = list(extra)
    for directory in {p.parent for p in files.values()}:
        for p in directory.iterdir():
            if p.is_file() and re.fullmatch(
                r"(OFL|LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)(\.(txt|md))?", p.name, re.I
            ):
                extra.append(p)
    texts = []
    outputs = {family.casefold(), slug(family).casefold()}
    for p in extra:
        raw = p.read_bytes()
        if p.name in docs and docs[p.name] != raw:
            raise ValueError(f"Conflicting license files: {p.name}")
        docs[p.name] = raw
        texts.append(raw.decode("utf8", "replace"))
    for path in files.values():
        with open_font(path) as f:
            if "CFF " in f:
                top = f["CFF "].cff.topDictIndex[0]
                texts.extend(str(getattr(top, k, "")) for k in ("Notice", "Copyright"))
            texts.extend(r.toUnicode() for r in f["name"].names if r.nameID in (0, 13))
    if not docs:
        warnings.append(
            "No license file found. Check modification and redistribution rights and supply --license."
        )
    for text in texts:
        header = re.split(r"SIL OPEN FONT LICENSE Version|PREAMBLE", text)[0]
        for match in re.finditer(r"reserved\s+font\s+names?\b\s*[:=]?\s*([^\n.;]+)", header, re.I):
            clause = match[1]
            names = re.findall(r"""['"‘“]([^'"’”]+)['"’”]""", clause) or re.split(
                r",| and ", clause
            )
            for name in names:
                key = name.strip()
                if key and any(key.casefold() in output for output in outputs):
                    raise ValueError(
                        f"Reserved Font Name {key!r}. Choose a different --family-name."
                    )
    return docs


def rename(f, family, role, keep, suffix):
    names = f["name"]
    style = "Bold Italic" if role == "BoldItalic" else role
    ps = slug(family) + "-" + role
    full = family + " " + style
    values = {
        1: family,
        2: style,
        3: f"{f['head'].fontRevision:.3f};{ps}",
        4: full,
        6: ps,
        16: family,
        17: style,
        18: full,
        21: family,
        22: style,
    }
    if keep:
        return
    localized = {
        (r.platformID, r.platEncID, r.langID): r.toUnicode()
        for n in (1, 16)
        for r in names.names
        if r.nameID == n
    }
    for key in list(localized):
        if key[0] == 3 and key[2] == 0x409 or key[0] == 1 and key[2] == 0:
            localized[key] = family
    for r in list(names.names):
        if r.nameID not in values:
            continue
        value = values[r.nameID]
        if suffix and r.nameID in (1, 16, 21, 4, 18):
            old = localized.get((r.platformID, r.platEncID, r.langID))
            if old and old != family:
                value = old.removesuffix(" Compact") + " Compact"
                if r.nameID in (4, 18):
                    value += " " + style
        try:
            r.string = value.encode(r.getEncoding())
        except UnicodeEncodeError:
            names.names.remove(r)
    for n in (1, 2, 3, 4, 6, 16, 17):
        names.setName(values[n], n, 3, 1, 0x409)
    if "CFF " in f:
        cff = f["CFF "].cff
        cff.fontNames[0] = ps
        top = cff.topDictIndex[0]
        top.FamilyName = family if family.isascii() else slug(family)
        top.FullName = top.FamilyName + " " + style
        if hasattr(top, "FontName"):
            top.FontName = ps
        for i, fd in enumerate(getattr(top, "FDArray", [])):
            if hasattr(fd, "FontName"):
                fd.FontName = f"{ps}.{i}"
