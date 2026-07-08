"""
Student Absence Consolidation - Streamlit prototype
-----------------------------------------------------
Quick-deploy front end for testing the data entry + consolidation flow.
Uses the SAME Google Sheet structure as the Apps Script version, via a
Google Cloud service account (not your personal login).

PROTOTYPE NOTE: this app has no login/domain restriction and no email
sending. Do not point it at a Sheet containing real student data - use
a test/dummy sheet until this is hardened (or moved back to Apps Script
for the real deployment, per your plan).
"""

import re
from datetime import date, timedelta

import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
SHEET_NAME = "Student Absence Tracker (TEST)"   # the Google Sheet's title
RECORDS_TAB = "Absence Records"
HEADERS = [
    "Submitted On", "Teacher-in-Charge", "TIC Email", "Event",
    "Student Name", "Class", "Level", "Start Date", "End Date",
    "Session", "Remarks",
]
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
]

st.set_page_config(page_title="Absence Consolidation (Prototype)", layout="wide")


# ---------------------------------------------------------------------------
# GOOGLE SHEETS CONNECTION
# ---------------------------------------------------------------------------
@st.cache_resource
def get_worksheet():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )
    client = gspread.authorize(creds)
    sh = client.open(SHEET_NAME)
    try:
        ws = sh.worksheet(RECORDS_TAB)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=RECORDS_TAB, rows=1000, cols=len(HEADERS))
        ws.append_row(HEADERS)
    return ws


def load_records() -> pd.DataFrame:
    ws = get_worksheet()
    data = ws.get_all_records()
    df = pd.DataFrame(data)
    if df.empty:
        return pd.DataFrame(columns=HEADERS)
    df["Start Date"] = pd.to_datetime(df["Start Date"], errors="coerce")
    df["End Date"] = pd.to_datetime(df["End Date"], errors="coerce")
    return df


# ---------------------------------------------------------------------------
# HELPERS (mirrors the Apps Script logic)
# ---------------------------------------------------------------------------
def derive_level(class_name: str) -> str:
    if not class_name:
        return "Unknown"
    match = re.search(r"(?:S|Sec)?\s?(\d)", class_name, re.IGNORECASE)
    return f"Sec {match.group(1)}" if match else "Unknown"


def parse_students(raw: str):
    students = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        name = parts[0] if len(parts) > 0 else ""
        class_name = parts[1] if len(parts) > 1 else ""
        if name:
            students.append({"name": name, "class_name": class_name})
    return students


def get_upcoming_week_range(reference: date | None = None):
    reference = reference or date.today()
    days_until_monday = (7 - reference.weekday()) % 7 or 7
    start = reference + timedelta(days=days_until_monday)
    end = start + timedelta(days=6)
    return start, end


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.title("Student Absence Consolidation — Prototype")
st.caption(
    "Testing the data-entry and weekly-consolidation flow only. "
    "No login restriction, no email sending in this version."
)

tab_submit, tab_digest = st.tabs(["Submit Absence", "Weekly Digest Preview"])

# ---- TAB 1: SUBMIT -----------------------------------------------------
with tab_submit:
    st.subheader("Log a student absence")

    with st.form("absence_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            tic_name = st.text_input("Your Name (Teacher-in-Charge)")
            tic_email = st.text_input("Your Email")
            event = st.text_input("Event / Competition / Activity Name")
        with col2:
            start_date = st.date_input("Start Date", value=date.today())
            end_date = st.date_input("End Date", value=date.today())
            session = st.selectbox(
                "Session", ["Whole Day", "AM only", "PM only", "Specific periods (see remarks)"]
            )

        students_raw = st.text_area(
            "Students Absent — one per line, format: Full Name, Class",
            placeholder="Tan Wei Ming, S2-05\nNur Aisyah, S2-05",
            height=120,
        )
        remarks = st.text_area("Remarks (optional)", height=60)

        submitted = st.form_submit_button("Submit")

    if submitted:
        students = parse_students(students_raw)
        if not tic_name or not event or not students:
            st.error("Please fill in your name, the event name, and at least one student.")
        else:
            ws = get_worksheet()
            submitted_on = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [
                [
                    submitted_on, tic_name, tic_email, event,
                    s["name"], s["class_name"], derive_level(s["class_name"]),
                    start_date.isoformat(), end_date.isoformat(), session, remarks,
                ]
                for s in students
            ]
            ws.append_rows(rows)
            load_records.clear()
            st.success(f"Logged {len(students)} student(s) for '{event}'.")

# ---- TAB 2: DIGEST PREVIEW ----------------------------------------------
with tab_digest:
    st.subheader("Weekly digest preview")

    default_start, default_end = get_upcoming_week_range()
    col1, col2 = st.columns(2)
    with col1:
        range_start = st.date_input("Week start", value=default_start)
    with col2:
        range_end = st.date_input("Week end", value=default_end)

    df = load_records()

    if df.empty:
        st.info("No records logged yet.")
    else:
        mask = (df["Start Date"].dt.date <= range_end) & (df["End Date"].dt.date >= range_start)
        week_df = df[mask]

        if week_df.empty:
            st.info(f"No absences fall within {range_start} - {range_end}.")
        else:
            st.markdown(f"**{len(week_df)} student-absence record(s)** for {range_start} - {range_end}")
            for level, level_df in week_df.groupby("Level"):
                st.markdown(f"### {level}")
                for class_name, class_df in level_df.groupby("Class"):
                    st.markdown(f"**Class: {class_name or '(not specified)'}**")
                    display_cols = [
                        "Student Name", "Event", "Start Date", "End Date",
                        "Session", "Teacher-in-Charge", "Remarks",
                    ]
                    st.dataframe(class_df[display_cols], hide_index=True, use_container_width=True)

        st.divider()
        st.caption(
            "Email sending isn't wired up in this prototype. When you move back to Apps "
            "Script, this grouped view maps directly onto buildDigestHtml_() from Code.gs."
        )

    if st.button("Refresh data"):
        load_records.clear()
        st.rerun()
