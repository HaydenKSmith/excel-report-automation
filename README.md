# Weekly timesheet consolidation

Lots of operations teams collect weekly timesheets from several sites and paste them together by hand. Each site sends its own workbook, the column names never quite match, and someone still has to fix the dates, check the hours, and rebuild a summary of hours by site, job, and week.

![Before and after: three site timesheets with different layouts, and the consolidated master workbook](docs/images/before-after.png)

## Quick start on Windows

Python 3.10 or later is required ([python.org](https://www.python.org/downloads/)).

Double-click `run.bat` in the repository folder. It creates a virtual environment in `.venv`, installs the requirements, and consolidates the three sample site timesheets.

When it finishes, open `output\master.xlsx`.

The rest of this README describes the project in detail, including manual setup for Windows, Linux and macOS.

This project replaces that weekly copy-paste with one command. It reads every `.xlsx` file in a folder, maps the headers onto a common layout, flags rows that should not go into the totals, and writes a formatted master workbook.

## The problem

A typical weekly drop looks like this:

- **North Depot** uses `Date`, `Job Code`, `Employee`, `Hours`. There is no site column.
- **East Yard** uses `Work Date`, `Job`, `Staff Name`, `Hrs`. Dates are `DD/MM/YYYY`, and some hours are typed as `8,5`.
- **West Hub** uses `DAY`, `JOB_CODE`, `WORKER`, `HOURS WORKED`. Hours include a unit suffix (`8 hrs`), and the sheet has a blank spacer row.

The manual process is slow and easy to get wrong:

1. Open last week's master workbook.
2. Copy each site sheet in, one file at a time.
3. Rename columns so they line up.
4. Retype dates and hours that Excel stored as text.
5. Scan for missing job codes, negative hours, and impossible day totals.
6. Rebuild a pivot of hours by site, job, and week.

If a bad row is pasted into the totals, the weekly numbers are wrong until someone notices.

## The approach

The tool treats each workbook as one site submission and runs the same steps every time:

1. **Scan** the input folder for `.xlsx` files (Excel lock files are ignored).
2. **Normalise** headers using the alias lists in `config.yaml`. Matching ignores case and treats spaces, underscores, and hyphens as the same separator, so `JOB_CODE`, `Job Code`, and `job-code` all become `job_code`.
3. **Parse** dates and hours from the formats that show up in real exports: Excel dates, `YYYY-MM-DD`, `DD/MM/YYYY`, `8.5`, `8,5`, and `8.5 hrs`.
4. **Fill** a missing site name from the filename map (`north_depot_week12.xlsx` → `North Depot`).
5. **Validate** each row. Failures go to an Exceptions sheet with a reason. They are not dropped, and they are not included in the summary.
6. **Write** `Data`, `Summary`, and `Exceptions` sheets with a header row, filters, frozen panes, and number formats.

Blank spacer rows are skipped. Everything else is kept.

### Validation rules

| Rule | What happens |
| --- | --- |
| Missing job code | Exception: hours cannot be attributed to a job |
| Missing site | Exception: the row cannot be placed in the site summary |
| Missing or invalid date | Exception: the row cannot be placed in a week |
| Hours blank or unreadable | Exception: the cell could not be parsed |
| Negative hours | Exception: treated as a sign error or a correction in the wrong column |
| Hours above the configured maximum (default 16) | Exception: one row is one person on one job on one day |

A row can carry more than one reason. The maximum hours value lives in `config.yaml`.

## Before and after

**Before.** Three site files arrive with different layouts. Someone copies them into a master sheet, repairs the columns, and builds the weekly totals by hand.

North Depot (`north_depot_week12.xlsx`):

| Date | Job Code | Employee | Hours | Notes |
| --- | --- | --- | --- | --- |
| 2026-03-16 | JOB-101 | A. Cole | 8 | Yard intake |
| 2026-03-16 | JOB-204 | B. Shah | 7.5 | |
| 2026-03-17 | JOB-101 | A. Cole | 8 | |
| 2026-03-17 | JOB-310 | C. Ng | 6 | Overtime prep |

East Yard (`east_yard_w12.xlsx`):

| Work Date | Job | Staff Name | Hrs | Site |
| --- | --- | --- | --- | --- |
| 16/03/2026 | JOB-101 | D. Ruiz | 8 | East Yard |
| 16/03/2026 | JOB-204 | E. Walsh | 8,5 | East Yard |
| 17/03/2026 | | E. Walsh | 4 | East Yard |
| 17/03/2026 | JOB-310 | D. Ruiz | -2 | East Yard |

West Hub (`west_hub_timesheet.xlsx`):

| DAY | JOB_CODE | WORKER | HOURS WORKED |
| --- | --- | --- | --- |
| 2026-03-16 | JOB-204 | F. Okonkwo | 8 hrs |
| 2026-03-17 | JOB-101 | F. Okonkwo | 18 hrs |
| 2026-03-18 | JOB-310 | G. Patel | 7.5 hrs |
| | | | |
| 2026-03-18 | JOB-204 | G. Patel | 6 hrs |

**After.** Drop the files in a folder and run:

```bash
python -m consolidate sample_data/inbox --out sample_data/example_output/master.xlsx
```

```text
Read 3 workbook(s) from sample_data/inbox
Valid rows: 9
Exception rows: 3
Total hours (valid rows): 67.50
Wrote sample_data/example_output/master.xlsx
```

The master workbook has three sheets.

**Data** — cleaned rows only:

| site | work_date | week | job_code | worker | hours | source_file | source_row |
| --- | --- | --- | --- | --- | --- | --- | --- |
| East Yard | 2026-03-16 | 2026-W12 | JOB-101 | D. Ruiz | 8.00 | east_yard_w12.xlsx | 2 |
| East Yard | 2026-03-16 | 2026-W12 | JOB-204 | E. Walsh | 8.50 | east_yard_w12.xlsx | 3 |
| North Depot | 2026-03-16 | 2026-W12 | JOB-101 | A. Cole | 8.00 | north_depot_week12.xlsx | 2 |
| North Depot | 2026-03-16 | 2026-W12 | JOB-204 | B. Shah | 7.50 | north_depot_week12.xlsx | 3 |
| North Depot | 2026-03-17 | 2026-W12 | JOB-101 | A. Cole | 8.00 | north_depot_week12.xlsx | 4 |
| North Depot | 2026-03-17 | 2026-W12 | JOB-310 | C. Ng | 6.00 | north_depot_week12.xlsx | 5 |
| West Hub | 2026-03-16 | 2026-W12 | JOB-204 | F. Okonkwo | 8.00 | west_hub_timesheet.xlsx | 2 |
| West Hub | 2026-03-18 | 2026-W12 | JOB-310 | G. Patel | 7.50 | west_hub_timesheet.xlsx | 4 |
| West Hub | 2026-03-18 | 2026-W12 | JOB-204 | G. Patel | 6.00 | west_hub_timesheet.xlsx | 6 |

**Summary** — hours by site, job, and ISO week:

| site | job_code | week | hours | entries |
| --- | --- | --- | --- | --- |
| East Yard | JOB-101 | 2026-W12 | 8.00 | 1 |
| East Yard | JOB-204 | 2026-W12 | 8.50 | 1 |
| North Depot | JOB-101 | 2026-W12 | 16.00 | 2 |
| North Depot | JOB-204 | 2026-W12 | 7.50 | 1 |
| North Depot | JOB-310 | 2026-W12 | 6.00 | 1 |
| West Hub | JOB-204 | 2026-W12 | 14.00 | 2 |
| West Hub | JOB-310 | 2026-W12 | 7.50 | 1 |

**Exceptions** — rows held back from the totals, with the source file and row number:

| site | work_date | job_code | worker | hours | source_file | source_row | reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| East Yard | 2026-03-17 | | E. Walsh | 4.00 | east_yard_w12.xlsx | 4 | Missing job code |
| East Yard | 2026-03-17 | JOB-310 | D. Ruiz | -2.00 | east_yard_w12.xlsx | 5 | Negative hours |
| West Hub | 2026-03-17 | JOB-101 | F. Okonkwo | 18.00 | west_hub_timesheet.xlsx | 3 | Excessive hours (over 16) |

A committed copy of this workbook is in `sample_data/example_output/master.xlsx`.

## Project layout

```text
.
├── config.yaml                 # Column aliases, site filename map, hours limit
├── consolidate/                # Python package
│   ├── __main__.py             # python -m consolidate
│   ├── cli.py                  # Command-line arguments and exit codes
│   ├── config.py               # Load config.yaml
│   ├── normalize.py            # Headers, dates, hours, site, ISO week
│   ├── validate.py             # Row checks and the Exceptions split
│   ├── summary.py              # Hours by site, job, and week
│   ├── workbook.py             # Read site files, write the formatted master
│   └── pipeline.py             # Folder scan → normalise → validate → write
├── sample_data/
│   ├── generate.py             # Rebuild the fake site workbooks
│   ├── inbox/                  # Three inconsistent weekly files
│   └── example_output/
│       └── master.xlsx         # Output from the command above
├── tests/                      # pytest coverage for the rules above
├── requirements.txt
├── pyproject.toml
└── .github/workflows/tests.yml
```

## Install

Python 3.10 or later is required.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

From the repository root:

```bash
python -m consolidate sample_data/inbox --out master.xlsx
```

To point at a different folder or config file:

```bash
python -m consolidate ./inbox --out ./output/master_2026-W12.xlsx --config config.yaml
```

| Argument | Meaning |
| --- | --- |
| `input_dir` | Folder of weekly `.xlsx` files, one workbook per site |
| `--out` | Path of the master workbook to write |
| `--config` | Optional YAML file. Defaults to `config.yaml` in the repository root |

The process exits with status `0` on success and `1` if the folder is missing, contains no workbooks, or the config cannot be read.

### Adapting the column map

Edit `config.yaml` when a site uses a new header spelling. Add the new alias under the matching canonical field:

```yaml
column_aliases:
  hours:
    - hours
    - hrs
    - hours worked
    - time booked
```

If a workbook has no site column, add a filename prefix under `filename_sites`.

## Sample data

The workbooks in `sample_data/inbox/` are generated, not taken from a live system. Recreate them with:

```bash
python sample_data/generate.py
```

They include the inconsistencies listed above, plus three rows that should fail validation: a missing job code, negative hours, and an 18-hour day.

## Tests

```bash
pytest -q
```

The suite covers header mapping, date and hours parsing, each validation rule, summary totals, and an end-to-end run that writes all three sheets. GitHub Actions runs the same command on every push and pull request.

## Scheduling

Once the command works by hand, it can run on a weekly timer.

**Linux or macOS (cron).** Every Monday at 08:00:

```cron
0 8 * * 1 cd /path/to/excel-report-automation && .venv/bin/python -m consolidate ./inbox --out ./output/master.xlsx
```

**Windows Task Scheduler.** Create a weekly task whose action is:

```text
Program:   C:\path\to\excel-report-automation\.venv\Scripts\python.exe
Arguments: -m consolidate .\inbox --out .\output\master.xlsx
Start in:  C:\path\to\excel-report-automation
```

Keep the input folder stable, drop the new site files in before the job runs, and review the Exceptions sheet before circulating the summary.

## Related projects

- [vba-to-python-sales-report](https://github.com/HaydenKSmith/vba-to-python-sales-report): Replace a legacy Excel VBA monthly sales report macro with a tested Python script.
- [weekly-email-report](https://github.com/HaydenKSmith/weekly-email-report): Build a weekly operations summary with charts and email it on a schedule.
- [excel-to-sql-pipeline](https://github.com/HaydenKSmith/excel-to-sql-pipeline): Load messy Excel workbooks into a validated SQLite or PostgreSQL database.

## License

MIT. See [LICENSE](LICENSE).
