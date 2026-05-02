# Operations Analytics Agent

A lightweight Streamlit app that turns natural-language business questions into operational analysis.

## Features

- Upload `CSV` or `Excel` datasets
- Ask analysis questions in natural language
- Parse metrics, grouping dimensions, time grains, Top N, and simple filters
- Render KPI cards, charts, insight summaries, and anomaly detection results
- Includes built-in demo data for quick testing

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL shown in the terminal.

## Required Dataset Columns

Your uploaded file must include the following columns:

- `date`
- `channel`
- `region`
- `city`
- `category`
- `product`
- `source`
- `sales`
- `orders`
- `users`
- `refund_amount`

## Example Prompts

- `Compare sales by channel over the last month`
- `Show weekly order trend for East China`
- `Analyze top 5 products by sales in Douyin`
- `Show refund rate share by region`
- `Analyze user trend from 2026-02-01 to 2026-03-15`

## Notes

This project currently uses a rule-based parser rather than an external LLM API, which makes it easy to run locally and publish to GitHub without secrets.
