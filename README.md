# 会员空间平台 · 2026 会员大会 现场物料

活动现场小物料全套源工程：席位卡、参会胸牌、议程单、16:9 演示模板、指引台卡。
所有 PDF / PPTX 都由本仓库中的 Python 脚本真实生成，仓库内文件即源文件，可直接改数据重跑。

配色（默认主题）：主色 `#1F2A44`、辅色 `#E8DCC8`、强调色 `#E4572E`。
排版字体两条路径：默认构建用 reportlab 内置 CID 字体 `STSong-Light`，**不解析任何第三方字体文件**；
高保真黑体走显式 `--font-source=bundled`，读取仓库内 Noto Sans SC（思源黑体，SIL OFL 1.1，可商用），
且读取前必须通过 `SHA256SUMS` 的 fail-closed 校验。

## 环境要求

Python 3.9+ 与 `requirements.txt` 中的 `python-pptx`、`reportlab`、`fonttools` 即可生成全部物料。
`Pillow` 与 `PyMuPDF` 在清单里标为 optional：它们只被 `scripts/render.py` 用来把已生成的 PDF
渲成 PNG 证据图，交付物生成链路（`python-pptx` + `reportlab`）从不 import 它们；
`build_all.py --no-render`（或环境变量 `SKIP_RENDER=1`）会跳过取证渲染，PDF / PPTX 照常产出。

**不需要任何系统安装的中文字体，也不需要 LibreOffice。** 字体来源有三档：

1. `--font-source=builtin`（**默认**）：reportlab 内置 `STSong-Light`，只登记 CID 字体，零外部文件；
2. `--font-source=bundled`：读 `assets/fonts/NotoSansSC-Regular.ttf` 与 `-Bold.ttf`（各 7.3 MB，
   GBK 字符集，OFL 1.1，许可原文见 `assets/fonts/OFL.txt`），读取前先过 `verify_assets.py`；
3. 走到内置级别仍缺字体时，`theme.register_fonts()` 打印一行 `[warn]` 并继续，构建不中断。

`FONT_DIR` 是可选覆盖。仓库里**提交的 PDF 与 PNG 证据**由 `--font-source=bundled` 生成
（满足任务书要求的开源黑体排版）；用默认的 builtin 重建得到的是同一套版式、同一组坐标、
同一组颜色令牌，仅字形不同。`selfcheck.py` 两条路径都断言。

幻灯片 PDF 同样不依赖 LibreOffice：`deck/*.pdf` 由 `scripts/deck_pdf.py` 用 reportlab 直接绘制，
版式坐标与文案常量取的是 `scripts/deck.py` 里同一组定义。装了 LibreOffice 可加
`--pdf-backend=libreoffice` 让 soffice 转一遍 `.pptx` 做交叉校验；没装时脚本打印
`[skip] libreoffice not found; pdf cross-check skipped` 并自动改用 reportlab。

## 克隆后第一步：核验资产

仓库里唯一的二进制资产是 `assets/fonts/` 下两档 Noto Sans SC，克隆后先核验再构建：

```bash
python scripts/verify_assets.py     # ok Regular / ok Bold / ASSETS OK (2 files)，exit 0
# 等价的 POSIX 一行（GNU coreutils），清单三列取第 1、3 列：
awk '!/^#/ {print $1"  "$3}' assets/fonts/SHA256SUMS | sha256sum -c -
```

Windows PowerShell 等价写法：

```powershell
Get-Content assets/fonts/SHA256SUMS | Where-Object {$_ -notmatch '^#' -and $_.Trim()} | ForEach-Object {
  $f = $_ -split 's+'; $h = (Get-FileHash "assets/fonts/$($f[2])" -Algorithm SHA256).Hash.ToLower()
  if ($h -ne $f[0]) { "MISMATCH $($f[2])" } }
```

`SHA256SUMS` 每行是 `<sha256>  <bytes>  <path>`，摘要与字节数两者都要对上；缺文件、改字节、换清单都会失败。
`build_all.py --font-source=bundled` 在画第一笔之前先跑同一套校验，失败即中止（`--skip-asset-verify` 仅供开发）；
`selfcheck.py` 还有一项演练——在临时目录里把清单首行摘要改成 64 个 0，再跑 bundled 构建，断言退出码非 0。
上游 Noto 发布不提供 GPG 签名，因此信任链采用三重口径：上游 `NotoSansSC-VF.ttf` 的 SHA-256 固定、
本地 `SHA256SUMS` 固定产物摘要与字节数、构建期强制校验（fail-closed）。

## 快速开始

```bash
python -m pip install -r requirements.txt
python scripts/verify_assets.py     # 先核验字体资产，失败即停
python scripts/build_all.py --data data/attendees.csv --theme default --font-source bundled
python scripts/crosscheck_deck.py   # PPTX 与 PDF 逐页颜色令牌一致
python scripts/selfcheck.py
```

`build_all.py` 会一次性产出全部物料（PDF、PPTX、PNG 证据图）与生成日志，末行打印 `BUILD OK`；
`selfcheck.py` 做尺寸、页数、版式、批量覆盖、换色、字体来源与跨格式一致性断言，
末行打印 `SELFCHECK OK (N checks)` 且退出码为 0。

只换主色，跑一次换色主题：

```bash
python scripts/build_all.py --data data/attendees.csv --theme alt --font-source bundled
```

两种主题总会一起生成，`--theme` 决定本次以哪一版作为工作稿：
`deck/member-space-platform-default.pptx`（主色 `#1F2A44`）与
`deck/member-space-platform-alt.pptx`（主色 `#7A1F2B`）。

## 交付物与自检

两个入口本身就是仓库内可复核的交付物，不是只在文档里承诺：

| 入口 | 体量 | 跑完的末行 | 产物日志 |
| --- | --- | --- | --- |
| `python scripts/build_all.py --data data/attendees.csv --theme default --font-source bundled` | 18,442 B | `BUILD OK (62 lines logged)` | `docs/checks/build.log`（62 行，3,887 B）、`docs/checks/build.json`（1,825 B，路径均为仓库相对路径）|
| `python scripts/selfcheck.py` | 28,922 B | `SELFCHECK OK (85 checks)`，退出码 0 | `docs/checks/selfcheck.log`（6,198 B）|
| `python scripts/crosscheck_deck.py` | 6,044 B | `DECK SYNC OK (layouts=9, colors_pptx=18, colors_pdf=18, themes=2)` | `docs/checks/deck-sync.log`（177 B）|
| `python scripts/metrics_proof.py` | 5,135 B | `METRICS PROOF OK (names=30, fits=30, themes=2, sha256=7f9737…)`，退出码 0 | `docs/checks/metrics-proof.log`（2,201 B）|

`docs/checks/offline-proof.log`（2,177 B）按 A、B 两条互不依赖的路径分段存逐字输出，每段各自 exit 0。
A 段（默认 builtin）：`build_all.py --data data/attendees.csv --soffice none` → `BUILD OK (63 lines logged)`，
日志里 `FONT SOURCE=builtin (no third-party binary parsed)`，`assets/fonts` 零打开；`selfcheck.py` →
`SELFCHECK OK (85 checks)`，用 `TEXT LAYER=ops` 从绘制指令核 30 个姓名。
B 段（显式 `--font-source bundled`）：`verify_assets.py` → `ASSETS OK (2 files)`；构建 →
`BUILD OK (62 lines logged)`（即提交的 `build.log`）；`selfcheck.py` → 85 checks，从 PDF 文本层逐名比对。
文末另附 `crosscheck_deck.py` → `DECK SYNC OK (…)` 与 `metrics_proof.py` → `METRICS PROOF OK (…)`。
两段都不需要 LibreOffice、不需要系统字体、不需要网络。

`docs/checks/no-render.log`（1,687 B）是一次真实 `--no-render` 构建的完整输出：末行 `BUILD OK`，
随后一行 `# exit=0 png_files=0`，说明跳过 PyMuPDF 取证后 PDF 仍然齐全、只是没有 PNG。
`selfcheck.py` 里也有一条断言在临时目录复跑同一路径（`exit 0, png=0, deck pdf=True`）。

`selfcheck.py` 的 85 项断言分十二组：几何（席位卡两块 200×100 面板、展开 200×200、四边出血 206×206
并与 PDF MediaBox 对照，胸牌 90×120 / 出血 96×126，A5 148×210，长条 100×210，A4 210×297，16:9 13.333×7.5 in）、
版式（两版 PPTX 各自的 9 个 `layout:` 顺序一致）、批量（CSV 30 行、姓名按 Unicode 码点 2–6、纯 6 与
「6 码点含间隔号」两例宽度不越界、7 码点姓名必须被拒、30 张席位卡无越界）、角色（胸牌四类中英文字标签都在）、
议程（3 项与 10 项页的时间槽数量 + `agenda-range-*.pdf` 每页项数恰为 3..10）、主题与字体（封面同点像素两版不等、
bundled 模式取自 `assets/fonts`、builtin 模式不打开任何字体文件且 PDF 不含 Noto 面）、
双后端一致（自检先用 bundled 面重建一套参考件，再从 PDF 文本层逐段覆盖 `.pptx` 文字；builtin 的 CID 面无 ToUnicode，改从 drawString 收集的 `TEXT LAYER=ops` 断言 30/30 姓名与四类标签；`build.log` 记录 PDF 后端与字体来源）、
跨格式颜色一致（`DECK SYNC OK` 且日志两主题 `problems=0`）、
资产完整性（`verify_assets.py` 通过、两档 ttf 的 SHA-256 与字节数同三列清单逐字一致、
`PROVENANCE.md` 记录上游主文件与重建步骤、篡改清单后 bundled 构建必须 fail-closed）、
离线证明（`metrics_proof.py` 两次 sha256 相同、日志记录同一摘要、`--no-render` 构建仍有 PDF 且 PNG 数为 0）。

其余脚本体量：`theme.py` 10,804 B、`deck.py` 18,068 B、`deck_pdf.py` 13,460 B、`batch.py` 11,923 B、
`agenda.py` 8,537 B、`signage.py` 6,826 B、`pdfkit.py` 4,957 B、`verify_assets.py` 3,031 B、
`metrics_proof.py` 5,135 B、`render.py` 2,726 B、`bundle_fonts.py` 2,799 B。

AC3 的换色证据同样由脚本产出，不靠手工截图：`docs/evidence/ac3-deck-nine-layouts-default.png`
（4,497×2,703，561,400 B）、`ac3-deck-nine-layouts-alt.png`（4,497×2,703，558,387 B）、
`ac3-deck-theme-comparison.png`（3,006×8,061，993,965 B，同一版式左右成对，左默认右换色），
逐页原图为 `deck-default-01..09.png` 与 `deck-alt-01..09.png`（110 dpi，1467×825），均由 `deck/*.pdf` 直接渲染。
AC4 除 3 项 / 10 项两份外，还给出参数化全区间 `cards/agenda/agenda-range-a5.pdf` 与
`agenda-range-strip.pdf`（各 8 页，依次 3、4、5、6、7、8、9、10 项）以及证据图
`ac4-agenda-range-3-to-10.png`。

## 资产与安全

仓库里唯一的二进制资产是 `assets/fonts/` 下两档 Noto Sans SC 字体，来源与完整性都可核验：

- `assets/fonts/SHA256SUMS` 每行 `<sha256>  <bytes>  <path>`，另记录上游可变主文件 `NotoSansSC-VF.ttf`
  的 SHA-256（17,773,244 B）、上游发布页（Google Fonts Noto Sans SC 2.04 / notofonts Sans2.004）、
  重建命令与 OFL 1.1 说明。校验方式见上面「克隆后第一步」：`python scripts/verify_assets.py`，
  或 `awk | sha256sum -c` 与 PowerShell `Get-FileHash` 两行等价写法。

  ```text
  ok NotoSansSC-Regular.ttf  7699512 bytes
  ok NotoSansSC-Bold.ttf     7691816 bytes
  ASSETS OK (2 files)
  ```

- `assets/fonts/PROVENANCE.md` 写出实例化与子集化的确切参数（`wght=400/700`、`--unicodes` 取 GBK 码位、
  `--layout-features=*`、`--name-IDs=*`、`--drop-tables+=DSIG`）；同一上游主文件重跑
  `python scripts/bundle_fonts.py --source NotoSansSC-VF.ttf` 得到同样两档产物。
- 字体随仓库分发是**可选**路径：默认构建根本不读它（builtin CID 面），需要高保真黑体时显式
  `--font-source=bundled`，先过 `SHA256SUMS` 才允许进 reportlab。OFL 1.1 允许再分发，
  许可原文在 `assets/fonts/OFL.txt`。
- 完整性是 fail-closed 的：`scripts/verify_assets.py` 读清单逐文件比对摘要与字节数，任何一项不符即 exit 1；
  bundled 构建在画第一笔前调用它，失败就不开始构建（`--skip-asset-verify` 只给开发用）。
- 威胁模型：默认路径不解析任何第三方二进制；bundled 路径里的字体也只经 reportlab 与 fontTools 解析，
  不执行其中数据。生成链路不打开任何 PDF，PyMuPDF（可选）只在取证渲染时读本仓库自己生成的 PDF，
  且只做像素栅格化——不执行其中内嵌的 JavaScript 或动作，仓库里也没有 `eval` / `exec`；
  构建期没有网络下载、没有 shell 调用。`selfcheck.py` 的 `subprocess` 只用于演练字体兜底、builtin 构建、
  篡改清单与 `--no-render` 路径，脚本是文件内硬编码字符串常量、参数列表传参、不使用 `shell=True`，
  唯一外部值是输出路径（`FALLBACK_OUT` 环境变量 / 临时目录）。

## 数据源

| 文件 | 内容 |
| --- | --- |
| `data/attendees.csv` | 30 位虚构参会者，列为 `attendee_id,name,company,role,title,table,seat,checkin_code`；`role` 取 `guest` / `member` / `staff` / `media` |
| `data/agenda.json` | 10 项议程（时间、标题、讲者），议程单按 `--items` 截取前 N 项 |

姓名支持 2–6 字，**按 Unicode 码点原样计数**：不做任何字符豁免、不拿宽度折算长度。
`阿依古丽·艾山` 是 7 个码点，因此不在数据集内，`load_attendees()` 会直接拒绝并报出字数；
6 码点用两个真实样例：纯汉字 `阿布都热合曼`（81.0 pt，宽 486.0 pt = 171.4 mm）与含间隔号的
`艾山·买买提`（6 个码点，81.0 pt，宽 486.0 pt），都在 172 mm 上限内。
席位卡姓名上限 172 mm、初始 104 pt，按 0.5 pt 步进自动降字号，直到整行宽度落入版面；
胸牌姓名同一套逻辑，上限 36 pt。

## 命令行

```bash
# 全部物料（默认 builtin 字体；要仓库黑体加 --font-source bundled）
python scripts/build_all.py --data data/attendees.csv --theme default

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
cards/venue/   席位卡：三角立式，单面 200 x 100 mm，两块面板对折成 200 x 200 mm（四边 3 mm 出血 206 x 206 mm）
cards/badges/  胸牌：90 x 120 mm，含 3 mm 出血版
cards/agenda/  议程单：A5 148 x 210 mm 与长条 100 x 210 mm，3 项 / 10 项各一份 + 3..10 全区间各一份
cards/signage/ 指引台卡：A4 四款
scripts/       生成脚本（theme / pdfkit / batch / agenda / signage / deck / deck_pdf / crosscheck_deck / build_all / selfcheck / metrics_proof / verify_assets / bundle_fonts / render）
assets/fonts/  随仓库分发的 Noto Sans SC 两档字重 + OFL 许可原文 + SHA256SUMS 校验清单 + PROVENANCE 来源说明
data/          参会者 CSV 与议程 JSON
docs/evidence/ AC1–AC4 逐条证据图（PNG）
docs/checks/   生成日志、自检日志、跨格式颜色校验、离线证明与 --no-render 构建日志
```

## 印刷说明

- 席位卡：展开 200 x 200 mm，即两块 200 x 100 mm 面板，沿中线虚线对折成三角立式，只需一条折线；
  背面内容与正面同页印刷、整体旋转 180°（长边翻转），折起后两面文字均朝外且正向；
  四边各 3 mm 出血后印刷页 206 x 206 mm（只要求上下出血时 200 x 206 mm）。带裁切线的版本文件名后缀 `-bleed`。
- 胸牌：90 x 120 mm，顶部 14 mm 角色色带，另配 `-bleed` 版（96 x 126 mm）。
- 色彩：全套装帧为 CMYK 友好色，正式付印前请按纸样微调；橙色 `#E4572E` 建议以 Pantone 165 C 近似。

## 数据均属虚构

姓名、企业、席位、签到码全部为示例数据，`company` 字段统一带「示例」字样，仅用于版面演示。

## 许可

字体 Noto Sans SC 依 SIL OFL 1.1 使用并随仓库分发，许可原文在 `assets/fonts/OFL.txt`；
两档字重的 SHA-256 与字节数见 `assets/fonts/SHA256SUMS`，上游主文件与重建参数见
`assets/fonts/PROVENANCE.md`，重建脚本为 `scripts/bundle_fonts.py`。
本仓库的版式与代码可随交付物一并使用。
