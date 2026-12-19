# Bundled fonts — Noto Sans SC

| File | Role | Size | SHA-256 |
| --- | --- | --- | --- |
| `fonts/NotoSansSC-Regular.ttf` | body / regular 400 | 10,540,644 B | `450625c8d46ab3df97b7904ded955ec2746d17ec76740cb1e91d1ba63a0f89af` |
| `fonts/NotoSansSC-Bold.ttf` | titles / bold 700 | 10,530,408 B | `0066a522a1ac007c1d72bc4fccb114f80ff7294641c78cead9715bd14d43b9ea` |

- Family: **Noto Sans SC**; styles Regular (400) and Bold (700).
- Version: **2.004-H2** (OpenType names: `NotoSansSC-Regular` / `NotoSansSC-Bold`, TrueType `glyf` outlines).
- License: **SIL Open Font License 1.1** — full text in [`OFL.txt`](OFL.txt). Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.
- Source: Google Fonts, family `Noto Sans SC` (CSS2 API `wght@400;700`, v41 static TTF instances):
  - https://fonts.gstatic.com/s/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaG9_FnYw.ttf
  - https://fonts.gstatic.com/s/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaGzjCnYw.ttf
- The two files are shipped unmodified. `scripts/theme.py` checks both SHA-256 digests before registering them; a mismatch is a hard build error.
- `scripts/theme.py` embeds subset TrueType faces (`/FontFile2` + `/ToUnicode`) in every PDF, so the PDFs need no system-installed font.
- Verify from the repository root:

```bash
sha256sum -c fonts/SHA256SUMS
```
