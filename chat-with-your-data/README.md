# 💬 Chat with Your Data

Ask questions about a CSV in plain English. An LLM writes the SQL, the app runs it safely, and you get a table, an auto-chart and a plain-English answer.

## How it works

```
Question → LLM (schema + question) → SQL → Safety check → SQLite → Table + Chart + Summary
```

## Setup

```bash
pip install -r requirements.txt
python make_sample_data.py          # creates sample_sales.csv
export ANTHROPIC_API_KEY="your_key" # Windows: set ANTHROPIC_API_KEY=your_key
streamlit run app.py
```

## Features

- Upload any CSV (or use the sample superstore data)
- Natural language → SQL (Claude)
- Safety: SELECT-only, single statement, forbidden-keyword block, read-only DB
- Auto chart (bar / line / pie) based on result shape
- Plain-English answer summary
- Query history

## Example questions

- Top 5 cities by total sales
- Monthly profit trend
- Which category has the highest average profit?

## Tech stack

Python · SQLite · Streamlit · Plotly · Pandas · Anthropic API

## Viva cheat sheet

- **Why SQL and not let the LLM answer directly?** SQL is exact and verifiable; LLMs can make arithmetic mistakes on raw data.
- **What if the SQL is wrong?** Errors are caught, the SQL is shown for verification, and the user can rephrase.
- **How is it kept safe?** SELECT-only check, no `;`, forbidden keywords blocked, and SQLite `query_only` mode.
- **Why send only the schema?** Privacy and token cost; the full data never leaves your machine, only column names and 3 sample rows.

## Future scope

Multi-table joins, voice input, follow-up questions with memory, role-based access, deployment on Streamlit Cloud.
