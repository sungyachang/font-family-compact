# font-family-compact

**English** · [繁體中文](README.zh-TW.md)

Shrink static TrueType (`glyf`) and OpenType CFF1 families for e-readers that can use **the matching upright face for missing italic glyphs**. The CLI runs independently of any reader source tree.

For families that share upright CJK outlines across styles, keep Regular and Bold complete while retaining native Latin italics in smaller Italic and BoldItalic files.

| Four-face family | File size | Minimum MMU pages |
|---|---:|---:|
| GenKiMin EB Garamond TW | 61.16 → 31.76 MB | 40 → 28 |
| GenKiMin Alegreya TW | 60.52 → 31.12 MB | 39 → 27 |

The [host tests](docs/results.md) simulate one family at a time. Actual X3 headroom and screen rendering still need a device test.

**Check reader compatibility first.** Use the original fonts on readers without intra-family fallback. For two-file families, the default keeps Italic complete to protect synthetic BoldItalic.

## Install and run

Use Python 3.11 or later. Install directly from GitHub with pipx and Git.

```sh
pipx install git+https://github.com/sungyachang/font-family-compact.git
```

Alternatively, clone the repository and use a virtual environment.

```sh
git clone https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Replace `./Family` with your font directory.

```sh
font-family-compact --help
font-family-compact ./Family --dry-run
font-family-compact ./Family -o output
```

If your license file is stored elsewhere and you want a JSON report, use a fresh output directory.

```sh
font-family-compact ./Family -o output-with-report \
  --license ./OFL.txt --report output-with-report/report.json
```

The directory scan reads immediate .ttf and .otf files. It skips recognizable extra styles such as Medium and rejects ambiguous candidates. To select specific files, use the following form.

```sh
font-family-compact --regular Family-Regular.otf --italic Family-Italic.otf \
  --bold Family-Bold.otf --bold-italic Family-BoldItalic.otf \
  --family-name "My Reader" --keep-unicodes U+3040-309F,30A0-30FF \
  --keep-text keep.txt -o output
```

This writes `output/MyReader/MyReader-Regular.otf` and its companions. Provide a new family directory and a new report path outside it. All faces are verified before publishing the directory. Source files remain untouched. The optional report includes SHA-256, size, glyph count, Unicode mapping count, removed mappings, totals and warnings. Dry runs verify in memory and write nothing. Exit codes are 0 for success, 1 for processing failure and 2 for argument syntax errors.

## Which files to supply

Regular and Italic are required. Same-weight pairs must have matching OS/2 weights. The following behavior targets the [experimental Witch Reader branch](https://github.com/sungyachang/witchhunt-reader/tree/experiment/intra-family-glyph-fallback). R, I, B and BI stand for Regular, Italic, Bold and BoldItalic.

| Files | Default action | Reader consequence |
|---|---|---|
| R I B BI | Subset I against R and BI against B | Native Latin styles with matching upright fallback |
| R I B | Subset I against R | BI resolves to B and loses slant |
| R I BI | Subset I against R and keep BI complete | B can resolve to R |
| R I | Keep I complete | Synthetic BI draws from I without matching upright fallback |

Use `--allow-synthetic-risk` only for experiments or a reader that safely resolves synthetic styles. It enables two-file subsetting. The tested reader lost Chinese coverage in synthetic BI in every forced two-file case. The CLI never removes BI coverage against R.

On the tested revision, EPUB BackupFont resolves runs before measurement for loaded SD outline fonts. It checks the base and following overlay marks, skips default ignorables and assumes printable ASCII. It tries a physical upright of the same weight before external backup. Both styles must be native. Paths that bypass this helper, UI text, older firmware, other readers and unsupported clusters can show missing glyphs or incorrect weights. Keep the unmodified fonts for general use.

## Selection and verification

- Default `--profile cjk` considers Han, Hiragana, Katakana, Hangul and Bopomofo Unicode scripts. It keeps glyphs with different horizontal or vertical metrics, vertical origins or decomposed outlines. Equal simple TrueType data and self-contained CID programs have fast comparisons. Different hinting or raster fitting can still change pixels.
- `--profile western` also replaces other non-Latin mappings, including symbols and scripts that may need contextual shaping. It permits differences in outlines and metrics and reports them. This may affect text layout.
- Both profiles protect ASCII, Latin letters, punctuation, combining marks, separators, control and private-use characters, common Latin ligatures, variation-sequence bases and characters missing from the upright. Repeat `--keep-unicodes` with comma-separated hexadecimal scalars or inclusive ranges, or `--keep-text` with UTF-8 files. These add protection to existing mappings. Both faces must cover printable ASCII before any removal.
- FontTools retains relevant layout dependencies across scripts and features, legacy kerning and hinting. Shared glyphs, components and substitutions can survive after a mapping is removed. The CLI reopens each face, checks mappings, outlines, metrics and metadata, and compares sample HarfBuzz shaping with kerning and ligatures enabled and disabled. Samples cannot prove contextual shaping across all scripts or fallback boundaries.
- Uprights keep their original glyph order and tables except naming, necessary header checksums, CFF naming data and invalidated signatures. Use static standalone sfnt files with consistent Unicode cmaps. Variable fonts, collections, CFF2 and web fonts are unsupported. The tool targets conventional outlines and OpenType layout. Avoid fonts relying on custom tables, bitmap strikes, color layers or non-Unicode encodings that a subsetter may discard.

## Naming and licenses

By default family names gain a space and `Compact`. Use `--family-name NAME` for a replacement or `--keep-name` to preserve existing names, including their original style linking. Original names can collide with installed fonts or caches. Filename stems and PostScript names use ASCII with a deterministic hash for long or non-ASCII names. CFF names are synchronized. Original weight, style flags, author, copyright and license records are preserved.

Only process fonts you may modify. The CLI copies common adjacent license files and accepts repeated `--license PATH` options for other notices. It checks common Reserved Font Name declarations and rejects detected conflicts even with `--keep-name`. This heuristic cannot establish permission or detect every naming restriction. Check the source terms, including [OFL conditions](https://openfontlicense.org/open-font-license-official-text/), all localized names and required notices before redistribution. Use a distinct new name when required.

## Development

```sh
python -m pip install -r requirements-dev.txt
python -m pip install --no-build-isolation -e .
python -m pytest -q
```

Tests build small TTF and CFF fonts locally, including UVS, composite glyphs, kerning, ligatures, unique italic mappings, weight and metric mismatches, localized names, protected ranges and unsafe paths.

## Reader integration

Optional Linux host validation requires Git, CMake, Ninja, C++20, the reader's host dependencies and trusted external checkouts. The script archives the specified reader revision and its initialized matching SDK under a fresh `build/witch`, then replaces the benchmark entry point **in the copy**. Upstream CMake fetches GoogleTest, ArduinoJson and SdFat. For offline use set `READER_DEPS` to an absolute path to an existing compatible CMake `_deps` directory. The reader adapter and EPUB fixture rely on the experimental branch's host APIs. Only these development tools have that dependency.

The reference run used Python 3.13.5, [GenKiMin-EBGaramond](https://github.com/sungyachang/GenKiMin-EBGaramond) at `49f1df8`, [GenKiMin-Alegreya](https://github.com/sungyachang/GenKiMin-Alegreya) at `093f874`, and genyo-font at `880b7c9`. Supply the generated TW, TC and TW-K10 folders under each GenKiMin checkout's `build/fonts`. The CID fixture uses GenKiMin2 TW R/B OTFs as both upright and test-only italic slots with adjusted names and flags. The independent OpenDyslexic control uses genuine Latin CFF italics with a replacement family name.

```sh
sh tools/build-reader.sh ../witchhunt-reader ed6210d
python tools/cff_fixture.py ../genyo-font build/cid
python tools/matrix.py ../GenKiMin-EBGaramond ../GenKiMin-Alegreya build/matrix -j 3
python tools/package_x3.py build/matrix build/x3
(cd build/x3 && sha256sum -c SHA256SUMS)
```

Use fresh output directories. The four, three, no-bold and two cases follow the table above in order. The risk case forces two-file subsetting and western uses all four faces. View [results](docs/results.md), [CSV](docs/summary.csv) or [JSON](docs/summary.json). Each local case also contains a result.json with font checksums, per-style SD block bytes, admission at the threshold and adjacent counts, 32 and 54 pages, log capacity and rendering traces.

The adapter checks file discovery, assignment, fitsStore, planLayout and actual TtfFontSet loads on SimNorFlash. It compares AV kerning, ffi resolution, effective face, advances and bitmap hashes at four sizes at 54 pages. Fallback glyphs must match the corresponding upright. MMU use depends on mapped tables, lookup filters and store layout. File bytes alone do not determine it.

The [X3 guide](docs/X3.zh-TW.md) covers installation, checking the bilingual EPUB and restoring the original setup. Start with `build/x3/four.zip`. Each ZIP is an alternative set with the same family names. Never overlay different sets. No firmware or device changes are performed.
