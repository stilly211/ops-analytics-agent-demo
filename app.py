from __future__ import annotations

import random
from datetime import date, timedelta

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from agent_core import AnalysisEngine, DataLoader, TaskParser

st.set_page_config(page_title="Operations Analytics Agent", page_icon="馃搳", layout="wide")


@st.cache_data
def build_demo_data() -> pd.DataFrame:
    random.seed(42)
    channels = ["Douyin", "Taobao", "JD", "Xiaohongshu", "WeChat"]
    regions = ["East China", "North China", "South China", "Central China", "Southwest"]
    cities = {
        "East China": ["Shanghai", "Hangzhou", "Nanjing"],
        "North China": ["Beijing", "Tianjin", "Jinan"],
        "South China": ["Shenzhen", "Guangzhou", "Xiamen"],
        "Central China": ["Wuhan", "Changsha", "Zhengzhou"],
        "Southwest": ["Chengdu", "Chongqing", "Kunming"],
    }
    categories = ["Beauty", "Snacks", "Home", "Apparel"]
    products = {
        "Beauty": ["Serum", "Sunscreen", "Lipstick"],
        "Snacks": ["Nut Gift Box", "Dark Chocolate", "Chips"],
        "Home": ["Diffuser", "Thermos", "Storage Box"],
        "Apparel": ["T-Shirt", "Joggers", "Jacket"],
    }
    sources = ["Organic", "Influencer", "Paid Ads", "Campaign Page", "Private Traffic"]

    rows = []
    start = date(2026, 1, 1)
    for i in range(120):
        current = start + timedelta(days=i)
        for _ in range(18):
            region = random.choice(regions)
            category = random.choice(categories)
            orders = random.randint(20, 250)
            users = max(orders - random.randint(0, 30), 10)
            unit_price = random.randint(35, 220)
            sales = orders * unit_price * random.uniform(0.85, 1.2)
            refund_amount = sales * random.uniform(0.01, 0.12)
            rows.append(
                {
                    "date": current,
                    "channel": random.choice(channels),
                    "region": region,
                    "city": random.choice(cities[region]),
                    "category": category,
                    "product": random.choice(products[category]),
                    "source": random.choice(sources),
                    "sales": round(sales, 2),
                    "orders": orders,
                    "users": users,
                    "refund_amount": round(refund_amount, 2),
                }
            )

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df["refund_rate"] = (df["refund_amount"] / df["sales"].replace(0, pd.NA)).fillna(0)
    return df


parser = TaskParser()
engine = AnalysisEngine()
loader = DataLoader()


def render_metric_cards(summary: dict[str, float]) -> None:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Sales", f"{summary['total_sales']:,.0f}")
    c2.metric("Total Orders", f"{summary['total_orders']:,}")
    c3.metric("Total Users", f"{summary['total_users']:,}")
    c4.metric("Refund Rate", f"{summary['refund_rate']:.2%}")
    c5.metric("ARPU", f"{summary['arpu']:.2f}")


def render_chart(result_df: pd.DataFrame, task) -> None:
    st.subheader("Chart")
    fig, ax = plt.subplots(figsize=(10, 4.5))

    metric_col = task.metric if task.metric in result_df.columns else "value"

    if task.time_grain and metric_col in result_df.columns:
        x = result_df["time_bucket"].astype(str)
        y = result_df[metric_col]
        ax.plot(range(len(x)), y, marker="o", linewidth=2)
        ax.set_xticks(range(len(x)))
        ax.set_xticklabels(x, rotation=45, ha="right")
        ax.set_title("Trend Analysis")
        ax.set_ylabel(metric_col)
        ax.grid(alpha=0.3)
    elif task.chart == "pie" and task.group_by and metric_col in result_df.columns:
        ax.pie(result_df[metric_col], labels=result_df[task.group_by].astype(str), autopct="%.1f%%", startangle=90)
        ax.set_title("Share Analysis")
    elif task.group_by and metric_col in result_df.columns:
        labels = result_df[task.group_by].astype(str)
        ax.bar(range(len(labels)), result_df[metric_col])
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha="right")
        ax.set_title("Group Comparison")
        ax.grid(axis="y", alpha=0.3)
    else:
        ax.bar(result_df["label"], result_df["value"])
        ax.set_title("Summary Result")
        ax.grid(axis="y", alpha=0.3)

    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def render_result(result: dict, task) -> None:
    render_metric_cards(result["summary"])

    left, right = st.columns([1.35, 1])
    with left:
        render_chart(result["result_df"], task)
        st.subheader("Detailed Result")
        st.dataframe(result["result_df"], use_container_width=True)

    with right:
        st.subheader("Insights")
        for item in result["insights"]:
            st.write(f"- {item}")

        st.subheader("Anomaly Detection")
        for item in result["anomalies"]:
            st.write(f"- {item}")

        st.subheader("Parsed Task")
        st.json(
            {
                "metric": task.metric,
                "group_by": task.group_by,
                "time_grain": task.time_grain,
                "filters": task.filters,
                "chart": task.chart,
                "top_n": task.top_n,
            }
        )


def render_sidebar() -> tuple[pd.DataFrame, str]:
    with st.sidebar:
        st.title("Operations Analytics Agent")
        st.caption("Upload a dataset and ask analytics questions in natural language.")

        st.markdown("### 1. Choose data")
        mode = st.radio("Data source", ["Demo data", "Upload file"], horizontal=True)
        if mode == "Demo data":
            df = build_demo_data()
            st.success("Built-in demo data loaded")
        else:
            uploaded_file = st.file_uploader("Upload CSV / Excel", type=["csv", "xlsx", "xls"])
            if uploaded_file is None:
                st.info("Please upload a file first, or switch to demo data.")
                st.stop()
            try:
                df = loader.load(uploaded_file)
                st.success("Data loaded successfully")
            except Exception as exc:
                st.error(f"Failed to load data: {exc}")
                st.stop()

        st.markdown("### 2. Sample prompts")
        samples = [
            "Compare sales by channel over the last month",
            "Show weekly order trend for East China",
            "Analyze top 5 products by sales in Douyin",
            "Show refund rate share by region",
            "Analyze user trend from 2026-02-01 to 2026-03-15",
        ]
        for sample in samples:
            st.caption(f"- {sample}")

        st.markdown("### 3. Data preview")
        st.write(f"Rows: {len(df):,}")
        st.write(f"Date range: {df['date'].min().date()} ~ {df['date'].max().date()}")
        st.dataframe(df.head(8), use_container_width=True)

    default_prompt = "Compare sales by channel over the last month"
    return df, default_prompt


def main() -> None:
    df, default_prompt = render_sidebar()

    st.title("Operations Analytics Agent Demo")
    st.write(
        "This app supports natural-language analysis, grouped aggregation, trend detection, anomaly detection, and chart rendering."
    )

    prompt = st.text_area(
        "Enter your analysis request",
        value=default_prompt,
        height=100,
        placeholder="Example: analyze the sales trend for Douyin from 2026-02-01 to 2026-03-01",
    )

    c1, c2 = st.columns([0.2, 0.8])
    run_clicked = c1.button("Run Analysis", type="primary", use_container_width=True)
    c2.caption("Supports metric, grouping, time grain, TopN, and basic filter recognition.")

    if run_clicked:
        try:
            task = parser.parse(prompt)
            result = engine.run(df, task)
            render_result(result, task)
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")

    with st.expander("Required columns"):
        st.write(
            "Uploaded files must include: date, channel, region, city, category, product, source, sales, orders, users, refund_amount"
        )


if __name__ == "__main__":
    main()
