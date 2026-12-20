<h1 align="center">
    <img src="docs/images/logo-white.png" width="420" alt="FinanList">
</h1>

<p align="center">
  <strong>Personal finance, made simple. </strong><br>
  A desktop app for tracking income, expenses, savings and investments, built with Python and PySide6.<br>
  Fully local: your data stays on your computer.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-2E6B4E">
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6-2E6B4E">
  <img alt="Languages" src="https://img.shields.io/badge/languages-EN%20%7C%20PL-2E6B4E">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-2E6B4E">
</p>

<p align="center">
  <img src="docs/images/dashboard.png" width="860" alt="FinanList dashboard">
</p>

---

## Why FinanList

FinanList keeps your money in one place: what came in, what went out and what's coming next.

- **Fully local.** No accounts, no cloud, no API. Everything is stored and calculated on your machine.
- **Built for real life.** Several people can share one computer, each with their own profiles, wallets and categories, in any currency.
- **Analyse how your monefy flows** History and trends analysis help you determine how and where you money goes month by month.
- **Forecast your account balance.** Recurring payments and a balance forecast show where you'll be in 3, 6 or 12 months.

---

## Features

### Profiles and wallets

- **Wallets** keep money apart (e.g. everyday account, savings), each with its own currency and initial balance. One wallet is *active*, and every screen shows it.
- **Monthly plan** per wallet: planned income and everyday spending, with a *Use* button that fills in your average. It feeds the forecast.

### Transactions

- **One form for everything:** name, merchant, date, amount, category and type: **Expense**, **Income**, **Saving** or **Investment**.
- **Repetition** turns a transaction into a recurring payment (rent, salary, subscriptions).
- **History:** every transaction in the active wallet, with search (by name, merchant or category), multi-select, edit, delete and pages.
- **Import:** a spreadsheet-like importer. Type rows, paste straight from Excel (`Ctrl+V`) or load a template. Invalid cells turn red and explain what's wrong on hover, and rows import only when they're all valid.
- **Export** transactions to a file.

### Recurring payments

- **Upcoming:** every bill, income and transfer that repeats or is planned for future. Overdue dates turn red.
- **Pause** a recurring payment with the *Active* switch, without deleting it.
- **Confirm due payments:** when occurrences come due, tick the ones that happened (adjusting the date or amount if needed), skip the rest, or delete a single occurrence.

### Dashboard

- **Account balance** of the active wallet.
- **This month so far:** income, outgoing and net result.
- **Needs attention:** recurring payments waiting for confirmation.
- **Spending by category** for the current month.
- **Recent operations** and **coming up** (next planned payments).

### Analysis

- **Trends:** monthly cash flow (income vs expense) for any date range, with your savings rate.
- **By category / Inside category:** spending per category, then drill into one to see its subcategories month by month, with the monthly average, min, max and share of each.
- **Forecast:** your projected balance for 3, 6 or 12 months.
  - *Available to spend*, *yet to pay* and *projected month end* for the current month.
  - A **floor** line: the lowest balance you want to keep.
  - Assumptions (income, everyday spending, floor) come from the wallet's monthly plan.

### Categories

- **Main categories and subcategories**, each subcategory with a default transaction type.
- Add, edit and delete categories, and add a subcategory straight from its parent's row.

---

## Screenshots

| Start screen                          | Dashboard                               |
| ------------------------------------- | --------------------------------------- |
| ![Profiles](docs/images/profiles.png) | ![Dashboard](docs/images/dashboard.png) |

| Add transaction                                     | History                             |
| --------------------------------------------------- | ----------------------------------- |
| ![New transaction](docs/images/new-transaction.png) | ![History](docs/images/history.png) |

| Import                                | Upcoming                              |
| ------------------------------------- | ------------------------------------- |
| ![Importer](docs/images/importer.png) | ![Upcoming](docs/images/upcoming.png) |

| Confirm due payments                                    | Categories                                |
| ------------------------------------------------------- | ----------------------------------------- |
| ![Pending recurring](docs/images/pending-recurring.png) | ![Categories](docs/images/categories.png) |

| Analysis: trends                           | Analysis: inside a category                                  |
| ------------------------------------------ | ------------------------------------------------------------ |
| ![Trends](docs/images/analysis-trends.png) | ![Inside category](docs/images/analysis-inside-category.png) |

| Analysis: forecast                             | Wallets                              |
| ---------------------------------------------- | --------------------------------------------- |
| ![Forecast](docs/images/analysis-forecast.png) | ![Wallets](docs/images/wallets.png)|

| Edit wallet and monthly plan                | Settings                              |
| ------------------------------------------- | ------------------------------------- |
| ![Edit wallet](docs/images/edit-wallet.png) | ![Settings](docs/images/settings.png) |

---

## Installation

**Requirements:** Python 3.10 or newer, on Windows, macOS or Linux.

<!-- TODO: confirm the minimum Python version against requirements.txt -->

1. Clone the repository:
   ```bash
   git clone https://github.com/PilgrimMatthias/FinanList.git
   cd FinanList
   ```
2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate
   ```
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Starting the app
   ```bash
   python main.py
   ```
---

## First start-up

- **Create a user** on the start screen. The welcome tour opens on your first sign-in.
- **Set up your categories:** in this *Categories* screen. Adjust them to what you need.
- **Add transactions** with *Add transaction* in the sidebar, or bring in past ones with *History › Import*.
- **Add your regular bills** with *Repetition* so they show up in *Upcoming* and on the dashboard.
- **Check Analysis** to see trends, category breakdowns and your forecast.

---

## Project structure

```text
FinanList/
├── main.py                        
├── requirements.txt
├── app/
│   ├── app.py                     
│   ├── config.py
│   ├── core/                     
│   │   ├── app_state.py           
│   │   ├── app_icon.py            # window and taskbar icon
│   │   ├── constants.py · enums.py · exceptions.py · utils.py
│   │   ├── localization/          # localization manager with language switcher
│   │   ├── theme/                 # design tokens, palette, ThemeManager
│   │   └── widgets/               # reusable widgets
│   │                             
│   ├── database/
│   │   ├── schema.sql             # SQLite schema
│   │   ├── connection.py          # connection manager
│   │   ├── models.py              # database models
│   │   └── repositories/          # database repos
│   │                              
│   └── features/                  
│       ├── auth/                  # auth view: pick/create user
│       ├── dashboard/             # dashboard with summary information
│       ├── transaction/           # add / edit transaction dialog
│       ├── history/               # past operations table
│       ├── importer/              # importer for multiple transactions
│       ├── upcoming/              # recurring payments, due-payment confirmation
│       ├── analysis/              # trends, categories and forecast
│       │   ├── views/             
│       │   └── forecast/          
│       ├── categories/            # main categories and subcategories
│       ├── savings/ · investments/
│       ├── wallets/               # wallets and monthly plan
│       ├── profile/ · settings/
│       ├── help/                  # Help & contact dialog
│       └── welcome/               # welcome tour
├── assets/
│   ├── fonts/                     
│   ├── icons/ · svg/              
│   └── images/
│       ├── app_icon/               
│       └── welcome/en · pl/        
├── docs/images/                  
└── scripts/
    ├── bake_icons.py              # icon generation
    ├── update_translations.py     # refresh .ts / .qm files
    ├── build_nuitka.py            # build the Windows executable
    └── build_inno.iss             # Inno Setup installer script

```

---

## Contact

Questions, ideas or found a bug? [Open an issue](https://github.com/PilgrimMatthias/FinanList/issues)

---

## License

This project is licensed under the MIT License. See the [`LICENSE`](LICENSE) file for details.
