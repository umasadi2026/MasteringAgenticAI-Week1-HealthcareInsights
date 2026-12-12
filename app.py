"""Healthcare CSV Insights Workbench.

Run locally with: streamlit run app.py
Uploaded CSVs are held in the active Streamlit session and are not written to disk.
"""

from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


APP_TITLE = "Healthcare Data Insights"
PALETTE = ["#6475E8", "#9B7AEA", "#54A9E8", "#B8A2F2", "#78C8D8", "#8C9DF4", "#D0B7F7"]
BG = "#F7F8FF"
TEXT = "#26324B"
OPEN_ENDED_DATE = date(2999, 1, 1)

DATE_COLUMNS = {
    "Member": ["Date_of_Birth", "Enrollment_Start_Date", "Enrollment_End_Date"],
    "Claims": ["Service_Date", "Claim_Received_Date", "Claim_Processed_Date"],
}
NUMERIC_COLUMNS = {
    "Member": ["Age"],
    "Claims": [
        "Billed_Amount", "Allowed_Amount", "Deductible_Amount", "Copay_Amount",
        "Coinsurance_Amount", "Member_Responsibility", "Plan_Paid_Amount",
    ],
    "Plans": [
        "Coverage_Year", "Monthly_Premium", "Annual_Deductible",
        "Annual_Out_of_Pocket_Max", "Primary_Care_Copay", "Specialist_Copay",
        "Generic_Drug_Copay", "Coinsurance_Percent",
    ],
}
REQUIRED_COLUMNS = {
    "Member": ["Member_ID", "Age", "Gender", "State", "Plan_ID", "Enrollment_Start_Date", "Enrollment_End_Date", "Employment_Status", "Chronic_Condition"],
    "Claims": ["Claim_ID", "Member_ID", "Plan_ID", "Service_Date", "Claim_Received_Date", "Claim_Processed_Date", "Claim_Type", "Provider_Name", "Claim_Status", "Denial_Reason", "Billed_Amount", "Allowed_Amount", "Deductible_Amount", "Copay_Amount", "Coinsurance_Amount", "Plan_Paid_Amount"],
    "Plans": ["Plan_ID", "Plan_Name", "Plan_Type", "Metal_Level", "Monthly_Premium", "Annual_Deductible", "Annual_Out_of_Pocket_Max", "Primary_Care_Copay", "Specialist_Copay", "Generic_Drug_Copay", "Coinsurance_Percent"],
}


st.set_page_config(page_title=APP_TITLE, page_icon="🩺", layout="wide")


def add_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp { background: #F7F8FF; color: #26324B; }
        [data-testid="stHeader"] { background: rgba(247,248,255,.92); }
        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: .45rem; border-bottom: 1px solid #E3E7FA;
        }
        [data-testid="stTabs"] [data-baseweb="tab"] {
            background: #EEF0FF; color: #53617E; border-radius: 12px 12px 0 0;
            padding: .65rem 1.1rem; border: 1px solid transparent;
        }
        [data-testid="stTabs"] [aria-selected="true"] {
            background: #E4E9FF !important; color: #5146B8 !important;
            border-color: #D6DAFB !important;
        }
        [data-testid="stMetric"] {
            background: linear-gradient(135deg, #FFFFFF, #F0F2FF);
            border: 1px solid #E3E7FA; border-radius: 14px; padding: 14px 16px;
        }
        [data-testid="stMetricLabel"] { color: #596783; }
        [data-testid="stMetricValue"] { color: #34439B; }
        .hero { padding: 1.2rem 1.4rem; border-radius: 18px; margin-bottom: 1rem;
            background: linear-gradient(110deg, #E5EEFF 0%, #F0E9FF 100%);
            border: 1px solid #DEE4FC; }
        .hero h1 { color: #35438D; margin: 0 0 .35rem 0; font-size: 1.8rem; }
        .hero p { color: #58647F; margin: 0; }
        .section-title { color: #45429A; font-weight: 700; font-size: 1.08rem;
            margin: 1.2rem 0 .4rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def normalize_data(dataset: str, raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(c).strip().lstrip("\ufeff") for c in df.columns]
    # Treat the source field Sex as Gender in the app without changing the uploaded file.
    if "Sex" in df.columns and "Gender" not in df.columns:
        df = df.rename(columns={"Sex": "Gender"})
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            df[col] = df[col].replace("", pd.NA)
    for col in DATE_COLUMNS.get(dataset, []):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in NUMERIC_COLUMNS.get(dataset, []):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["Member_ID", "Plan_ID", "Claim_ID"]:
        if col in df.columns:
            df[col] = df[col].astype("string")
    return df


def parse_csv(uploaded_file: Any, dataset: str) -> tuple[pd.DataFrame | None, str | None]:
    if uploaded_file is None:
        return None, None
    filename = str(getattr(uploaded_file, "name", ""))
    if not filename.lower().endswith(".csv"):
        return None, "Please upload a CSV file."
    content = uploaded_file.getvalue()
    if not content:
        return None, "This file is empty."
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            raw = pd.read_csv(BytesIO(content), encoding=encoding, low_memory=False, keep_default_na=False)
            if raw.empty and len(raw.columns) == 0:
                return None, "No columns were found in this CSV."
            return normalize_data(dataset, raw), None
        except Exception as exc:  # show parse feedback in the app instead of terminating the page
            last_error = exc
    return None, f"Could not read this CSV: {last_error}"


def plot_style(fig: go.Figure, height: int = 340) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=16, t=22, b=18),
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(color=TEXT, family="Arial, sans-serif"),
        colorway=PALETTE,
        legend_title_text="",
    )
    fig.update_xaxes(showgrid=False, linecolor="#DCE1F2")
    fig.update_yaxes(gridcolor="#E6E9F5", zerolinecolor="#DCE1F2")
    return fig


def no_data_message(dataset: str) -> None:
    st.info(f"Upload a {dataset} CSV in the **Upload** tab to see this dashboard.")


def missing_columns(df: pd.DataFrame, dataset: str) -> list[str]:
    return [col for col in REQUIRED_COLUMNS[dataset] if col not in df.columns]


def chart_panel(title: str, fig: go.Figure | None, note: str | None = None) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if note:
        st.caption(note)
    if fig is None:
        st.info("This visualization needs columns that are not available in the uploaded file.")
    else:
        st.plotly_chart(plot_style(fig), use_container_width=True, config={"displaylogo": False})


def data_quality_messages(df: pd.DataFrame, dataset: str) -> list[str]:
    messages: list[str] = []
    missing = missing_columns(df, dataset)
    if missing:
        messages.append("Missing expected columns: " + ", ".join(missing))
    id_col = {"Member": "Member_ID", "Claims": "Claim_ID", "Plans": "Plan_ID"}[dataset]
    if id_col in df.columns:
        missing_ids = int(df[id_col].isna().sum())
        if missing_ids:
            messages.append(f"{missing_ids} rows have no {id_col} value.")
        duplicated = int(df[id_col].duplicated(keep=False).sum())
        if duplicated:
            messages.append(f"{duplicated} rows have a repeated {id_col} value.")
    if dataset == "Claims" and {"Claim_Received_Date", "Claim_Processed_Date"}.issubset(df.columns):
        invalid = int((df["Claim_Processed_Date"] < df["Claim_Received_Date"]).fillna(False).sum())
        if invalid:
            messages.append(f"{invalid} claims have a processing date earlier than the received date.")
    if dataset == "Member" and {"Enrollment_Start_Date", "Enrollment_End_Date"}.issubset(df.columns):
        invalid = int((df["Enrollment_End_Date"] < df["Enrollment_Start_Date"]).fillna(False).sum())
        if invalid:
            messages.append(f"{invalid} members have an end date earlier than their start date.")
    if dataset == "Claims" and {"Member_Responsibility", "Deductible_Amount", "Copay_Amount", "Coinsurance_Amount"}.issubset(df.columns):
        expected = df[["Deductible_Amount", "Copay_Amount", "Coinsurance_Amount"]].fillna(0).sum(axis=1)
        actual = df["Member_Responsibility"].fillna(0)
        mismatch = int(((actual - expected).abs() > 0.02).sum())
        if mismatch:
            messages.append(f"{mismatch} claims have Member_Responsibility that differs from deductible + copay + coinsurance by more than $0.02.")
    return messages


def cross_file_messages(members: pd.DataFrame | None, claims: pd.DataFrame | None, plans: pd.DataFrame | None) -> list[str]:
    messages: list[str] = []
    if plans is not None and "Plan_ID" in plans:
        known_plans = set(plans["Plan_ID"].dropna().astype(str))
        for dataset_name, df in [("Member", members), ("Claims", claims)]:
            if df is not None and "Plan_ID" in df:
                unknown = set(df["Plan_ID"].dropna().astype(str)) - known_plans
                if unknown:
                    messages.append(f"{dataset_name} data contains {len(unknown)} Plan_ID value(s) not found in Plans data: {', '.join(sorted(unknown)[:5])}.")
    if members is not None and "Member_ID" in members and claims is not None and "Member_ID" in claims:
        known_members = set(members["Member_ID"].dropna().astype(str))
        unknown_members = set(claims["Member_ID"].dropna().astype(str)) - known_members
        if unknown_members:
            messages.append(f"Claims data contains {len(unknown_members)} Member_ID value(s) not found in Member data: {', '.join(sorted(unknown_members)[:5])}.")
    return messages


def safe_preview(df: pd.DataFrame, dataset: str) -> pd.DataFrame:
    preview = df.head(5).copy()
    sensitive = ["First_Name", "Last_Name", "Date_of_Birth", "Diagnosis_Description", "Chronic_Condition", "City", "Primary_Care_Provider", "Provider_Name"]
    if dataset == "Member":
        for col in sensitive:
            if col in preview.columns:
                preview[col] = "[hidden]"
    for col in ["Member_ID", "Claim_ID"]:
        if col in preview.columns:
            preview[col] = preview[col].astype("string").str.replace(r"(?<=.{3}).", "•", regex=True)
    if dataset == "Claims" and "Diagnosis_Description" in preview.columns:
        preview["Diagnosis_Description"] = "[hidden]"
    return preview


def upload_section(dataset: str, label: str, key: str) -> pd.DataFrame | None:
    uploaded = st.file_uploader(label, type=["csv"], key=key, help="CSV only. Data is used for this session.")
    df, error = parse_csv(uploaded, dataset)
    if error:
        st.error(error)
        st.session_state.pop(f"df_{dataset}", None)
        return None
    if df is None:
        st.session_state.pop(f"df_{dataset}", None)
        return None
    st.session_state[f"df_{dataset}"] = df
    st.success(f"Loaded **{uploaded.name}** · {len(df):,} rows · {len(df.columns):,} columns")
    issues = data_quality_messages(df, dataset)
    if issues:
        for issue in issues:
            st.warning(issue)
    else:
        st.caption("Expected fields are present and no basic date or identifier issue was detected.")
    with st.expander("View redacted preview"):
        st.dataframe(safe_preview(df, dataset), use_container_width=True, hide_index=True)
    return df


def select_filter(label: str, series: pd.Series, key: str) -> str:
    values = sorted(str(v) for v in series.dropna().unique())
    return st.selectbox(label, ["All"] + values, key=key)


def apply_value_filter(df: pd.DataFrame, col: str, selected: str) -> pd.DataFrame:
    if selected == "All" or col not in df.columns:
        return df
    return df[df[col].astype("string") == selected]


def member_dashboard(df: pd.DataFrame | None, plans: pd.DataFrame | None) -> None:
    st.subheader("Member Data")
    if df is None:
        no_data_message("Member")
        return
    if df.empty:
        st.warning("The uploaded Member CSV has no records.")
        return
    if missing_columns(df, "Member"):
        st.warning("Some member questions need columns that are missing. Supported charts are still shown where possible.")

    f1, f2 = st.columns(2)
    with f1:
        state_filter = select_filter("Filter state", df["State"] if "State" in df else pd.Series(dtype=str), "member_state_filter")
    with f2:
        gender_filter = select_filter("Filter gender", df["Gender"] if "Gender" in df else pd.Series(dtype=str), "member_gender_filter")
    view = apply_value_filter(df, "State", state_filter)
    view = apply_value_filter(view, "Gender", gender_filter)

    c1, c2, c3 = st.columns(3)
    c1.metric("Members", f"{view['Member_ID'].nunique():,}" if "Member_ID" in view else f"{len(view):,}")
    c2.metric("Average age", f"{view['Age'].mean():.1f}" if "Age" in view and view["Age"].notna().any() else "—")
    c3.metric("With chronic condition", f"{int(view['Chronic_Condition'].fillna('None').ne('None').sum()):,}" if "Chronic_Condition" in view else "—")

    left, right = st.columns(2)
    with left:
        if "Plan_ID" in view:
            grouped = view.groupby("Plan_ID", dropna=False).size().rename("Members").reset_index()
            if plans is not None and {"Plan_ID", "Plan_Name"}.issubset(plans.columns):
                names = plans[["Plan_ID", "Plan_Name"]].drop_duplicates("Plan_ID")
                grouped = grouped.merge(names, on="Plan_ID", how="left")
                grouped["Plan"] = grouped["Plan_Name"].fillna(grouped["Plan_ID"])
            else:
                grouped["Plan"] = grouped["Plan_ID"]
            chart_panel("1 · Members by health plan", px.pie(grouped, names="Plan", values="Members", hole=.38))
        else:
            chart_panel("1 · Members by health plan", None)
    with right:
        fig = px.histogram(view, x="Age", nbins=10, color_discrete_sequence=[PALETTE[0]]) if "Age" in view else None
        chart_panel("2 · Age distribution", fig, "Uses the Age field supplied in the member file.")

    left, right = st.columns(2)
    with left:
        if "Gender" in view:
            counts = view["Gender"].fillna("Unknown").value_counts().rename_axis("Gender").reset_index(name="Members")
            fig = px.pie(counts, names="Gender", values="Members", hole=.38)
        else:
            fig = None
        chart_panel("3 · Gender distribution", fig)
    with right:
        if "State" in view:
            counts = view["State"].dropna().astype(str).str.upper().value_counts().rename_axis("State").reset_index(name="Members")
            fig = px.choropleth(counts, locations="State", locationmode="USA-states", color="Members", scope="usa", color_continuous_scale=["#DDE4FF", "#766AE8"])
            fig.update_layout(height=340, geo=dict(bgcolor=BG, lakecolor=BG))
        else:
            fig = None
        chart_panel("4 · Members by state", fig, "Aggregated to state level because the file has no geographic coordinates.")

    left, right = st.columns(2)
    with left:
        if "Chronic_Condition" in view:
            normalized = view["Chronic_Condition"].fillna("None").replace("", "None")
            counts = normalized.map(lambda v: "Has condition" if str(v).casefold() != "none" else "No listed condition").value_counts().rename_axis("Status").reset_index(name="Members")
            fig = px.pie(counts, names="Status", values="Members", hole=.38)
        else:
            fig = None
        chart_panel("5 · Members with a listed chronic condition", fig)
    with right:
        if "Chronic_Condition" in view:
            counts = view.loc[view["Chronic_Condition"].fillna("None").astype(str).str.casefold() != "none", "Chronic_Condition"].value_counts().rename_axis("Condition").reset_index(name="Members")
            fig = px.bar(counts.sort_values("Members"), x="Members", y="Condition", orientation="h", color_discrete_sequence=[PALETTE[1]])
        else:
            fig = None
        chart_panel("6 · Most common chronic conditions", fig, "Rows with None or a blank condition are excluded.")

    left, right = st.columns(2)
    with left:
        fig, note = enrollment_figure(view)
        chart_panel("7 · Enrollment by month", fig, note)
    with right:
        if "Employment_Status" in view:
            counts = view["Employment_Status"].fillna("Unknown").value_counts().rename_axis("Status").reset_index(name="Members")
            fig = px.bar(counts, x="Status", y="Members", color_discrete_sequence=[PALETTE[2]])
        else:
            fig = None
        chart_panel("8 · Employment status", fig)

    left, right = st.columns(2)
    with left:
        if {"Age", "Plan_ID"}.issubset(view.columns):
            agg = view.groupby("Plan_ID", dropna=False)["Age"].mean().reset_index(name="Average age")
            if plans is not None and {"Plan_ID", "Plan_Name"}.issubset(plans.columns):
                agg = agg.merge(plans[["Plan_ID", "Plan_Name"]].drop_duplicates("Plan_ID"), on="Plan_ID", how="left")
                agg["Plan"] = agg["Plan_Name"].fillna(agg["Plan_ID"])
            else:
                agg["Plan"] = agg["Plan_ID"]
            fig = px.bar(agg, x="Plan", y="Average age", color_discrete_sequence=[PALETTE[0]])
        else:
            fig = None
        chart_panel("9 · Average age by plan", fig)
    with right:
        if {"Age", "Chronic_Condition"}.issubset(view.columns):
            work = view.copy()
            work["Age group"] = pd.cut(work["Age"], bins=[-1, 17, 29, 39, 49, 59, 150], labels=["Under 18", "18–29", "30–39", "40–49", "50–59", "60+"], include_lowest=True)
            work = work[work["Chronic_Condition"].fillna("None").astype(str).str.casefold() != "none"]
            counts = work.groupby(["Age group", "Chronic_Condition"], observed=False).size().reset_index(name="Members")
            fig = px.bar(counts, x="Age group", y="Members", color="Chronic_Condition", barmode="stack")
        else:
            fig = None
        chart_panel("10 · Chronic conditions by age group", fig, "Condition counts exclude members with None or blank condition values.")


def enrollment_figure(df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    if not {"Enrollment_Start_Date", "Enrollment_End_Date"}.issubset(df.columns):
        return None, "Requires enrollment start and end dates."
    starts = pd.to_datetime(df["Enrollment_Start_Date"], errors="coerce")
    valid = starts.dropna()
    if valid.empty:
        return None, "No valid enrollment start dates were found."
    years = sorted(int(y) for y in valid.dt.year.unique())
    year = st.selectbox("Enrollment year", years, index=0, key="member_enrollment_year")
    # Show a full calendar year so active membership is visible month to month.
    months = pd.period_range(start=f"{year}-01", end=f"{year}-12", freq="M")
    ends_parsed = pd.to_datetime(df["Enrollment_End_Date"], errors="coerce")
    end_dates: list[date] = [d.date() if not pd.isna(d) else OPEN_ENDED_DATE for d in ends_parsed]
    start_dates: list[date | None] = [d.date() if not pd.isna(d) else None for d in starts]
    records = []
    for period in months:
        month_start = period.start_time.date()
        month_end = period.end_time.date()
        active = sum(1 for start, end in zip(start_dates, end_dates) if start is not None and start <= month_end and end >= month_start)
        new_starts = int((starts.dt.to_period("M") == period).sum())
        records.append({"Month": period.to_timestamp(), "Active members at month end": active, "New enrollment starts": new_starts})
    monthly = pd.DataFrame(records)
    fig = px.line(monthly, x="Month", y=["Active members at month end", "New enrollment starts"], markers=True, color_discrete_sequence=[PALETTE[0], PALETTE[1]])
    return fig, f"Showing {year}. Blank end dates are treated as {OPEN_ENDED_DATE.strftime('%m/%d/%Y')}. New starts use Enrollment_Start_Date; active membership counts members whose enrollment spans each month-end."


def claims_dashboard(df: pd.DataFrame | None, members: pd.DataFrame | None, plans: pd.DataFrame | None) -> None:
    st.subheader("Claims Data")
    if df is None:
        no_data_message("Claims")
        return
    if df.empty:
        st.warning("The uploaded Claims CSV has no records.")
        return
    if missing_columns(df, "Claims"):
        st.warning("Some claims questions need columns that are missing. Supported charts are still shown where possible.")

    f1, f2, f3 = st.columns(3)
    years = sorted(pd.to_datetime(df["Service_Date"], errors="coerce").dropna().dt.year.unique().tolist()) if "Service_Date" in df else []
    with f1:
        plan = st.selectbox("Filter plan", ["All"] + sorted(df["Plan_ID"].dropna().astype(str).unique()) if "Plan_ID" in df else ["All"], key="claim_plan_filter")
    with f2:
        status = st.selectbox("Filter status", ["All"] + sorted(df["Claim_Status"].dropna().astype(str).unique()) if "Claim_Status" in df else ["All"], key="claim_status_filter")
    with f3:
        year_choice = st.selectbox("Service year", ["All"] + [str(y) for y in years], key="claim_year_filter")
    view = apply_value_filter(df, "Plan_ID", plan)
    view = apply_value_filter(view, "Claim_Status", status)
    if year_choice != "All" and "Service_Date" in view:
        view = view[pd.to_datetime(view["Service_Date"], errors="coerce").dt.year == int(year_choice)]

    c1, c2, c3 = st.columns(3)
    c1.metric("Claims", f"{len(view):,}")
    c2.metric("Paid", f"{int(view['Claim_Status'].astype(str).str.casefold().eq('paid').sum()):,}" if "Claim_Status" in view else "—")
    c3.metric("Plan paid", f"${view['Plan_Paid_Amount'].fillna(0).sum():,.0f}" if "Plan_Paid_Amount" in view else "—")

    left, right = st.columns(2)
    with left:
        if "Claim_Received_Date" in view:
            temp = view.assign(Month=pd.to_datetime(view["Claim_Received_Date"], errors="coerce").dt.to_period("M").astype("string"))
            counts = temp.dropna(subset=["Month"]).groupby("Month").size().reset_index(name="Claims")
            counts["Month"] = pd.to_datetime(counts["Month"])
            fig = px.line(counts, x="Month", y="Claims", markers=True, color_discrete_sequence=[PALETTE[0]])
        else:
            fig = None
        chart_panel("1 · Claims received each month", fig)
    with right:
        if "Claim_Type" in view:
            counts = view["Claim_Type"].fillna("Unknown").value_counts().rename_axis("Claim type").reset_index(name="Claims")
            fig = px.pie(counts, names="Claim type", values="Claims", hole=.38)
        else:
            fig = None
        chart_panel("2 · Claims by type", fig)

    left, right = st.columns(2)
    with left:
        if "Claim_Status" in view:
            counts = view["Claim_Status"].fillna("Unknown").value_counts().rename_axis("Status").reset_index(name="Claims")
            fig = px.pie(counts, names="Status", values="Claims", hole=.38)
        else:
            fig = None
        chart_panel("3 · Paid versus denied claims", fig)
    with right:
        if {"Claim_Status", "Denial_Reason"}.issubset(view.columns):
            denials = view[view["Claim_Status"].astype(str).str.casefold() == "denied"]
            counts = denials["Denial_Reason"].dropna().astype(str).replace("", pd.NA).dropna().value_counts().rename_axis("Reason").reset_index(name="Claims")
            fig = px.bar(counts.sort_values("Claims"), x="Claims", y="Reason", orientation="h", color_discrete_sequence=[PALETTE[1]])
        else:
            fig = None
        chart_panel("4 · Top denial reasons", fig)

    left, right = st.columns(2)
    with left:
        amount_cols = [c for c in ["Billed_Amount", "Allowed_Amount", "Plan_Paid_Amount"] if c in view.columns]
        if "Claim_Type" in view and amount_cols:
            mode = st.radio("Amount view", ["Total dollars", "Average per claim"], horizontal=True, key="claim_amount_mode")
            grouped = view.groupby("Claim_Type", dropna=False)[amount_cols].mean() if mode == "Average per claim" else view.groupby("Claim_Type", dropna=False)[amount_cols].sum()
            grouped = grouped.reset_index().melt(id_vars="Claim_Type", var_name="Measure", value_name="Dollars")
            grouped["Measure"] = grouped["Measure"].map({"Billed_Amount": "Billed", "Allowed_Amount": "Allowed", "Plan_Paid_Amount": "Plan paid"})
            fig = px.bar(grouped, x="Claim_Type", y="Dollars", color="Measure", barmode="group", color_discrete_sequence=PALETTE)
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("5 · Billed, allowed, and plan-paid amounts by claim type", fig)
    with right:
        if {"Service_Date", "Plan_Paid_Amount"}.issubset(view.columns):
            temp = view.assign(Month=pd.to_datetime(view["Service_Date"], errors="coerce").dt.to_period("M").astype("string"))
            sums = temp.dropna(subset=["Month"]).groupby("Month")["Plan_Paid_Amount"].sum().reset_index()
            sums["Month"] = pd.to_datetime(sums["Month"])
            fig = px.area(sums, x="Month", y="Plan_Paid_Amount", color_discrete_sequence=[PALETTE[0]])
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("6 · Monthly plan-paid amount by service date", fig)

    left, right = st.columns(2)
    with left:
        if {"Member_ID", "Plan_Paid_Amount"}.issubset(view.columns):
            top = view.groupby("Member_ID")["Plan_Paid_Amount"].sum().nlargest(10).sort_values().reset_index()
            fig = px.bar(top, x="Plan_Paid_Amount", y="Member_ID", orientation="h", color_discrete_sequence=[PALETTE[1]])
            fig.update_xaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("7 · Top 10 members by plan-paid amount", fig, "Uses Member_ID and the sum of Plan_Paid_Amount; member names are not displayed.")
    with right:
        if {"Claim_Type", "Claim_Received_Date", "Claim_Processed_Date"}.issubset(view.columns):
            work = view.copy()
            work["Processing days"] = (work["Claim_Processed_Date"] - work["Claim_Received_Date"]).dt.total_seconds() / 86400
            agg = work.groupby("Claim_Type")["Processing days"].mean().reset_index()
            fig = px.bar(agg, x="Claim_Type", y="Processing days", color_discrete_sequence=[PALETTE[2]])
        else:
            fig = None
        chart_panel("8 · Average processing time by claim type", fig, "Processing time is processed date minus received date, in calendar days.")

    left, right = st.columns(2)
    with left:
        if "Provider_Name" in view.columns:
            providers = view["Provider_Name"].fillna("Unknown").value_counts().head(10).sort_values().rename_axis("Provider").reset_index(name="Claims")
            fig = px.bar(providers, x="Claims", y="Provider", orientation="h", color_discrete_sequence=[PALETTE[0]])
        else:
            fig = None
        chart_panel("9 · Providers with the highest claim volume", fig)
    with right:
        components = [c for c in ["Deductible_Amount", "Copay_Amount", "Coinsurance_Amount"] if c in view.columns]
        if "Claim_Type" in view and components:
            grouped = view.groupby("Claim_Type")[components].sum().reset_index().melt(id_vars="Claim_Type", var_name="Component", value_name="Dollars")
            grouped["Component"] = grouped["Component"].map({"Deductible_Amount": "Deductible", "Copay_Amount": "Copay", "Coinsurance_Amount": "Coinsurance"})
            fig = px.bar(grouped, x="Claim_Type", y="Dollars", color="Component", barmode="stack", color_discrete_sequence=PALETTE)
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("10 · Member cost sharing by claim type", fig, "Shows summed deductible, copay, and coinsurance fields.")


def plans_dashboard(df: pd.DataFrame | None) -> None:
    st.subheader("Plans Data")
    if df is None:
        no_data_message("Plans")
        return
    if df.empty:
        st.warning("The uploaded Plans CSV has no records.")
        return
    if missing_columns(df, "Plans"):
        st.warning("Some plan questions need columns that are missing. Supported charts are still shown where possible.")
    f1, f2 = st.columns(2)
    with f1:
        plan_type = st.selectbox("Filter plan type", ["All"] + sorted(df["Plan_Type"].dropna().astype(str).unique()) if "Plan_Type" in df else ["All"], key="plan_type_filter")
    with f2:
        metal = st.selectbox("Filter metal level", ["All"] + sorted(df["Metal_Level"].dropna().astype(str).unique()) if "Metal_Level" in df else ["All"], key="plan_metal_filter")
    view = apply_value_filter(df, "Plan_Type", plan_type)
    view = apply_value_filter(view, "Metal_Level", metal)
    c1, c2, c3 = st.columns(3)
    c1.metric("Plans", f"{view['Plan_ID'].nunique():,}" if "Plan_ID" in view else f"{len(view):,}")
    c2.metric("Average monthly premium", f"${view['Monthly_Premium'].mean():,.0f}" if "Monthly_Premium" in view else "—")
    c3.metric("Average annual deductible", f"${view['Annual_Deductible'].mean():,.0f}" if "Annual_Deductible" in view else "—")
    label = "Plan_Name" if "Plan_Name" in view else "Plan_ID"

    def simple_bar(title: str, field: str, color: str, sort: bool = False, note: str | None = None) -> None:
        if {label, field}.issubset(view.columns):
            chart_data = view[[label, field]].dropna()
            if sort:
                chart_data = chart_data.sort_values(field)
            fig = px.bar(chart_data, x=label, y=field, color_discrete_sequence=[color])
            if any(word in field for word in ["Premium", "Deductible", "Copay", "Max"]):
                fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel(title, fig, note)

    left, right = st.columns(2)
    with left:
        simple_bar("1 · Monthly premium by plan", "Monthly_Premium", PALETTE[0])
    with right:
        simple_bar("2 · Annual deductible by plan", "Annual_Deductible", PALETTE[1])
    left, right = st.columns(2)
    with left:
        simple_bar("3 · Annual out-of-pocket maximum", "Annual_Out_of_Pocket_Max", PALETTE[2], sort=True, note="The source field does not specify in-network versus out-of-network.")
    with right:
        copay_cols = [c for c in ["Primary_Care_Copay", "Specialist_Copay"] if c in view.columns]
        if copay_cols and label in view:
            copays = view[[label] + copay_cols].melt(id_vars=label, var_name="Copay type", value_name="Dollars")
            copays["Copay type"] = copays["Copay type"].map({"Primary_Care_Copay": "Primary care", "Specialist_Copay": "Specialist"})
            fig = px.bar(copays, x=label, y="Dollars", color="Copay type", barmode="group", color_discrete_sequence=PALETTE[:2])
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("4 · Primary-care and specialist copays", fig)
    left, right = st.columns(2)
    with left:
        simple_bar("5 · Generic prescription copay", "Generic_Drug_Copay", PALETTE[4])
    with right:
        if "Plan_Type" in view:
            counts = view["Plan_Type"].fillna("Unknown").value_counts().rename_axis("Plan type").reset_index(name="Plans")
            fig = px.pie(counts, names="Plan type", values="Plans", hole=.38)
        else:
            fig = None
        chart_panel("6 · Plans by type", fig)
    left, right = st.columns(2)
    with left:
        if "Metal_Level" in view:
            counts = view["Metal_Level"].fillna("Unknown").value_counts().rename_axis("Metal level").reset_index(name="Plans")
            fig = px.pie(counts, names="Metal level", values="Plans", hole=.38)
        else:
            fig = None
        chart_panel("7 · Plans by metal level", fig)
    with right:
        if {"Monthly_Premium", "Annual_Deductible"}.issubset(view.columns):
            fig = px.scatter(view, x="Monthly_Premium", y="Annual_Deductible", color=label, hover_name=label)
            fig.update_xaxes(tickprefix="$", tickformat=",")
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("8 · Monthly premium versus annual deductible", fig)
    left, right = st.columns(2)
    with left:
        simple_bar("9 · Coinsurance percentage by plan", "Coinsurance_Percent", PALETTE[5])
    with right:
        if {"Monthly_Premium", "Annual_Out_of_Pocket_Max"}.issubset(view.columns):
            cost = view[[label, "Monthly_Premium", "Annual_Out_of_Pocket_Max"]].copy()
            cost["Annual premium"] = cost["Monthly_Premium"] * 12
            cost = cost.rename(columns={"Annual_Out_of_Pocket_Max": "Annual OOP maximum"}).melt(id_vars=label, value_vars=["Annual premium", "Annual OOP maximum"], var_name="Cost component", value_name="Dollars")
            fig = px.bar(cost, x=label, y="Dollars", color="Cost component", barmode="stack", color_discrete_sequence=PALETTE[:2])
            fig.update_yaxes(tickprefix="$", tickformat=",")
        else:
            fig = None
        chart_panel("10 · Annual premium plus annual OOP maximum", fig, "Annual premium is monthly premium × 12; the OOP maximum uses the source field as provided.")


def main() -> None:
    add_styles()
    st.markdown(
        f'<div class="hero"><h1>🩺 {APP_TITLE}</h1>'
        '<p>Upload member, claims, and plan CSVs to explore clear, interactive healthcare analytics.</p></div>',
        unsafe_allow_html=True,
    )
    upload_tab, member_tab, claims_tab, plans_tab = st.tabs(["Upload", "Member Data", "Claims Data", "Plans Data"])
    with upload_tab:
        st.subheader("Upload your datasets")
        st.caption("Upload any combination of the three CSVs. Each dashboard becomes available as its file is added.")
        st.info("Uploads are held in this app session and are not saved to disk. Use an organization-approved environment for sensitive data.", icon="🔒")
        a, b, c = st.columns(3)
        with a:
            member_df = upload_section("Member", "Member data CSV", "member_upload")
        with b:
            claims_df = upload_section("Claims", "Claims data CSV", "claims_upload")
        with c:
            plans_df = upload_section("Plans", "Plans data CSV", "plans_upload")
        for message in cross_file_messages(member_df, claims_df, plans_df):
            st.warning(message)
        if not any([member_df is not None, claims_df is not None, plans_df is not None]):
            st.markdown("#### Getting started")
            st.write("Choose one to three CSV files above. The dashboards use the uploaded field names and show a message when a required field is unavailable.")
    member_df = st.session_state.get("df_Member")
    claims_df = st.session_state.get("df_Claims")
    plans_df = st.session_state.get("df_Plans")
    with member_tab:
        member_dashboard(member_df, plans_df)
    with claims_tab:
        claims_dashboard(claims_df, member_df, plans_df)
    with plans_tab:
        plans_dashboard(plans_df)


if __name__ == "__main__":
    main()
