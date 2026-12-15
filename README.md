# 李大霄投资研读助手

**简体中文** · [English](README.en.md)

用 Agent 按页研读《李大霄投资战略》（第三版）。从投资问题出发，检索相关章节、核对扫描页，再用可检验的条件审视书中的观点。

## 功能

| 任务 | 可以做什么 |
| --- | --- |
| 查书和做笔记 | 检索 259 个扫描页，定位章节，按实际印刷页码引用 |
| 审查投资观点 | 区分作者主张、书中历史事实陈述、外部核验事实和分析推断 |
| 复核历史预测 | 记录原始出处、标的、期限和判定标准，再与历史数据对照 |
| 检查当下适用性 | 提取书中原则，并用有日期的一手资料检验支持与反对证据 |
| 测算与复盘 | 测算杠杆、回撤和换手成本，在仓库外追加个人决策日志 |

## 每日直播与安装

可直接问「整理李大霄最新直播，标出关键段落」「近七天对港股的观点变了吗」「把直播观点和书里的原则对照」。日报按需运行，未配置后台定时推送。

**[下载新版安装包](https://github.com/Fzufixer/lidaxiao-investment-lab/raw/refs/heads/main/lidaxiao-investment-lab.zip)**，解压后即可使用，无需构建。

已内置[大霄老师直播文字稿](https://qunyou.app.workbuddy.host/column.html?v=20261213214238&sharecode=Y5KPXFEVRP)，无需填写链接。可直接在仓库或解压后的目录运行，需 Python 3.9+ 和网络访问权限。可选用环境变量 `LIDAXIAO_COLUMN_URL` 或 `~/.config/lidaxiao-investment-lab/column.url` 覆盖默认链接。

```bash
python scripts/live.py --latest --days 7 --list
python scripts/live.py --latest
python scripts/live.py --date 2026-12-14
```

脚本获取结构化文字稿，由 Agent 按[直播研读规则](references/live.md)整理。群友稿件可能有误，列表快照可能滞后。仅有目录摘要时会明确标识。

## 快速开始

解压新版安装包后，在 Codex 的仓库会话中打开 [SKILL.md](SKILL.md)，例如输入「按 SKILL.md 查找书中有关降低交易频率的观点，给出印刷页码和适用条件」。

也可以在解压后的目录直接运行以下命令。检索、测算和校验只使用 Python 3 标准库。渲染扫描页需要 PyMuPDF。

```bash
python scripts/book.py search '为什么少交易' --top 6
python scripts/book.py read 15 --context 1
python scripts/book.py verify
python -m pip install PyMuPDF
python scripts/book.py render 15 --out /tmp/lidaxiao-page-015.png
```

默认页码是纸书上的印刷页码。引用前言或导读时加上分组名。按扫描顺序定位时使用 `--page-system pdf`。OCR 用于检索定位，逐字引文、数字和日期以扫描图像为准。

## 安装包内的文件

- [SKILL.md](SKILL.md) 提供 Agent 的工作流和证据规则。
- [scripts/](scripts/) 包含检索、测算、日志与回归测试。
- [references/](references/) 包含书籍导航、流程、计算口径和来源清单。
- `assets/` 包含用于私下研读的扫描副本与逐页 OCR。

查阅安装包内的 `references/calculations-and-journal.md`可获取测算输入示例与日志命令。书内历史观点的适用性取决于当时的标的、时间和证据。扫描件及 OCR 供私下研读，请保留在私有访问范围内。
