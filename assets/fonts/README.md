# Bundled fonts

These two faces are committed to the repository so that a clean clone builds the
same PDFs on a machine with no CJK font installed at all.

| file | family | weight | size |
| --- | --- | --- | --- |
| `NotoSansSC-Regular.ttf` | Noto Sans SC | 400 | 7.3 MB |
| `NotoSansSC-Bold.ttf` | Noto Sans SC | 700 | 7.3 MB |

* Upstream: Noto Sans SC, version 2.04 (Google Fonts / notofonts), SIL Open Font
  License 1.1, licence text in `OFL.txt` next to the faces.
* Subset: each face was instanced from the upstream variable font at the weight
  above (fontTools `varLib.instancer`) and then subset with `pyftsubset` to the
  GBK repertoire (21,886 code points: CJK ideographs, Latin, digits, CJK
  punctuation) plus the common typographic marks used by the layouts.
* Effect: `scripts/theme.py` registers these files first, so the build is
  deterministic and needs no system font. Scripts still fall back to a system
  CJK face and finally to the reportlab built-in `STSong-Light` face, so a
  deleted `assets/fonts` breaks nothing.
* Extending the character set: drop a full `NotoSansSC-Regular.ttf` /
  `NotoSansSC-Bold.ttf` (same file names) over these two files; nothing else
  changes. Deployments that keep fonts elsewhere can point `FONT_DIR` at that
  folder instead.

Reproduce the subset with:

```bash
python -m pip install fonttools brotli
python scripts/bundle_fonts.py --source /path/to/NotoSansSC-VF.ttf
```
