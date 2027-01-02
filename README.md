# font-family-compact

**English** · [繁體中文](README.zh-TW.md)

Shrink static TrueType (`glyf`) and OpenType CFF1 families for e-readers that can use **the matching upright face for missing italic glyphs**. The CLI runs independently of any reader source tree.

For families that share upright CJK outlines across styles, keep Regular and Bold complete while retaining native Latin italics in smaller Italic and BoldItalic files.

## Do I need this?

Try `--dry-run` if your italic files are nearly as large as their upright partners and you need space on the card. Families that duplicate thousands of CJK glyphs can shrink considerably.

| Four-face family | Original | Compact | Saved |
|---|---:|---:|---:|
| GenKiMin EB Garamond TW | 61.16 MB | 31.76 MB | 48.1% |
| GenKiMin Alegreya TW | 60.52 MB | 31.12 MB | 48.6% |

[Measured file sizes](docs/results.md) use decimal MB. With [single-style mapping](https://github.com/jpirnay/witchhunt-reader/pull/1539), each style must fit individually. Compacting can help an oversized italic face fit. It leaves Regular and Bold complete, so an oversized upright face remains a problem. The old MMU measurements cannot predict current RAM use or page-turn speed.

Skip conversion if your fonts already fit and storage is ample, if you have only upright files, or if a Latin reading font with a separate CJK backup meets your needs. The default profile keeps distinct CJK italics, so those families may shrink very little.

## Check your reader first

| Reader | Recommendation |
|---|---|
| Witch Reader 2.60 and earlier | Keep the original fonts. Removed characters may appear as �. |
| Builds with #1539 alone | Keep the originals. Mapping one style at a time does not provide glyph fallback. |
| Builds with [#1547](https://github.com/jpirnay/witchhunt-reader/pull/1547) | Try Compact in EPUB, TXT or Markdown. See the tested X3 builds below. |
| KOReader, other readers and desktop or mobile apps | Unverified here. Keep the originals unless you have checked fallback in each style. |

### X3 preview

| Sample | Compact as Reading Font | Compact as Backup Font |
|---|---|---|
| zh-Hant · Styles | <img width="300" alt="X3 · zh-Hant · Styles · Compact as Reading Font" src="https://github.com/user-attachments/assets/62b67212-b3bf-4386-806f-c127981ae6f6" /> | <img width="300" alt="X3 · zh-Hant · Styles · Compact as Backup Font" src="https://github.com/user-attachments/assets/c2bf68a5-f871-4993-97fe-ea49af547797" /> |

[All eight photos and test notes](docs/X3.md) · The columns show Compact in the reading and backup roles.

## Install and run

Use Python 3.11 or later. Install directly from GitHub with pipx and Git.

```sh
pipx install git+https://github.com/sungyachang/font-family-compact.git@v0.2.0
```

Alternatively, use Git and a virtual environment on macOS or Linux.

```sh
git clone --branch v0.2.0 https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Windows PowerShell users can run the virtual environment's executables directly (Python 3.11 shown). Use this instead of the shell commands above.

```powershell
git clone --branch v0.2.0 https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\font-family-compact.exe .\Family --dry-run
.\.venv\Scripts\font-family-compact.exe .\Family -o output
```

For pipx or an activated environment, use the following commands. Replace `./Family` or `.\Family` with the folder containing one family's static Regular and Italic files and any matching bold styles.

```sh
font-family-compact --help
font-family-compact ./Family --dry-run
font-family-compact ./Family -o output
```

### Try the result in Witch Reader

1. Find the new subfolder under `output`. The family name ends in `Compact` by default. Keep the originals on your computer.
2. In the web interface, open **Font Manager → Upload a font** and upload the new font files together.
3. Choose the family as **Reading Font** or **Backup Font**. Open a mixed-language EPUB with italic and bold italic text. Compare it with the originals before removing any fonts from the card.

### More CLI examples

The following multi-line examples use a POSIX shell.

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

Regular and Italic are required. Same-weight pairs must have matching OS/2 weights. This table assumes the fallback behavior in [Witch Reader PR #1547](https://github.com/jpirnay/witchhunt-reader/pull/1547). R, I, B and BI stand for Regular, Italic, Bold and BoldItalic.

| Files | Default action | Reader consequence |
|---|---|---|
| R I B BI | Subset I against R and BI against B | Native Latin styles with matching upright fallback |
| R I B | Subset I against R | BI synthesis depends on the reader |
| R I BI | Subset I against R and keep BI complete | B can resolve to R |
| R I | Subset I against R | Synthetic BI also needs upright fallback |

Use `--keep-full-italic` to keep Italic complete in a two-file family. Older commands with `--allow-synthetic-risk` still work and give the default behavior. The CLI never removes BI coverage against R.

In compatible firmware, EPUB, TXT and Markdown try the requested style and then its upright counterpart within each family, including the Backup Font. Check support for synthetic bold italic as well. Keep the originals for other readers and rendering paths.

## FAQ and troubleshooting

**Two files or four?** Regular + Italic is enough with synthetic bold italic fallback. Include Bold and BoldItalic for native bold styles. Since v0.2.0, pairs are compacted by default. `--keep-full-italic` applies only to pairs.

**Why is Chinese upright?** The reader uses the matching upright glyph when the italic file lacks it. Latin stays italic. Chinese may lose visible emphasis. Use the originals if that distinction matters.

**Why do I see � or a different typeface?** Switch back to the originals. Check your firmware, upload every generated face together and verify both font selections. In builds with #1547, a Compact family can also be a Backup Font. Test bold italic separately.

**Why did the size barely change?** The default `cjk` profile keeps glyphs with different outlines or metrics. Shared components can also remain. The broader `western` profile can change spacing and symbol shapes. Review its warnings before using it.

**Will pages turn faster or use less RAM?** Neither is guaranteed. The table measures storage savings.

**Can I undo this?** Reinstall your originals. The CLI leaves them untouched. Removed mappings cannot reliably be reconstructed from the compact files alone.

**Output already exists?** Choose a fresh output path. For JSON, supply a new report filename outside the generated family folder and omit `--dry-run`.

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

**Historical reproduction only.** The `ed6210d` harness requires missing glyphs in `risk`. Do not use that assertion to evaluate #1547.

Optional Linux host validation requires Git, CMake, Ninja, C++20, the reader's host dependencies and trusted external checkouts. The script archives the specified reader revision and its initialized matching SDK under a fresh `build/witch`, then replaces the benchmark entry point **in the copy**. Upstream CMake fetches GoogleTest, ArduinoJson and SdFat. For offline use set `READER_DEPS` to an absolute path to an existing compatible CMake `_deps` directory. The reader adapter and EPUB fixture rely on the experimental branch's host APIs. Only these development tools have that dependency.

The reference run used Python 3.13.5, [GenKiMin-EBGaramond](https://github.com/sungyachang/GenKiMin-EBGaramond) at `49f1df8`, [GenKiMin-Alegreya](https://github.com/sungyachang/GenKiMin-Alegreya) at `093f874`, and genyo-font at `880b7c9`. Supply the generated TW, TC and TW-K10 folders under each GenKiMin checkout's `build/fonts`. The CID fixture uses GenKiMin2 TW R/B OTFs as both upright and test-only italic slots with adjusted names and flags. The independent OpenDyslexic control uses genuine Latin CFF italics with a replacement family name.

```sh
sh tools/build-reader.sh ../witchhunt-reader ed6210d
python tools/cff_fixture.py ../genyo-font build/cid
python tools/matrix.py ../GenKiMin-EBGaramond ../GenKiMin-Alegreya build/matrix -j 3
python tools/package_x3.py build/matrix build/x3
(cd build/x3 && sha256sum -c SHA256SUMS)
```

Use fresh output directories. In the historical matrix, two uses `--keep-full-italic` as a control, risk uses the current two-file default and western uses all four faces. View [results](docs/results.md), [CSV](docs/summary.csv) or [JSON](docs/summary.json). Each local case also contains a result.json with font checksums, per-style SD block bytes, admission at the threshold and adjacent counts, 32 and 54 pages, log capacity and rendering traces.

The adapter checks file discovery, assignment, fitsStore, planLayout and actual TtfFontSet loads on SimNorFlash. It compares AV kerning, ffi resolution, effective face, advances and bitmap hashes at four sizes at 54 pages. Fallback glyphs must match the corresponding upright. MMU use depends on mapped tables, lookup filters and store layout. File bytes alone do not determine it.

See the [X3 guide](docs/X3.md) for current checks and the [archived instructions in Chinese](docs/historical/X3.zh-TW.md) for the old fixtures.
