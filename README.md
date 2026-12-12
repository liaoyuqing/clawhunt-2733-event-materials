# 会员空间平台 · 2026 会员大会 现场物料

活动现场小物料全套源工程：席位卡、参会胸牌、议程单、16:9 演示模板、指引台卡。
所有 PDF / PPTX 都由本仓库中的 Python 脚本真实生成，仓库内文件即源文件，可直接改数据重跑。

配色（默认主题）：主色 `#1F2A44`、辅色 `#E8DCC8`、强调色 `#E4572E`；
中文黑体使用 Noto Sans SC（思源黑体，SIL Open Font License 1.1，可商用）。

## 环境要求

Python 3.9+ 与 `requirements.txt` 中的 `python-pptx`、`reportlab`、`fonttools` 即可生成全部物料。
`Pillow` 与 `PyMuPDF` 在清单里标为 optional：它们只被 `scripts/render.py` 用来把已生成的 PDF
渲成 PNG 证据图，交付物生成链路（`python-pptx` + `reportlab`）从不 import 它们；
`build_all.py --no-render`（或环境变量 `SKIP_RENDER=1`）会跳过取证渲染，PDF / PPTX 照常产出。
**不需要系统安装任何中文字体**：
Noto Sans SC 的两档字重随仓库分发在 `assets/fonts/`（各 7.3 MB，GBK 字符集，
OFL 1.1，许可原文见 `assets/fonts/OFL.txt`），脚本按下面的顺序确定性地取字：

1. 环境变量 `FONT_DIR` 指向的目录（部署时想换字体的显式覆盖，未设置则跳过）；
2. `assets/fonts/NotoSansSC-Regular.ttf` 与 `NotoSansSC-Bold.ttf`（仓库自带，默认就走这一级）；
3. 系统字体目录（Windows / Linux / macOS 常见路径，含 `Source Han Sans` 等替代）；
4. 以上都没有时退回 reportlab 内置 `STSong-Light`，只打印一行 `[warn]` 而不中断构建。

因此全新克隆、无中文字体的容器或 Mac 上也能复现同一套 PDF；`selfcheck.py` 会
断言「用的是仓库自带字体」并实际演练一次「无字体时仍能出图」。

幻灯片 PDF 同样不依赖 LibreOffice：`deck/*.pdf` 由 `scripts/deck_pdf.py` 用 reportlab 直接绘制，
版式坐标与文案常量取的是 `scripts/deck.py` 里同一组定义，所以 `pip install -r requirements.txt`
之后就能出全套 PDF。本机装了 LibreOffice 可以加 `--pdf-backend=libreoffice` 让 soffice 转一遍
`.pptx` 做交叉校验；没装时脚本打印 `[skip] libreoffice not found; pdf cross-check skipped`
并自动改用 reportlab，构建不中断。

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
  $f = $_ -split '\s+'; $h = (Get-FileHash "assets/fonts/$($f[2])" -Algorithm SHA256).Hash.ToLower()
  if ($h -ne $f[0]) { "MISMATCH $($f[2])" } }
```

`SHA256SUMS` 每行是 `<sha256>  <bytes>  <path>`，摘要与字节数两者都要对上；缺文件、改字节、换清单都会失败。
这不是文档承诺：`build_all.py` 在画第一笔之前先跑同一套校验，失败即中止（`--skip-asset-verify` 仅供开发）；
`selfcheck.py` 还有一项演练——在临时目录里把清单首行摘要改成 64 个 0，再跑 `build_all.py`，断言退出码非 0。
上游 Noto 发布不提供 GPG 签名，因此信任链采用三重口径：上游 `NotoSansSC-VF.ttf` 的 SHA-256 固定、
本地 `SHA256SUMS` 固定产物摘要与字节数、构建期强制校验（fail-closed）。
## 快速开始

```bash
python -m pip install -r requirements.txt
python scripts/verify_assets.py     # 先核验字体资产，失败即停
python scripts/build_all.py --data data/attendees.csv --theme default
python scripts/metrics_proof.py     # 离线复算字号与主题摘要（可跳过）
python scripts/selfcheck.py
```

`build_all.py` 会一次性产出全部物料（PDF、PPTX、PNG 证据图）与生成日志，
末行打印 `BUILD OK`；`selfcheck.py` 做尺寸、页数、版式、批量覆盖与换色断言，
末行打印 `SELFCHECK OK (N checks)` 且退出码为 0。

只换主色，跑一次换色主题：

```bash
python scripts/build_all.py --data data/attendees.csv --theme alt
```

两种主题总会一起生成，`--theme` 决定本次以哪一版作为工作稿：
`deck/member-space-platform-default.pptx`（主色 `#1F2A44`）与
`deck/member-space-platform-alt.pptx`（主色 `#7A1F2B`）。

可选的 LibreOffice 交叉校验（不需要也能跑完）：

```bash
python scripts/build_all.py --data data/attendees.csv --theme default --pdf-backend=libreoffice
```

## 交付物与自检

两个入口本身就是仓库内可复核的交付物，不是只在文档里承诺：

| 入口 | 体量 | 跑完的末行 | 产物日志 |
| --- | --- | --- | --- |
| `python scripts/build_all.py --data data/attendees.csv --theme default` | 15,980 B | `BUILD OK (60 lines logged)` | `docs/checks/build.log`（60 行，3,763 B）、`docs/checks/build.json`（1,539 B，路径均为仓库相对路径）|
| `python scripts/selfcheck.py` | 21,797 B | `SELFCHECK OK (70 checks)`，退出码 0 | `docs/checks/selfcheck.log`（4,838 B）|
| `python scripts/metrics_proof.py` | 5,135 B | `METRICS PROOF OK (names=30, fits=30, themes=2, sha256=bf6c48d9…)`，退出码 0 | `docs/checks/metrics-proof.log`（2,204 B）|

`docs/checks/offline-proof.log`（1,186 B）把四条自证命令的逐字输出存成一份：`verify_assets.py` → `ASSETS OK (2 files)`、`build_all.py --soffice none` → `BUILD OK (60 lines logged)`、`metrics_proof.py` → `METRICS PROOF OK (…)`、`selfcheck.py` → `SELFCHECK OK (70 checks)`；全部 exit 0，都不需要 LibreOffice、不需要系统字体、不需要网络。

`docs/checks/no-render.log`（1,687 B）是一次真实 `--no-render` 构建的完整输出：末行 `BUILD OK (61 lines logged)`，
随后一行 `# exit=0 png_files=0`，说明跳过 PyMuPDF 取证后 PDF 仍然齐全、只是没有 PNG。
`selfcheck.py` 里也有一条断言在临时目录复跑同一路径（`exit 0, png=0, deck pdf=True`）。

`selfcheck.py` 的 70 项断言分九组：几何（席位卡两块 200×100 面板、展开 200×200、四边出血 206×206 并与 PDF MediaBox 对照，胸牌 90×120 / 出血 96×126，A5 148×210，长条 100×210，A4 210×297，16:9 13.333×7.5 in）、
版式（两版 PPTX 各自的 9 个 `layout:` 顺序一致）、批量（CSV 30 行、2–6 字姓名全覆盖、纯 6 汉字与「6 汉字+间隔号」两例的宽都不越界、30 张席位卡无越界）、
角色（胸牌四类的中英文字标签都在）、议程（3 项与 10 项页的时间槽数量）、主题与字体（封面同点像素两版不等、字体取自 `assets/fonts`、无字体时不抛异常且仍能画出中文）、
双后端一致（两版 deck PDF 文本层逐段覆盖 `.pptx` 文字、`build.log` 记录本次 PDF 后端）、
资产完整性（`verify_assets.py` 通过并打印 `ASSETS OK (2 files)`、两档 ttf 的 SHA-256 与字节数同三列清单逐字一致、`PROVENANCE.md` 记录上游主文件与重建步骤、篡改清单后 `build_all.py` 必须 fail-closed）、
离线证明（`metrics_proof.py` 通过且两次运行 sha256 完全相同、日志里记录同一摘要、`--no-render` 构建仍有 PDF 且 PNG 数为 0）。

其余脚本体量：`verify_assets.py` 3,031 B、`metrics_proof.py` 5,135 B、`deck.py` 18,068 B、`deck_pdf.py` 13,192 B、`batch.py` 10,410 B、`theme.py` 9,554 B、`agenda.py` 7,445 B、`signage.py` 6,826 B、`pdfkit.py` 4,957 B、`render.py` 2,726 B、`bundle_fonts.py` 2,799 B。

AC3 的换色证据同样由脚本产出，不靠手工截图：`docs/evidence/ac3-deck-nine-layouts-default.png`（4,497×2,703，563,515 B）、
`ac3-deck-nine-layouts-alt.png`（4,497×2,703，562,551 B）、`ac3-deck-theme-comparison.png`（3,006×8,061，993,297 B，同一版式左右成对，左默认右换色），
逐页原图为 `deck-default-01..09.png` 与 `deck-alt-01..09.png`（110 dpi，1467×825），均由 `deck/*.pdf` 直接渲染。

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
- 字体随仓库分发是刻意的：客户机器通常没装 Noto Sans SC，依赖系统字体会让字号自适应与行宽在不同
  机器上漂移，内嵌后排版逐字节可复现；OFL 1.1 允许再分发，许可原文在 `assets/fonts/OFL.txt`。
- 完整性是 fail-closed 的：`scripts/verify_assets.py` 读清单逐文件比对摘要与字节数，任何一项不符即 exit 1；
  `build_all.py` 默认先调用它，校验失败就不开始构建（`--skip-asset-verify` 只给开发用）。
- 威胁模型：字体只经 reportlab 与 fontTools 解析，不执行其中数据；生成链路不打开任何 PDF，
  PyMuPDF（可选）只在取证渲染时读本仓库自己生成的 PDF，且只做像素栅格化——不执行其中内嵌的
  JavaScript 或动作（PyMuPDF 打开页面时不运行动作），仓库里也没有 `eval` / `exec`；
  构建期没有网络下载、没有 shell 调用。`selfcheck.py` 的 `subprocess` 只用于演练「字体缺失时退回内置
  `STSong-Light`」与「篡改清单后构建失败」，脚本是文件内硬编码字符串常量、参数列表传参、不使用
  `shell=True`，唯一外部值是输出路径（`FALLBACK_OUT` 环境变量 / 临时目录）。
## 数据源

| 文件 | 内容 |
| --- | --- |
| `data/attendees.csv` | 30 位虚构参会者，列为 `attendee_id,name,company,role,title,table,seat,checkin_code`；`role` 取 `guest` / `member` / `staff` / `media` |
| `data/agenda.json` | 10 项议程（时间、标题、讲者），议程单按 `--items` 截取前 N 项 |

姓名支持 2–6 字。字数按汉字个数计，间隔号 `·` 不计入 2–6 的上限，但排版时按实际字宽参与测量，
因此 `阿依古丽·艾山`（6 汉字 + 1 个间隔号，共 7 个字符）是合规的边界用例，不是 7 字。
数据集里两个 6 字用例都保留：纯 6 汉字 `阿布都热合曼`（81.0 pt，宽 486.0 pt = 171.4 mm）与
`阿依古丽·艾山`（69.5 pt，宽 486.5 pt = 171.6 mm），都在 172 mm 上限内。
席位卡姓名上限 172 mm、初始 104 pt，按 0.5 pt 步进自动降字号，直到整行宽度落入版面；胸牌姓名同一套逻辑，上限 36 pt。

## 命令行

```bash
# 全部物料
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
cards/agenda/  议程单：A5 148 x 210 mm 与长条 100 x 210 mm，3 项 / 10 项各一份
cards/signage/ 指引台卡：A4 四款
scripts/       生成脚本（theme / pdfkit / batch / agenda / signage / deck / deck_pdf / build_all / selfcheck / metrics_proof / verify_assets / bundle_fonts / render）
assets/fonts/  随仓库分发的 Noto Sans SC 两档字重 + OFL 许可原文 + SHA256SUMS 校验清单 + PROVENANCE 来源说明
data/          参会者 CSV 与议程 JSON
docs/evidence/ AC1–AC4 逐条证据图（PNG）
docs/checks/   生成日志、自检日志、离线证明与 --no-render 构建日志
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
