# Indian Equity Statistical Arbitrage Lab

### An Empirical Study of Cointegration-Driven Pairs Trading Strategies Across NSE Equities

**Independent Quantitative Research Project | December 2026**

---

## Overview

The Indian Equity Statistical Arbitrage Lab is a Python-based quantitative research and backtesting platform developed to investigate whether cointegration-driven pairs trading strategies generate persistent opportunities in Indian equity markets.

The project combines econometric modelling, historical NSE market data, statistical screening, corporate-action review and rolling walk-forward evaluation within an integrated research application.

The central research question:

**Do statistically identified relationships between Indian equities translate into reliable, transaction-cost-adjusted trading opportunities out of sample?**

The final study found insufficient evidence of a persistent trading edge under the predefined methodology.

## Research Highlights

| Metric | Result |
|---|---:|
| Pair tests conducted | 3,834 |
| Qualifying pair selections | 16 |
| Theoretical trades executed | 44 |
| Walk-forward test windows | 8 |
| Profitable test windows | 1 |
| Trading cost scenarios | 10 and 20 bps per leg per side |

The results highlight the difference between statistical relationships identified in historical data and relationships that remain economically exploitable out of sample.

## Platform Architecture

The application is organised into four primary research layers:

**1. Data Infrastructure**
- NSE cash and futures bhavcopy ingestion.
- Historical data parsing and normalisation.
- Parquet-based local data storage.
- Manual market-data import.
- Data retrieval history and validation.

**2. Data Quality & Corporate Actions**
- Detection of daily price movements exceeding 20%.
- Manual review of suspected corporate actions.
- User-confirmed historical price adjustments.
- Identification of missing trading-date intervals.

**3. Quantitative Research Engine**
- Engle-Granger cointegration testing.
- Hedge-ratio estimation using OLS.
- AR(1)-based mean-reversion half-life estimation.
- Z-score-based trading signals.
- Benjamini-Hochberg multiple-testing correction.
- Pair-level backtesting.
- Rolling walk-forward evaluation.

**4. Research Interface**
- Browser-based terminal interface.
- FastAPI backend.
- Interactive Plotly visualisations.
- Pair discovery and analysis.
- Universe-wide research execution.

## Methodology

The research framework follows a sequential statistical screening and evaluation process.

1. **Universe construction:** Identify eligible NSE equities using available historical market data and sector classifications.
2. **Pair screening:** Test within-sector combinations for cointegration using the Engle-Granger two-step procedure.
3. **Multiple-testing correction:** Apply the Benjamini-Hochberg procedure to control the false discovery rate.
4. **Mean-reversion assessment:** Estimate AR(1) dynamics and reject pairs with unsuitable half-lives.
5. **Signal generation:** Calculate spread z-scores using formation-period parameters.
6. **Backtesting:** Apply predefined entry, exit and stop-loss thresholds.
7. **Walk-forward evaluation:** Re-estimate eligible pairs using historical formation windows and test them on subsequent periods.

### Trading Parameters

| Parameter | Setting |
|---|---:|
| Formation window | 252 trading days |
| Test window | 126 trading days |
| Entry threshold | Z-score ±2 |
| Exit threshold | Z-score ±0.5 |
| Stop threshold | Z-score ±4 |
| Half-life eligibility | 2–60 days |
| Transaction costs | 10 and 20 bps per leg per side |

## Empirical Findings

The final universe-wide experiment evaluated 3,834 pair hypotheses across eight testing windows.

Only 16 selections survived the statistical and eligibility filters, producing 44 theoretical trades.

Just one of the eight test windows was profitable at both tested transaction-cost assumptions.

The research therefore rejected the strategy under the predefined acceptance criteria.

This is an empirical research result, not evidence that pairs trading can never work in Indian markets.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend | FastAPI |
| Statistical modelling | Statsmodels |
| Numerical computing | NumPy |
| Data processing | Pandas |
| Storage | Apache Parquet |
| Visualisation | Plotly |
| Frontend | HTML, CSS and JavaScript |
| Data source | NSE historical bhavcopy archives |

## Repository Structure

```text
indian-equity-statistical-arbitrage-lab/
│
├── statlab/
│   ├── __init__.py
│   ├── app.py
│   ├── actions.py
│   ├── data.py
│   ├── research.py
│   ├── study.py
│   └── index.html
│
├── docs/
│   ├── Pairs_Trading_Research_Report.pdf
│   └── universe_study.png
│
├── requirements.txt
├── run.py
├── .gitignore
├── LICENSE
└── README.md
```

## Installation & Execution

**Requirements:** Python 3.10 or later.

Clone the repository:

```bash
git clone https://github.com/devavratpant/indian-equity-statistical-arbitrage-lab.git

cd indian-equity-statistical-arbitrage-lab
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the application:

```bash
python run.py
```

Open the terminal at:

```text
http://127.0.0.1:8000
```

**Market data:** No market datasets are included in this repository. Users must import their own compatible NSE bhavcopy files or use the application's data-fetching functionality. The universe-wide study also requires futures data to determine historical eligibility.

## Limitations & Research Integrity

The platform and empirical study have several limitations:

- Backtests use theoretical cash-price execution rather than executable futures contracts.
- Short selling is idealised and does not incorporate actual borrowing constraints.
- Dividends and smaller corporate actions are not fully adjusted.
- Sector classifications are based on current constituent lists rather than point-in-time historical classifications.
- Some historical corporate-action adjustments require manual confirmation.
- The study has a limited out-of-sample history.
- The implementation has not undergone independent code review.

Advanced features including Kalman-filter hedge-ratio estimation, machine-learning trade filtering and futures execution were considered but not implemented.

The project deliberately retains its negative empirical conclusion rather than tuning parameters retrospectively to manufacture profitability.

## Research Publication

**Do Indian Pairs Trades Hold Up?**

A 19-page research report documenting the hypothesis, econometric methodology, development iterations, data-quality controls, walk-forward results and final findings.

---

## Disclaimer

This repository is an independent quantitative research and paper-trading project. Results are theoretical and do not represent executable investment performance or investment advice.

Market data is not redistributed. Users are responsible for complying with applicable data-provider terms and conditions.
