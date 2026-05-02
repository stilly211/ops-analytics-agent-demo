from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class AnalysisTask:
    metric: str
    group_by: str | None
    time_grain: str | None
    filters: dict[str, Any]
    chart: str
    top_n: int | None = None


class TaskParser:
    METRIC_SYNONYMS = {
        "销售额": "sales",
        "营收": "sales",
        "收入": "sales",
        "销售": "sales",
        "订单数": "orders",
        "订单量": "orders",
        "订单": "orders",
        "用户数": "users",
        "客户数": "users",
        "用户": "users",
        "退货率": "refund_rate",
        "退款率": "refund_rate",
        "退款": "refund_rate",
    }

    GROUP_SYNONYMS = {
        "渠道": "channel",
        "地区": "region",
        "城市": "city",
        "产品": "product",
        "品类": "category",
        "来源": "source",
    }

    TIME_GRAIN_SYNONYMS = {
        "按天": "day",
        "每天": "day",
        "日": "day",
        "按周": "week",
        "每周": "week",
        "周": "week",
        "按月": "month",
        "每月": "month",
        "月": "month",
    }

    CHART_KEYWORDS = {
        "趋势": "line",
        "折线": "line",
        "line": "line",
        "对比": "bar",
        "柱状": "bar",
        "bar": "bar",
        "占比": "pie",
        "饼图": "pie",
        "pie": "pie",
    }

    def parse(self, prompt: str) -> AnalysisTask:
        text = prompt.strip().lower()
        metric = self._match_metric(prompt)
        group_by = self._match_group(prompt)
        time_grain = self._match_time_grain(prompt)
        chart = self._match_chart(prompt, group_by, time_grain)
        filters = self._match_filters(prompt)
        top_n = self._match_top_n(text)

        return AnalysisTask(
            metric=metric,
            group_by=group_by,
            time_grain=time_grain,
            filters=filters,
            chart=chart,
            top_n=top_n,
        )

    def _match_metric(self, prompt: str) -> str:
        for key, value in self.METRIC_SYNONYMS.items():
            if key in prompt:
                return value
        return "sales"

    def _match_group(self, prompt: str) -> str | None:
        for key, value in self.GROUP_SYNONYMS.items():
            if key in prompt:
                return value
        return None

    def _match_time_grain(self, prompt: str) -> str | None:
        for key, value in self.TIME_GRAIN_SYNONYMS.items():
            if key in prompt:
                return value
        return None

    def _match_chart(self, prompt: str, group_by: str | None, time_grain: str | None) -> str:
        for key, value in self.CHART_KEYWORDS.items():
            if key in prompt.lower():
                return value
        if time_grain:
            return "line"
        if group_by:
            return "bar"
        return "bar"

    def _match_filters(self, prompt: str) -> dict[str, Any]:
        filters: dict[str, Any] = {}

        region_match = re.search(r"华北|华东|华南|华中|西南|西北|东北", prompt)
        if region_match:
            filters["region"] = region_match.group(0)

        channel_match = re.search(r"抖音|淘宝|京东|小红书|微信|app|官网", prompt, re.IGNORECASE)
        if channel_match:
            filters["channel"] = channel_match.group(0)

        date_match = re.search(r"(20\d{2}-\d{1,2}-\d{1,2})\s*(到|至|-)\s*(20\d{2}-\d{1,2}-\d{1,2})", prompt)
        if date_match:
            filters["date_range"] = (date_match.group(1), date_match.group(3))

        return filters

    def _match_top_n(self, text: str) -> int | None:
        match = re.search(r"top\s*(\d+)", text)
        if match:
            return int(match.group(1))
        match = re.search(r"前\s*(\d+)", text)
        if match:
            return int(match.group(1))
        return None


class DataLoader:
    REQUIRED_COLUMNS = [
        "date",
        "channel",
        "region",
        "city",
        "category",
        "product",
        "source",
        "sales",
        "orders",
        "users",
        "refund_amount",
    ]

    def load(self, uploaded_file: Any) -> pd.DataFrame:
        suffix = uploaded_file.name.split(".")[-1].lower()
        bytes_data = uploaded_file.getvalue()
        if suffix == "csv":
            df = pd.read_csv(io.BytesIO(bytes_data))
        elif suffix in {"xlsx", "xls"}:
            df = pd.read_excel(io.BytesIO(bytes_data))
        else:
            raise ValueError("Only CSV and Excel files are supported.")

        missing = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")

        df = df.copy()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        numeric_columns = ["sales", "orders", "users", "refund_amount"]
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        df["refund_rate"] = (df["refund_amount"] / df["sales"].replace(0, pd.NA)).fillna(0)
        df = df.dropna(subset=["date"])
        return df


class AnalysisEngine:
    METRIC_LABELS = {
        "sales": "Sales",
        "orders": "Orders",
        "users": "Users",
        "refund_rate": "Refund Rate",
    }

    def run(self, df: pd.DataFrame, task: AnalysisTask) -> dict[str, Any]:
        filtered = self._apply_filters(df, task.filters)
        if filtered.empty:
            raise ValueError("No data remained after filtering. Please adjust the query.")

        summary = self._build_summary(filtered)
        result_df = self._aggregate(filtered, task)
        insights = self._generate_insights(result_df, task, summary)
        anomalies = self._detect_anomalies(filtered, task)
        return {
            "filtered_df": filtered,
            "result_df": result_df,
            "summary": summary,
            "insights": insights,
            "anomalies": anomalies,
        }

    def _apply_filters(self, df: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
        data = df.copy()
        if "region" in filters:
            data = data[data["region"] == filters["region"]]
        if "channel" in filters:
            data = data[data["channel"].astype(str).str.lower() == str(filters["channel"]).lower()]
        if "date_range" in filters:
            start, end = filters["date_range"]
            data = data[(data["date"] >= pd.to_datetime(start)) & (data["date"] <= pd.to_datetime(end))]
        return data

    def _build_summary(self, df: pd.DataFrame) -> dict[str, Any]:
        total_sales = float(df["sales"].sum())
        total_orders = int(df["orders"].sum())
        total_users = int(df["users"].sum())
        refund_rate = float((df["refund_amount"].sum() / total_sales) if total_sales else 0)
        arpu = float(total_sales / total_users) if total_users else 0
        return {
            "total_sales": total_sales,
            "total_orders": total_orders,
            "total_users": total_users,
            "refund_rate": refund_rate,
            "arpu": arpu,
        }

    def _aggregate(self, df: pd.DataFrame, task: AnalysisTask) -> pd.DataFrame:
        data = df.copy()
        group_fields: list[str] = []

        if task.time_grain:
            if task.time_grain == "day":
                data["time_bucket"] = data["date"].dt.strftime("%Y-%m-%d")
            elif task.time_grain == "week":
                data["time_bucket"] = data["date"].dt.to_period("W").astype(str)
            elif task.time_grain == "month":
                data["time_bucket"] = data["date"].dt.strftime("%Y-%m")
            group_fields.append("time_bucket")

        if task.group_by:
            group_fields.append(task.group_by)

        if not group_fields:
            value = self._calculate_metric(df, task.metric)
            return pd.DataFrame({"label": [self.METRIC_LABELS[task.metric]], "value": [value]})

        grouped = data.groupby(group_fields, dropna=False)

        if task.metric == "refund_rate":
            result = grouped[["sales", "refund_amount"]].sum().reset_index()
            result[task.metric] = (result["refund_amount"] / result["sales"].replace(0, pd.NA)).fillna(0)
            result = result[group_fields + [task.metric]]
        else:
            result = grouped[task.metric].sum().reset_index()

        if task.top_n and task.group_by and not task.time_grain:
            result = result.sort_values(task.metric, ascending=False).head(task.top_n)

        return result

    def _calculate_metric(self, df: pd.DataFrame, metric: str) -> float:
        if metric == "refund_rate":
            sales = float(df["sales"].sum())
            return float(df["refund_amount"].sum() / sales) if sales else 0
        return float(df[metric].sum())

    def _generate_insights(self, result_df: pd.DataFrame, task: AnalysisTask, summary: dict[str, Any]) -> list[str]:
        insights: list[str] = []
        metric_label = self.METRIC_LABELS[task.metric]

        insights.append(
            f"Overall {metric_label} analysis completed: sales {summary['total_sales']:.0f}, orders {summary['total_orders']}, users {summary['total_users']}."
        )
        insights.append(f"Overall refund rate is {summary['refund_rate']:.2%}, with ARPU at {summary['arpu']:.2f}.")

        if task.group_by and task.metric in result_df.columns and not result_df.empty:
            top_row = result_df.sort_values(task.metric, ascending=False).iloc[0]
            insights.append(
                f"Best-performing {task.group_by} is {top_row[task.group_by]}, reaching {top_row[task.metric]:.2f} {metric_label}."
            )

        if task.time_grain and task.metric in result_df.columns and len(result_df) >= 2:
            sorted_df = result_df.sort_values("time_bucket")
            first_value = float(sorted_df.iloc[0][task.metric])
            last_value = float(sorted_df.iloc[-1][task.metric])
            if first_value != 0:
                change = (last_value - first_value) / abs(first_value)
                insights.append(f"From the first to the last period, {metric_label} changed by {change:.2%}.")

        return insights

    def _detect_anomalies(self, df: pd.DataFrame, task: AnalysisTask) -> list[str]:
        if task.metric == "refund_rate":
            series = df.groupby(df["date"].dt.strftime("%Y-%m-%d")).apply(
                lambda x: x["refund_amount"].sum() / x["sales"].sum() if x["sales"].sum() else 0
            )
        else:
            series = df.groupby(df["date"].dt.strftime("%Y-%m-%d"))[task.metric].sum()

        if len(series) < 3:
            return ["Too few data points for anomaly detection."]

        mean = series.mean()
        std = series.std()
        if pd.isna(std) or std == 0:
            return ["No significant anomalies detected due to low variance."]

        abnormal = series[(series - mean).abs() > 2 * std]
        if abnormal.empty:
            return ["No significant anomalies detected."]

        messages = []
        for idx, value in abnormal.items():
            messages.append(f"Anomaly detected on {idx}, with a value of {value:.2f}.")
        return messages
