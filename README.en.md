# Li Daxiao Investment Study Assistant

[简体中文](README.md) · **English**

Use an agent to study the third edition of Li Daxiao’s *Investment Strategy* (《李大霄投资战略》), page by page. Start with an investment question, find the relevant sections, check the scanned pages, and evaluate the book’s claims against testable conditions.

## Features

| Task | What you can do |
| --- | --- |
| Look up passages and take notes | Search 259 scanned pages, find relevant sections, and cite the printed page numbers |
| Review investment claims | Distinguish the author’s views, historical claims in the book, externally verified facts, and analytical inferences |
| Review historical predictions | Record each prediction’s source, asset, time horizon, and evaluation criteria before comparing it with historical data |
| Assess relevance today | Extract principles from the book and weigh supporting and opposing evidence using dated primary sources |
| Model scenarios and review decisions | Estimate leverage, drawdowns, and turnover costs, and keep an append-only personal decision journal outside the repository |

## Daily livestream notes

The [WorkBuddy column](https://qunyou.app.workbuddy.host/column.html?v=20261213214238&sharecode=Y5KPXFEVRP) is included. No configuration is required. Optionally override it with LIDAXIAO_COLUMN_URL. Run `python scripts/live.py --latest` for the most recent published transcripts or omit the flag for today in Shanghai. Use `--days 7 --list` for the weekly index. Python 3.9+ with no extra dependencies. The agent summarizes community transcripts on demand using [these rules](references/live.md). Index-only results cannot support a full recap. Keep personal overrides and full transcripts private.

## Quick start

[Download the ready-to-use ZIP](https://github.com/Fzufixer/lidaxiao-investment-lab/raw/refs/heads/main/lidaxiao-investment-lab.zip) and extract it. In the extracted folder, open [SKILL.md](SKILL.md) in a Codex session for the repository. For example, ask “Follow SKILL.md to find the book’s advice on trading less often. Cite the printed pages and explain when the advice applies.”

You can also run the following commands from the extracted folder. Search, calculations, and integrity checks use the Python 3 standard library. Rendering scanned pages requires PyMuPDF.

```bash
python scripts/book.py search '为什么少交易' --top 6
python scripts/book.py read 15 --context 1
python scripts/book.py verify
python -m pip install PyMuPDF
python scripts/book.py render 15 --out /tmp/lidaxiao-page-015.png
```

Commands use printed page numbers by default. Include the section name when citing front matter. Use `--page-system pdf` to locate pages by PDF order. OCR helps locate passages. Check the scanned image for exact quotes, figures, and dates.

## Repository files

- [SKILL.md](SKILL.md) defines the agent workflow and evidence rules.
- [scripts/](scripts/) contains search, calculation, journaling, and regression test tools.
- [references/](references/) contains the book map, workflows, calculation assumptions, and source manifest.
- `assets/` contains the scanned copy and page-level OCR for private study.

See the `references/calculations-and-journal.md` inside the ZIP for example inputs and commands. The relevance of a historical view depends on the asset, time period, and evidence. Keep the scan and OCR within private access.
