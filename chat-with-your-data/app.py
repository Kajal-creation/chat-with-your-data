"""
Chat with Your Data  (GenAI + SQL + Streamlit)
Ask questions in plain English -> LLM writes SQL -> run safely -> table + chart + summary.
Run:  streamlit run app.py
"""
import os
import re
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st
import anthropic

MODEL = "claude-sonnet-5-5"
TABLE = "data"
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|truncate)\b",
    re.IGNORECASE,
)

st.set_page_config(page_title="Chat with Your Data", page_icon="💬", layout="wide")
st.title("💬 Chat with Your Data")
st.caption("Ask questions in plain English. The AI writes the SQL, we run it safely.")


# ---------- helpers ----------
def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [re.sub(r"\W+", "_", c.strip()).strip("_").lower() for c in df.columns]
    return df


@st.cache_data
def load_csv(file) -> pd.DataFrame:
    return clean_columns(pd.read_csv(file))


def build_connection(df: pd.DataFrame) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql(TABLE, conn, index=False, if_exists="replace")
    conn.execute("PRAGMA query_only = ON")  # extra safety: database becomes read-only
    return conn


def build_schema(df: pd.DataFrame) -> str:
    cols = ", ".join(f"{c} ({str(t)})" for c, t in df.dtypes.items())
    sample = df.head(3).to_string(index=False)
    return f"Table: {TABLE}\nColumns: {cols}\nSample rows:\n{sample}"


def clean_sql(text: str) -> str:
    text = re.sub(r"```(?:sql)?", "", text, flags=re.IGNORECASE).replace("```", "").strip()
    return text.rstrip(";").strip()


def is_safe(sql: str) -> tuple[bool, str]:
    low = sql.lower().lstrip()
    if not (low.startswith("select") or low.startswith("with")):
        return False, "Only SELECT queries are allowed."
    if ";" in sql:
        return False, "Multiple statements are not allowed."
    if FORBIDDEN.search(sql):
        return False, "Query contains a forbidden keyword."
    return True, ""


def ask_llm(client, prompt: str, max_tokens: int = 400) -> str:
    msg = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


def generate_sql(client, schema: str, question: str) -> str:
    prompt = (
        f"You are a SQLite expert.\n{schema}\n\n"
        "Rules: write ONE read-only SQLite SELECT query using only the table and "
        "columns above. Use aliases for aggregates. Limit to 50 rows unless asked "
        "otherwise. Return ONLY the SQL, no explanation.\n\n"
        f"Question: {question}"
    )
    return clean_sql(ask_llm(client, prompt))


def summarize(client, question: str, df: pd.DataFrame) -> str:
    prompt = (
        f"Question: {question}\nQuery result (first 20 rows):\n{df.head(20).to_string(index=False)}\n\n"
        "Answer the question in 1-2 simple sentences for a non-technical person."
    )
    return ask_llm(client, prompt, max_tokens=150)


def auto_chart(df: pd.DataFrame):
    """Pick a simple chart based on the shape of the result."""
    if df.shape[0] < 2 or df.shape[1] < 2:
        return None
    x, y = df.columns[0], df.columns[1]
    if not pd.api.types.is_numeric_dtype(df[y]):
        return None
    looks_like_date = bool(re.search(r"date|month|year|day|week", x, re.IGNORECASE))
    if looks_like_date:
        return px.line(df, x=x, y=y, markers=True, title=f"{y} by {x}")
    if df.shape[0] <= 8 and not pd.api.types.is_numeric_dtype(df[x]):
        return px.pie(df, names=x, values=y, title=f"{y} by {x}")
    return px.bar(df, x=x, y=y, title=f"{y} by {x}")


# ---------- sidebar ----------
with st.sidebar:
    st.header("⚙️ Setup")
    api_key = st.text_input(
        "Anthropic API key",
        type="password",
        value=os.getenv("ANTHROPIC_API_KEY", ""),
        help="Or set the ANTHROPIC_API_KEY environment variable.",
    )
    uploaded = st.file_uploader("Upload your CSV", type="csv")
    st.caption("No file? The sample superstore data is used.")

if "history" not in st.session_state:
    st.session_state.history = []

# ---------- load data ----------
try:
    df = load_csv(uploaded) if uploaded else load_csv("sample_sales.csv")
except FileNotFoundError:
    st.error("sample_sales.csv not found. Run `python make_sample_data.py` first or upload a CSV.")
    st.stop()

conn = build_connection(df)
schema = build_schema(df)

with st.expander(f"📄 Data preview ({len(df):,} rows)"):
    st.dataframe(df.head(10), use_container_width=True)

# ---------- main: ask ----------
examples = [
    "Top 5 cities by total sales",
    "Monthly profit trend",
    "Which category has the highest average profit?",
]
st.write("**Try:** " + "  |  ".join(f"`{e}`" for e in examples))
question = st.text_input("Ask a question about your data")

if question:
    if not api_key:
        st.warning("Add your API key in the sidebar.")
        st.stop()
    client = anthropic.Anthropic(api_key=api_key)

    try:
        with st.spinner("Writing SQL..."):
            sql = generate_sql(client, schema, question)
        st.subheader("Generated SQL")
        st.code(sql, language="sql")

        ok, reason = is_safe(sql)
        if not ok:
            st.error(f"Blocked: {reason}")
            st.stop()

        result = pd.read_sql(sql, conn)
        if result.empty:
            st.info("The query ran but returned no rows.")
        else:
            with st.spinner("Summarizing..."):
                answer = summarize(client, question, result)
            st.success(answer)

            left, right = st.columns(2)
            with left:
                st.subheader("Result")
                st.dataframe(result, use_container_width=True)
            with right:
                fig = auto_chart(result)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.caption("No chart for this result shape.")

        st.session_state.history.append({"question": question, "sql": sql})

    except pd.errors.DatabaseError as e:
        st.error(f"The generated SQL failed to run: {e}. Try rephrasing your question.")
    except anthropic.APIError as e:
        st.error(f"API error: {e}")

# ---------- history ----------
if st.session_state.history:
    with st.expander("🕘 Query history"):
        for h in reversed(st.session_state.history):
            st.markdown(f"**{h['question']}**")
            st.code(h["sql"], language="sql")
