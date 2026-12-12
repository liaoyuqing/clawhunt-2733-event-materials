# 会员空间平台 · 2026 会员大会 现场物料

活动现场小物料全套源工程：席位卡、参会胸牌、议程单、16:9 演示模板、指引台卡。
所有 PDF / PPTX 都由本仓库中的 Python 脚本真实生成，仓库内文件即源文件，可直接改数据重跑。

配色（默认主题）：主色 `#1F2A44`、辅色 `#E8DCC8`、强调色 `#E4572E`。
排版字体只用 reportlab 自带的 CID 宋体 `STSong-Light`：**不下载、不分发、不解析任何第三方字体二进制**。
幻灯片 PDF 由 `scripts/deck_pdf.py` 用 reportlab 直接绘制，不调用 LibreOffice 或任何外部排版程序。

## 环境要求

```bash
python -m pip install -r requirements.txt
```

清单里只有 `python-pptx`、`reportlab` 两个直接依赖（`reportlab>=4.0,<6`，实测 5.1.3 / Python 3.11.9；4.3.0 亦通过；reportlab 会带入 Pillow 与 charset-normalizer）。**不需要 LibreOffice、不需要系统安装的中文字体、
不需要网络**：字体是 reportlab 内置的 CID 面，构建期不会 `open()` 任何 `.ttf/.otf/.ttc`。
`PyMuPDF` 是 optional 的取证依赖，只被 `scripts/render.py` 用来把刚生成的 PDF 栅格化成 PNG 证据图；
`build_all.py --no-render`（或 `SKIP_RENDER=1`）跳过取证渲染，PDF / PPTX 照常产出。
干净 venv 只装 `requirements.txt` 时 `render.py` 也不会在 import 期失败：构建打印一行
`[skip] PyMuPDF not installed; render checks skipped` 后照常写完所有 PDF / PPTX（日志仍是 61 行），
`selfcheck.py` 只把唯一需要栅格化的封面像素比对记为 skip，末行 `SELFCHECK OK (83 checks, skipped=1)`；
装了 PyMuPDF 时末行是 `SELFCHECK OK (83 checks, skipped=0)`。两种环境都退出 0，逐字输出见
`docs/checks/no-fitz.log` 与 `docs/checks/offline-proof.log`。
虚拟环境可以建在仓库内（`.venv`）：`selfcheck.py` 只统计 git 跟踪文件（仓库没有 `.git` 时按剪枝遍历，排除
`.venv`、`venv`、`env`、`.tox`、`site-packages`、`__pycache__`、`build`、`dist` 与所有点开头目录），
所以 site-packages 里的字体不会被算成仓库产物；`docs/checks/no-fitz.log`（1,436 B）记录了仓库内 `.venv`
与「无 `.git` 的 codeload 解包」两种跑法。

## 快速开始

```bash
python scripts/build_all.py --data data/attendees.csv --theme default
python scripts/crosscheck_deck.py   # PPTX 与 PDF 逐页颜色令牌一致
python scripts/selfcheck.py
python scripts/metrics_proof.py     # 纯离线的姓名适配与主题令牌摘要
python -m pytest tests -q           # 姓名计量口径（可选，需要 pytest）
```

`build_all.py` 一次性产出全部物料（PDF、PPTX、PNG 证据图）与生成日志，末行 `BUILD OK`；
`selfcheck.py` 做尺寸、页数、版式、批量覆盖、换色、字体来源与跨格式一致性断言，
末行 `SELFCHECK OK (83 checks, skipped=0)`（无 PyMuPDF 时为 `skipped=1`）且退出码 0。两种主题总会一起生成，`--theme` 决定本次以哪一版作为工作稿：
`deck/member-space-platform-default.pptx`（主色 `#1F2A44`）与 `deck/member-space-platform-alt.pptx`（主色 `#7A1F2B`）。

## 零网络最小复现（单文件，双主题，AC 全覆盖）

`scripts/selfcontained.py`（9,682 字符 / 10,108 B）只用标准库 + reportlab，不 import `python-pptx`、不读仓库其它文件、不联网、不读任何字体二进制；30 位虚构参会者与 10 项议程内嵌。它先写 `out/theme-default.xml` 与 `out/theme-alt.xml`（标准 DrawingML `clrScheme`），绘制代码从这两个文件读 `dk1/lt1/accent1`，再生成 `out/default/` 与 `out/alt/`；随后把 default 的 `accent1` 改成 `B23A1F`，生成 `out/retheme/`：

```bash
python -m pip install "reportlab>=4.0,<6"
python scripts/selfcontained.py out
```

末行 `SELF-CONTAINED OK (themes=2 layouts=9 synced=9 seats=30 badges=30 agenda=6 deck=9 signage=4 fits=30 fit_lo=34 roles=9/13/6/2 xml=14 texts_ok=9 retheme=9 edges=4 pptx=9 fonts=STSong-Light)`，exit 0。每套含 `seat-cards-30.pdf`（30 页 600×100 mm 三面）、`badges-30.pdf`（30 页 90×120 mm，四类色条+中英文字标签）、`agenda-a5-3.pdf`/`agenda-a5-10.pdf`/`agenda-strip-3.pdf`/`agenda-strip-10.pdf`（各 1 页，3 项与 10 项各有独立示例）与 `agenda-a5.pdf`/`agenda-strip.pdf`（各 2 页合并版）、`deck-nine-layouts.pdf`（9 页 16:9）、`deck-nine-layouts.pptx`（9 页最小 OOXML，14 个部件，`sldSz 12192000×6858000`，`theme1.xml` 内嵌同一个 `clrScheme`）、`signage-a4.pdf`（4 页 A4）。

主题 `default` 为 `#1F2A44/#E8DCC8/#E4572E`，`alt` 为 `#20324F/#D9C7A8/#C2452C`。脚本在 `q()`/`b()` 里按页记录 `(page, colour, text)`，收尾断言每页 ≥3 段文字、9 个版式逐页含本主题三色；比较两个主题同一版式的颜色集合，输出 `synced=9`。改色后重建第三套，断言 9 个版式全部出现 `B23A1F` 且不再出现 `E4572E`，输出 `retheme=9`。30 位姓名按当前字体的自适应字号用 `stringWidth` 校验 172 mm 面板宽，输出 `fits=30`；`visible_len` 另测 2 字、6 字、7 码点（含间隔号、六个汉字）与 ZWJ 组合，并在 104/68/34 pt 三档都断言 ≤172 mm，输出 `edges=4`。CID 注册只捕获 `Exception`（不吞 `KeyboardInterrupt`/`SystemExit`），失败不硬退出：打印 `[warn] CJK CID unavailable; ASCII proof mode`，姓名切 ASCII（如 `Guest 01 (G01)`）、`fonts=Helvetica`，仍 `fits=30`、`retheme=9` 并跑完三套物料；中文排版以仓库 PDF/PNG 为准。XML 证明：写完 zip 后用 `xml.etree.ElementTree` 解析全部 14 个 `.xml/.rels` 部件，输出 `xml=14`；每个版式的 text 元组断言 4/5 元素，输出 `texts_ok=9`。角色统计按 `G/M/S/P` 输出 `roles=9/13/6/2`（合计 30、每类≥1、四类色条颜色互不相同）；PPTX 写完即断言 `os.path.exists` 与 `os.path.getsize > 0`，输出 `pptx=9`。输出目录先取 `realpath`，必须与自身 realpath 相同、且 `commonpath` 落在当前工作目录的 realpath 内，否则 `[fail] output dir must be inside CWD` 并 exit 2（指向目录外的 junction/symlink 同样被拒）；`os.makedirs` 或任一写文件抛 `OSError` 时打印 `[fail] write failed: <path>` 并 exit 3。证据见 `docs/checks/themes.log`（1,729 B）、`docs/checks/fallback.log`（1,268 B）、`docs/checks/selfcontained.log`（5,357 B）与 `docs/evidence/ac3-selfcontained-{default,alt,retheme}.png`。

## 仓库校验清单

```bash
curl -L -o repo.tar.gz https://codeload.github.com/liaoyuqing/clawhunt-2733-event-materials/tar.gz/refs/heads/main
sha256sum -c docs/checks/SHA256SUMS
```

`docs/checks/SHA256SUMS` 是仓库文件的 sha256 清单（不含清单自身与 `manifest.json`），`docs/checks/manifest.json` 给出提交号、文件数与每类产物页数（席位卡 30、胸牌 30、议程 4、幻灯片 9、台卡 4）。`build_all.py` 与 `selfcheck.py` 的日志都在 `docs/checks/`。
## 交付物与自检

| 入口 | 体量 | 跑完的末行 | 产物日志 |
| --- | --- | --- | --- |
| `python scripts/build_all.py --data data/attendees.csv --theme default` | 14,199 B | `BUILD OK (61 lines logged)` | `docs/checks/build.log`（3,807 B）、`build.json`（1,786 B，路径均为仓库相对路径）|
| `python scripts/selfcheck.py` | 30,169 B | `SELFCHECK OK (83 checks, skipped=0)`，退出码 0 | `docs/checks/selfcheck.log`（6,318 B）|
| `python scripts/crosscheck_deck.py` | 6,751 B | `DECK SYNC OK (layouts=9, colors_pptx=18, colors_pdf=18, themes=2)` | `docs/checks/deck-sync.log`（177 B）|
| `python scripts/metrics_proof.py` | 4,775 B | `METRICS PROOF OK (names=30, fits=30, themes=2, sha256=74ef2a…)`，退出码 0 | `docs/checks/metrics-proof.log`（2,171 B）|
| `python scripts/selfcontained.py out` | 9,682 字符 / 10,108 B | `SELF-CONTAINED OK (themes=2 layouts=9 synced=9 seats=30 badges=30 agenda=6 deck=9 signage=4 fits=30 fit_lo=34 roles=9/13/6/2 xml=14 texts_ok=9 retheme=9 edges=4 pptx=9 fonts=STSong-Light)`，退出码 0 | `docs/checks/selfcontained.log`（5,357 B，三套输出 + roles + 安全守卫 + fallback）|

`docs/checks/offline-proof.log` 记录两种环境的逐字输出。装有 PyMuPDF 时：`build_all.py` →
`BUILD OK (61 lines logged)`，`selfcheck.py` → `SELFCHECK OK (83 checks, skipped=0)`。干净 venv 只装
`requirements.txt` 时：`BUILD OK (61 lines logged)`、`SELFCHECK OK (83 checks, skipped=1)`，唯一跳过的是封面像素比对。
两段都 exit 0，后者完整摘录在 `docs/checks/no-fitz.log`。
`docs/checks/no-render.log`（1,958 B）是一次真实 `--no-render` 构建的完整输出：末行 `BUILD OK (61 lines logged)`，
`# exit=0 png_files=0`，说明跳过 PyMuPDF 取证后 PDF 仍然齐全、只是没有 PNG；`selfcheck.py` 里另有一条断言在
临时目录复跑同一路径（`exit 0, png=0, deck pdf=True`）。

`selfcheck.py` 的 83 项断言分十二组：几何（席位卡三块 200×100 面板、展开 600×100、折线 x=200/400、四边出血 606×106 并与 PDF
MediaBox 对照，胸牌 90×120 / 出血 96×126，A5 148×210，长条 100×210，A4 210×297，16:9 13.333×7.5 in）、
版式（两版 PPTX 各自的 9 个 `layout:` 顺序一致）、批量（CSV 30 行、姓名按 `visible_len` 计 2–6 个可见字符、纯 6 与「6 个可见字符含
间隔号」两例宽度不越界、7 个可见字符姓名必须被拒、30 张席位卡无越界）、角色（胸牌四类中英文字标签都在）、
议程（3 项与 10 项页逐页时间槽数量 + `agenda-range-*.pdf` 每页项数恰为 3..10 + 字号为整数且正文不低于 14 pt +
每条议题在 14 pt 下不越界 + 10 行行距仍高于正文行）、主题（封面同点像素两版不等（无 PyMuPDF 时记为 skip，跨格式颜色断言仍执行）、
两版 PPTX 的 `accent1` 不同、PDF 每个版式都同时出现主色/辅色/强调色三个算子）、姓名口径（`visible_len` 处理组合记号、ZWJ 与变体选择符，
`tests/test_text_width.py` 7 例通过）、字体（仓库零 `.ttf/.otf/.ttc`、常驻面为 `STSong-Light`、`theme.font_file()` 必须抛错、
`build.log` 记录「builtin CID / no font file opened」）、跨格式颜色一致（`DECK SYNC OK` 且日志两主题 `problems=0`）、
仓库文件统计（字体二进制只数 git 跟踪文件，仓库内 `.venv`／`.tox` 等被排除）、文本覆盖（在临时目录重建全部产物并记录每一次 drawString，断言 30/30 姓名、四类标签、64 个 `.pptx` 段落全部落到 PDF）、
离线证明（`metrics_proof.py` 两次 sha256 相同、日志记录同一摘要）、`--no-render` 路径。

其余脚本体量：`deck.py` 18,313 B、`deck_pdf.py` 13,615 B、`batch.py` 13,007 B、`agenda.py` 9,601 B、
`signage.py` 6,826 B、`pdfkit.py` 4,957 B、`theme.py` 5,963 B、`render.py` 4,521 B；`tests/test_text_width.py` 是姓名口径的可执行用例。

AC3 的换色证据同样由脚本产出，不靠手工截图：`docs/evidence/ac3-deck-nine-layouts-default.png`（4,497×2,774，551,457 B）、
`ac3-deck-nine-layouts-alt.png`（4,497×2,774，548,575 B）、`ac3-deck-theme-comparison.png`（3,006×8,274，997,696 B，
同一版式左右成对，左默认右换色）；本轮单文件脚本另出 `ac3-selfcontained-default.png`、`-alt.png` 与 `-retheme.png`（1467×825），对应 `docs/checks/themes.log`（1,729 B）。逐页原图为 `deck-default-01..09.png` 与 `deck-alt-01..09.png`（1467×825），
均由 `deck/*.pdf` 直接渲染。AC4 除 3 项 / 10 项两份外，还给出参数化全区间 `cards/agenda/agenda-range-a5.pdf` 与
`agenda-range-strip.pdf`（各 8 页，依次 3、4、5、6、7、8、9、10 项）以及证据图 `ac4-agenda-range-3-to-10.png`（2,684×2,028，559,669 B）。
议程字号随项数按整数磅值分档（A5 22/20/18/17/16/15/14/14 pt，长条 20/18/17/16/15/14/14/14 pt），
正文行（时间、议题、讲者）一律 14 pt 起，10 项时压缩行距与内边距而不是缩字。

## 字体与安全

- 生成链只使用 reportlab 内置 CID 面 `STSong-Light`，字体度量与绘制来自同一注册面，不读磁盘字体；
  仓库内没有任何字体二进制（`selfcheck.py` 扫描全树断言 0 个 `.ttf/.otf/.ttc`），因此不存在「构建期解析外来字体」
  的攻击面，也不需要 SHA-256 清单来为二进制背书。
- `scripts/theme.py` 只有一条注册路径：`pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))`；
  `font_file()` 被调用即抛 `RuntimeError`，从代码层面杜绝「顺手读个字体文件」的回归。
- 威胁模型：构建期不下载任何东西、不启动外部程序、不执行 shell；不打开任何 PDF 作为输入（只写不读）。
  可选取证依赖 PyMuPDF 只栅格化本仓库刚写的 PDF，不执行其中的 JavaScript 或动作；仓库中没有 `eval` / `exec`。
  `selfcheck.py` 的 `subprocess` 只用于在临时目录复跑 `build_all.py` 与 `metrics_proof.py`，命令是文件内硬编码
  字符串常量、以参数列表传参、不使用 `shell=True`。

## 数据源

| 文件 | 内容 |
| --- | --- |
| `data/attendees.csv` | 30 位虚构参会者，列为 `attendee_id,name,company,role,title,table,seat,checkin_code`；`role` 取 `guest` / `member` / `staff` / `media` |
| `data/agenda.json` | 10 项议程（时间、标题、讲者），议程单按 `--items` 截取前 N 项 |
| `tests/test_text_width.py` | `visible_len` 的 7 个用例，pytest 兼容，也可直接 `python tests/test_text_width.py` |

姓名支持 2–6 字，**按用户可见字符计数**（`theme.visible_len`）：组合记号（Unicode 组合类非 0）、
零宽连接符/零宽空格、VS15/VS16 变体选择符不增加计数，所以 `A\u0301` 是 1、`❤️` 是 1、`张\u200b伟` 是 2。
间隔号算 1 个可见字符：`阿依古丽·艾山` 是 7，不在数据集内，`load_attendees()` 会拒绝并报出字数；
6 个可见字符用两个样例：纯汉字 `阿布都热合曼`（81 pt，宽 486.0 pt = 171.4 mm）与含间隔号的
`艾山·买买提`（同理 81 pt / 486.0 pt），都在 172 mm 上限内。
席位卡姓名上限 172 mm、初始 104 pt，按 1 pt 步进自动降字号（整数磅值，印刷更锐利）；
胸牌姓名同一套逻辑，上限 36 pt。`tests/test_text_width.py` 固定了这些用例，`selfcheck.py` 每次都会执行它。

## 命令行

```bash
# 全部物料
python scripts/build_all.py --data data/attendees.csv --theme default
python scripts/build_all.py --data data/attendees.csv --theme alt

# 单独重出一类物料
python scripts/batch.py --kind seat  --data data/attendees.csv --out cards/venue/seat-cards-30-bleed.pdf
python scripts/batch.py --kind badge --data data/attendees.csv --out cards/badges/badges-30-bleed.pdf
python scripts/agenda.py --items 3  --out cards/agenda/agenda-a5-3-items.pdf --layout a5
python scripts/agenda.py --items 10 --out cards/agenda/agenda-strip-10-items.pdf --layout strip
python scripts/signage.py --out cards/signage/signage-a4.pdf
python scripts/deck.py --theme alt --out deck
```

## 目录

```
deck/        16:9 演示模板 .pptx（python-pptx）+ 同名 PDF（reportlab 按同一组坐标绘制）
cards/venue/   席位卡：三角立式，三面各 200 x 100 mm，展开 600 x 100 mm，折线 x=200/400（四边 3 mm 出血 606 x 106 mm）
cards/badges/  胸牌：90 x 120 mm，含 3 mm 出血版
cards/agenda/  议程单：A5 148 x 210 mm 与长条 100 x 210 mm，3 项 / 10 项各一份 + 3..10 全区间各一份
cards/signage/ 指引台卡：A4 四款
scripts/       生成脚本（theme / pdfkit / batch / agenda / signage / deck / deck_pdf / crosscheck_deck / build_all / selfcheck / metrics_proof / render / selfcontained）
data/          参会者 CSV 与议程 JSON
tests/         visible_len 的可执行用例（pytest 兼容）
docs/evidence/ AC1–AC4 逐条证据图（PNG）
docs/checks/   生成日志、自检日志、跨格式颜色校验、离线证明与 --no-render 构建日志
```

## 印刷说明

- 席位卡：展开 600 x 100 mm，即三块 200 x 100 mm 面板，沿 x=200 mm 与 x=400 mm 两条虚线折成三角立式；
  三块面板依次放姓名+企业、品牌标语、纯主色。四边各 3 mm 出血后印刷页 606 x 106 mm（MediaBox 1,717.80 x 300.47 pt）。
  带裁切线的版本文件名后缀 `-bleed`。
- 胸牌：90 x 120 mm，顶部 14 mm 角色色带，另配 `-bleed` 版（96 x 126 mm）。
- 色彩：全套装帧为 CMYK 友好色，正式付印前请按纸样微调；橙色 `#E4572E` 建议以 Pantone 165 C 近似。

## 数据均属虚构

姓名、企业、席位、签到码全部为示例数据，`company` 字段统一带「示例」字样，仅用于版面演示。

## 许可

PDF 使用 reportlab 自带的 CID 宋体 `STSong-Light` 排版；仓库不再分发任何字体文件，因此没有第三方字体许可
需要随仓库传递。本仓库的版式与代码可随交付物一并使用。
