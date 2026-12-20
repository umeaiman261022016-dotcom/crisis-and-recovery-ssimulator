# Combined Financial Crisis & Recovery Simulator (v2)

A web-based financial simulation application built with Python, Flask, and SQLite that unifies **Modules 1, 2, and 3** into a single interactive dashboard. The simulator lets users model economic and business shocks, analyze market behavior, and receive actionable recovery advice.

## Features

* **Unified Dashboard Homepage:** Navigate seamlessly across Modules 1, 2, and 3 from one interface.
* **Crisis Scenario Simulation:** Test how different shocks affect finances, including:
  * **Revenue Shock** — Sudden drop in customer demand due to market slowdowns or new competitors.
  * **Cost Shock (Inflation & Utility Spike)** — Rising electricity, fuel, and supplier costs (+15% expenses).
  * **Debt & Liquidity Shock** — Unexpected loan repayments or penalties added to fixed monthly expenses.
  * **Double-Hit Macro Crisis (Severe Economic Recession)** — Combined downturn with dropping sales (-35%) and rising operating costs (+10%).
* **Market & Advice Engine:** Dedicated modules (`market.py` and `advice.py`) generate market states, risk levels, and structured recovery recommendations.
* **Persistent Storage:** Uses a local SQLite database (`finance.db`) to store simulation data.

## Project Structure

```text
combined_finance_app/
├── app.py          # Main Flask application and routes
├── market.py       # Market simulation logic
├── advice.py       # Recovery advice and risk-level engine
├── finance.db      # SQLite database
├── static/         # CSS, JavaScript, and static assets
└── templates/      # HTML templates
