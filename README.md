# 会员空间平台 · 2026 会员大会 现场物料

活动现场小物料全套源工程：席位卡、参会胸牌、议程单、16:9 演示模板、指引台卡。
所有 PDF / PPTX 都由本仓库中的 Python 脚本真实生成，仓库内文件即源文件，可直接改数据重跑。

配色（默认主题）：主色 `#1F2A44`、辅色 `#E8DCC8`、强调色 `#E4572E`；
中文黑体使用 Noto Sans SC（思源黑体，SIL Open Font License 1.1，可商用）。

## 环境要求

Python 3.9+ 与 `requirements.txt` 中的四个库即可。**不需要系统安装任何中文字体**：
Noto Sans SC 的两档字重随仓库分发在 `assets/fonts/`（各 7.3 MB，GBK 字符集，
OFL 1.1，许可原文见 `assets/fonts/OFL.txt`），脚本按下面的顺序确定性地取字：

1. 环境变量 `FONT_DIR` 指向的目录（部署时想换字体的显式覆盖，未设置则跳过）；
2. `assets/fonts/NotoSansSC-Regular.ttf` 与 `NotoSansSC-Bold.ttf`（仓库自带，默认就走这一级）；
3. 系统字体目录（Windows / Linux / macOS 常见路径，含 `Source Han Sans` 等替代）；
4. 以上都没有时退回 reportlab 内置 `STSong-Light`，只打印一行 `[warn]` 而不中断构建。

因此全新克隆、无中文字体的容器或 Mac 上也能复现同一套 PDF；`selfcheck.py` 会
断言「用的是仓库自带字体」并实际演练一次「无字体时仍能出图」。

## 快速开始

```bash
python -m pip install -r requirements.txt
python scripts/build_all.py --data data/attendees.csv --theme default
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

## 数据源

| 文件 | 内容 |
| --- | --- |
| `data/attendees.csv` | 30 位虚构参会者，列为 `attendee_id,name,company,role,title,table,seat,checkin_code`；`role` 取 `guest` / `member` / `staff` / `media` |
| `data/agenda.json` | 10 项议程（时间、标题、讲者），议程单按 `--items` 截取前 N 项 |

姓名支持 2–6 字（含 `·` 分隔的少数民族姓名，计字时不计 `·`）。席位卡姓名上限 172 mm、
初始 104 pt，按 0.5 pt 步进自动降字号，直到整行宽度落入版面；胸牌姓名同一套逻辑，上限 36 pt。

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
deck/        16:9 演示模板 .pptx + 导出 PDF（默认主题 / 换色主题各一套）
cards/venue/   席位卡：三角立式，单面 200 x 100 mm，两张一份对折成 200 x 200 mm
cards/badges/  胸牌：90 x 120 mm，含 3 mm 出血版
cards/agenda/  议程单：A5 148 x 210 mm 与长条 100 x 210 mm，3 项 / 10 项各一份
cards/signage/ 指引台卡：A4 四款
scripts/       生成脚本（theme / pdfkit / batch / agenda / signage / deck / build_all / selfcheck / bundle_fonts）
assets/fonts/  随仓库分发的 Noto Sans SC 两档字重 + OFL 许可原文 + 子集说明
data/          参会者 CSV 与议程 JSON
docs/evidence/ AC1–AC4 逐条证据图（PNG）
docs/checks/   生成日志与自检日志
```

## 印刷说明

- 席位卡：200 x 200 mm 上下两半，沿中线虚线对折成三角立式；上半页内容整体旋转 180°，
  折起后两面文字均朝外且正向。带 3 mm 出血版另加裁切线，文件名后缀 `-bleed`。
- 胸牌：90 x 120 mm，顶部 14 mm 角色色带，另配 `-bleed` 版（96 x 126 mm）。
- 色彩：全套装帧为 CMYK 友好色，正式付印前请按纸样微调；橙色 `#E4572E` 建议以 Pantone 165 C 近似。

## 数据均属虚构

姓名、企业、席位、签到码全部为示例数据，`company` 字段统一带「示例」字样，仅用于版面演示。

## 许可

字体 Noto Sans SC 依 SIL OFL 1.1 使用并随仓库分发，许可原文在 `assets/fonts/OFL.txt`；
字重的重新生成方式见 `assets/fonts/README.md` 与 `scripts/bundle_fonts.py`。
本仓库的版式与代码可随交付物一并使用。