from __future__ import annotations

from pathlib import Path
from typing import Tuple

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
PAYROLL_FILE = BASE_DIR / "payroll_report.csv"
ATTENDANCE_SUMMARY_FILE = BASE_DIR / "attendance_summary.csv"
ATTENDANCE_FILE = BASE_DIR / "attendance.csv"
LOW_ATTENDANCE_THRESHOLD = 20


def _safe_read_csv(file_path: Path) -> pd.DataFrame:
    if not file_path.exists():
        return pd.DataFrame()
    return pd.read_csv(file_path)


@st.cache_data
def load_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    payroll_df = _safe_read_csv(PAYROLL_FILE)
    attendance_summary_df = _safe_read_csv(ATTENDANCE_SUMMARY_FILE)
    attendance_df = _safe_read_csv(ATTENDANCE_FILE)

    numeric_payroll_cols = ["monthly_salary", "total_absent_days", "deductions", "final_salary"]
    for col in numeric_payroll_cols:
        if col in payroll_df.columns:
            payroll_df[col] = pd.to_numeric(payroll_df[col], errors="coerce").fillna(0.0)

    numeric_att_cols = ["total_present_days", "total_absent_days"]
    for col in numeric_att_cols:
        if col in attendance_summary_df.columns:
            attendance_summary_df[col] = pd.to_numeric(attendance_summary_df[col], errors="coerce").fillna(0).astype(int)

    if "date" in attendance_df.columns:
        attendance_df["parsed_date"] = pd.to_datetime(attendance_df["date"], errors="coerce")
        attendance_df = attendance_df.dropna(subset=["parsed_date"]).copy()
    else:
        attendance_df["parsed_date"] = pd.NaT

    attendance_df["status"] = attendance_df.get("status", "").astype(str).str.upper()
    attendance_df["employee_id"] = attendance_df.get("employee_id", "").astype(str)
    attendance_summary_df["employee_id"] = attendance_summary_df.get("employee_id", "").astype(str)
    payroll_df["employee_id"] = payroll_df.get("employee_id", "").astype(str)

    return payroll_df, attendance_summary_df, attendance_df


def format_inr(value: float) -> str:
    return f"INR {value:,.2f}"


def render_kpis(att_summary: pd.DataFrame, payroll: pd.DataFrame) -> None:
    total_employees = int(att_summary["employee_id"].nunique()) if not att_summary.empty else 0
    total_present = int(att_summary["total_present_days"].sum()) if "total_present_days" in att_summary else 0
    total_absent = int(att_summary["total_absent_days"].sum()) if "total_absent_days" in att_summary else 0
    total_salary_paid = float(payroll["final_salary"].sum()) if "final_salary" in payroll else 0.0
    total_deductions = float(payroll["deductions"].sum()) if "deductions" in payroll else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Employees", total_employees)
    c2.metric("Total Present Days", total_present)
    c3.metric("Total Absent Days", total_absent)
    c4.metric("Total Salary Paid", format_inr(total_salary_paid))
    c5.metric("Total Deductions", format_inr(total_deductions))


def employee_details_section(att_summary: pd.DataFrame, payroll: pd.DataFrame) -> None:
    st.subheader("👨‍💼 Employee Search & Filter")
    employee_ids = sorted(payroll["employee_id"].dropna().unique().tolist()) if not payroll.empty else []

    search_value = st.text_input("Search Employee ID", placeholder="Example: E001")
    selected_employee = st.selectbox("Or select Employee ID", ["-- Select --"] + employee_ids)

    target_id = search_value.strip() if search_value.strip() else selected_employee
    if not target_id or target_id == "-- Select --":
        st.info("Search or select an Employee ID to view details.")
        return

    payroll_row = payroll[payroll["employee_id"] == target_id]
    att_row = att_summary[att_summary["employee_id"] == target_id]

    if payroll_row.empty or att_row.empty:
        st.warning("No record found for the selected employee.")
        return

    p = payroll_row.iloc[0]
    a = att_row.iloc[0]

    d1, d2, d3 = st.columns(3)
    d1.write(f"**Name:** {p.get('employee_name', '-')}")
    d1.write(f"**Department:** {p.get('department', '-')}")
    d2.write(f"**Monthly Salary:** {format_inr(float(p.get('monthly_salary', 0.0)))}")
    d2.write(f"**Present Days:** {int(a.get('total_present_days', 0))}")
    d3.write(f"**Absent Days:** {int(a.get('total_absent_days', 0))}")
    d3.write(f"**Deductions:** {format_inr(float(p.get('deductions', 0.0)))}")
    st.success(f"Final Salary: {format_inr(float(p.get('final_salary', 0.0)))}")


def attendance_insights(attendance_df: pd.DataFrame, att_summary: pd.DataFrame) -> None:
    st.subheader("📅 Attendance Insights")

    if attendance_df.empty:
        st.warning("Attendance data is missing or has no valid dates.")
        return

    date_min = attendance_df["parsed_date"].min().date()
    date_max = attendance_df["parsed_date"].max().date()

    c1, c2 = st.columns(2)
    selected_emp = c1.selectbox(
        "Filter by Employee",
        options=["All"] + sorted(attendance_df["employee_id"].dropna().unique().tolist()),
    )
    selected_dates = c2.date_input(
        "Date Range",
        value=(date_min, date_max),
        min_value=date_min,
        max_value=date_max,
    )

    filtered = attendance_df.copy()
    if selected_emp != "All":
        filtered = filtered[filtered["employee_id"] == selected_emp]

    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
        filtered = filtered[
            (filtered["parsed_date"].dt.date >= start_date) & (filtered["parsed_date"].dt.date <= end_date)
        ]

    if filtered.empty:
        st.info("No attendance records for the selected filters.")
        return

    chart_df = (
        filtered.groupby(["employee_id", "status"]).size().unstack(fill_value=0).reset_index()
        if not filtered.empty
        else pd.DataFrame(columns=["employee_id", "P", "A"])
    )
    for col in ["P", "A"]:
        if col not in chart_df:
            chart_df[col] = 0

    chart_long = chart_df.melt(
        id_vars="employee_id",
        value_vars=["P", "A"],
        var_name="status",
        value_name="days",
    )
    chart_long["status"] = chart_long["status"].replace({"P": "Present", "A": "Absent"})

    fig = px.bar(
        chart_long,
        x="employee_id",
        y="days",
        color="status",
        barmode="group",
        title="Present vs Absent Days per Employee",
        color_discrete_map={"Present": "#2E8B57", "Absent": "#D62728"},
    )
    st.plotly_chart(fig, use_container_width=True)

    low_attendance = att_summary[att_summary["total_present_days"] < LOW_ATTENDANCE_THRESHOLD]
    if not low_attendance.empty:
        st.error(
            "Low attendance alert: "
            + ", ".join(low_attendance["employee_id"].astype(str).tolist())
            + f" (present days < {LOW_ATTENDANCE_THRESHOLD})"
        )


def payroll_insights(payroll_df: pd.DataFrame, att_summary: pd.DataFrame) -> None:
    st.subheader("💰 Payroll Insights")
    if payroll_df.empty:
        st.warning("Payroll report is empty.")
        return

    merged = payroll_df.merge(
        att_summary[["employee_id", "total_present_days"]],
        on="employee_id",
        how="left",
    )
    merged["total_present_days"] = merged["total_present_days"].fillna(0).astype(int)

    fig = px.bar(
        merged,
        x="employee_id",
        y=["monthly_salary", "deductions", "final_salary"],
        barmode="group",
        title="Salary vs Deductions vs Final Salary",
        color_discrete_sequence=["#1f77b4", "#D62728", "#2E8B57"],
    )
    st.plotly_chart(fig, use_container_width=True)

    high_deduction_threshold = merged["deductions"].mean() if not merged.empty else 0
    high_deductions = merged[merged["deductions"] > high_deduction_threshold]
    low_attendance = merged[merged["total_present_days"] < LOW_ATTENDANCE_THRESHOLD]

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**🔴 High Deductions**")
        if high_deductions.empty:
            st.write("None")
        else:
            st.dataframe(
                high_deductions[["employee_id", "employee_name", "deductions"]].sort_values("deductions", ascending=False),
                use_container_width=True,
            )

    with c2:
        st.markdown("**🟠 Low Attendance**")
        if low_attendance.empty:
            st.write("None")
        else:
            st.dataframe(
                low_attendance[["employee_id", "employee_name", "total_present_days"]].sort_values(
                    "total_present_days", ascending=True
                ),
                use_container_width=True,
            )

    top_performers = merged.sort_values(["total_present_days", "final_salary"], ascending=[False, False]).head(3)
    st.markdown("**🏆 Top Performers**")
    st.dataframe(
        top_performers[["employee_id", "employee_name", "total_present_days", "final_salary"]],
        use_container_width=True,
    )


def render_data_tables(att_summary: pd.DataFrame, payroll_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    st.subheader("📋 Data Tables")
    table_search = st.text_input("Search in tables (Employee ID / Name / Department)")

    filtered_att = att_summary.copy()
    filtered_payroll = payroll_df.copy()

    if table_search.strip():
        q = table_search.strip().lower()
        filtered_att = filtered_att[
            filtered_att.apply(lambda row: any(q in str(value).lower() for value in row.values), axis=1)
        ]
        filtered_payroll = filtered_payroll[
            filtered_payroll.apply(lambda row: any(q in str(value).lower() for value in row.values), axis=1)
        ]

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Attendance Summary**")
        st.dataframe(
            filtered_att.style.apply(
                lambda row: [
                    "background-color: #fdecea" if col == "total_absent_days" and row[col] > 0 else ""
                    for col in filtered_att.columns
                ],
                axis=1,
            ),
            use_container_width=True,
        )
    with c2:
        st.markdown("**Payroll Report**")
        st.dataframe(
            filtered_payroll.style.apply(
                lambda row: [
                    "background-color: #fdecea" if col == "deductions" and row[col] > 0 else ""
                    for col in filtered_payroll.columns
                ],
                axis=1,
            ),
            use_container_width=True,
        )

    return filtered_att, filtered_payroll


def render_downloads(filtered_att: pd.DataFrame, filtered_payroll: pd.DataFrame) -> None:
    st.subheader("📥 Download Filtered Reports")
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            label="Download Filtered Attendance Summary",
            data=filtered_att.to_csv(index=False).encode("utf-8"),
            file_name="filtered_attendance_summary.csv",
            mime="text/csv",
        )
    with c2:
        st.download_button(
            label="Download Filtered Payroll Report",
            data=filtered_payroll.to_csv(index=False).encode("utf-8"),
            file_name="filtered_payroll_report.csv",
            mime="text/csv",
        )


def main() -> None:
    st.set_page_config(page_title="Employee Attendance & Payroll Dashboard", page_icon="📊", layout="wide")
    st.title("📊 Employee Attendance & Payroll Dashboard")
    st.caption("Modern interactive dashboard for attendance and payroll analysis")

    payroll_df, att_summary_df, attendance_df = load_data()

    if payroll_df.empty or att_summary_df.empty:
        st.error("Required files are missing. Please make sure payroll_report.csv and attendance_summary.csv exist.")
        return

    st.sidebar.header("Navigation")
    section = st.sidebar.radio(
        "Go to section",
        options=["Overview", "Employee Explorer", "Attendance Insights", "Payroll Insights", "Data & Downloads"],
    )

    if section == "Overview":
        render_kpis(att_summary_df, payroll_df)
        st.info("Use sidebar navigation to explore employee details, charts, and downloadable filtered reports.")
    elif section == "Employee Explorer":
        employee_details_section(att_summary_df, payroll_df)
    elif section == "Attendance Insights":
        attendance_insights(attendance_df, att_summary_df)
    elif section == "Payroll Insights":
        payroll_insights(payroll_df, att_summary_df)
    else:
        filtered_att, filtered_payroll = render_data_tables(att_summary_df, payroll_df)
        render_downloads(filtered_att, filtered_payroll)


if __name__ == "__main__":
    main()
