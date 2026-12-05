import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(page_title="LeanTask", page_icon="🎯", layout="wide")

# ---------------------------------------------------------
# PRIORITY LOGIC (unchanged)
# ---------------------------------------------------------
impact_score = {"High": 3, "Medium": 2, "Low": 1}
ease_score = {"Easy": 3, "Medium": 2, "Hard": 1}


def classify_task(impact, ease):
    score = impact_score[impact] * ease_score[ease]
    if score >= 6:
        category = "IMMEDIATE"
    elif score >= 3:
        category = "PLAN"
    elif score == 2:
        category = "CONSIDER"
    else:
        category = "DROP"
    return score, category


# ---------------------------------------------------------
# STORAGE + ROLLOVER
# ---------------------------------------------------------
DATA_FILE = Path("leantask_data.csv")
STATUSES = ["Not started", "Ongoing", "Completed"]
COLUMNS = ["ID", "Task", "Impact", "Ease", "Score", "Action", "Status",
           "Planned Date", "Date Completed", "Days Rolled"]


def load_tasks():
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE, dtype={"ID": str})
        df["Planned Date"] = pd.to_datetime(df["Planned Date"]).dt.date
        df["Date Completed"] = pd.to_datetime(df["Date Completed"]).dt.date
        df["Days Rolled"] = df["Days Rolled"].fillna(0).astype(int)
        return df[COLUMNS]
    return pd.DataFrame(columns=COLUMNS)


def save_tasks(df):
    df.to_csv(DATA_FILE, index=False)


def roll_over(df, today):
    """Unfinished tasks from earlier days move to today."""
    if df.empty:
        return df
    late = (df["Status"] != "Completed") & (df["Planned Date"] < today)
    if late.any():
        df.loc[late, "Days Rolled"] += df.loc[late, "Planned Date"].apply(
            lambda d: (today - d).days
        )
        df.loc[late, "Planned Date"] = today
        save_tasks(df)
    return df


today = date.today()

if "all_tasks" not in st.session_state:
    st.session_state.all_tasks = load_tasks()
# Runs on every rerun, so a new day is picked up even if the app stays open
st.session_state.all_tasks = roll_over(st.session_state.all_tasks, today)
all_tasks = st.session_state.all_tasks

# ---------------------------------------------------------
# NAVIGATION
# ---------------------------------------------------------
page = st.sidebar.radio("Go to", ["📅 Today", "✅ Completed Tasks"])
st.sidebar.caption("Tasks you don't complete roll over to the next day automatically.")

# =========================================================
# PAGE 1: TODAY
# =========================================================
if page == "📅 Today":
    st.title("🎯 LeanTask")
    st.subheader("Lean-based Daily Task Prioritization")
    st.write(
        "Enter your tasks for today. LeanTask will rank them using "
        "Impact and Ease and recommend what you should do first."
    )

    # ---------------- ADD TASK ----------------
    st.header("➕ Add Today's Task")
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        task = st.text_input("Task", placeholder="e.g. Prepare monthly management report")
    with col2:
        impact = st.selectbox("Impact", ["High", "Medium", "Low"])
    with col3:
        ease = st.selectbox("Ease", ["Easy", "Medium", "Hard"])

    if st.button("Add Task", type="primary"):
        if task.strip() == "":
            st.warning("Please enter a task.")
        else:
            score, category = classify_task(impact, ease)
            new_row = pd.DataFrame([{
                "ID": uuid.uuid4().hex[:8], "Task": task.strip(),
                "Impact": impact, "Ease": ease, "Score": score,
                "Action": category, "Status": "Not started",
                "Planned Date": today, "Date Completed": None, "Days Rolled": 0,
            }])
            all_tasks = pd.concat([all_tasks, new_row], ignore_index=True)
            st.session_state.all_tasks = all_tasks
            save_tasks(all_tasks)
            st.success(f"Task added to {category}.")
            st.rerun()

    # ---------------- TODAY'S LIST ----------------
    todays = all_tasks[all_tasks["Planned Date"] == today]

    if len(todays) > 0:
        st.divider()
        st.header("📊 Today's Priority List")

        df = todays.sort_values(by="Score", ascending=False, kind="stable").reset_index(drop=True)
        df.insert(0, "Rank", range(1, len(df) + 1))

        done_n = int((df["Status"] == "Completed").sum())
        ongoing_n = int((df["Status"] == "Ongoing").sum())
        carried_n = int(((df["Days Rolled"] > 0) & (df["Status"] != "Completed")).sum())
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total today", len(df))
        m2.metric("Completed", done_n)
        m3.metric("Ongoing", ongoing_n)
        m4.metric("Rolled over", carried_n)

        st.caption("Update the Status column during or at the end of the day, then click Save.")
        edited = st.data_editor(
            df[["ID", "Rank", "Task", "Impact", "Ease", "Score", "Action", "Status", "Days Rolled"]],
            use_container_width=True,
            hide_index=True,
            key="status_editor",
            disabled=["ID", "Rank", "Task", "Impact", "Ease", "Score", "Action", "Days Rolled"],
            column_config={
                "ID": None,
                "Status": st.column_config.SelectboxColumn("Status", options=STATUSES, required=True),
            },
        )

        if st.button("💾 Save Status Updates", type="primary"):
            for _, r in edited.iterrows():
                i = all_tasks.index[all_tasks["ID"] == r["ID"]][0]
                if r["Status"] != all_tasks.at[i, "Status"]:
                    all_tasks.at[i, "Status"] = r["Status"]
                    all_tasks.at[i, "Date Completed"] = today if r["Status"] == "Completed" else None
            st.session_state.all_tasks = all_tasks
            save_tasks(all_tasks)
            st.success("Saved. Tasks not completed will roll over to tomorrow.")
            st.rerun()

        # ---------------- RECOMMENDED ACTIONS (open tasks only) ----------------
        st.divider()
        st.header("🎯 Recommended Actions")
        open_df = df[df["Status"] != "Completed"]

        sections = [
            ("🔴 IMMEDIATE", "IMMEDIATE", "No immediate tasks."),
            ("🟡 PLAN", "PLAN", "No tasks requiring planning."),
            ("🟢 CONSIDER", "CONSIDER", "No tasks to consider."),
            ("⚪ DROP", "DROP", "No tasks recommended for dropping."),
        ]
        for title, cat, empty_msg in sections:
            st.subheader(title)
            part = open_df[open_df["Action"] == cat]
            if len(part) > 0:
                for _, row in part.iterrows():
                    rolled = f" | 🔁 Rolled {row['Days Rolled']}d" if row["Days Rolled"] > 0 else ""
                    st.write(
                        f"**{row['Rank']}. {row['Task']}** "
                        f"— Impact: {row['Impact']} | Ease: {row['Ease']} | "
                        f"Score: {row['Score']} | Status: {row['Status']}{rolled}"
                    )
            else:
                st.info(empty_msg)

        # ---------------- RESET ----------------
        st.divider()
        if st.button("🗑️ Clear Today's Open Tasks"):
            keep = ~((all_tasks["Planned Date"] == today) & (all_tasks["Status"] != "Completed"))
            all_tasks = all_tasks[keep].reset_index(drop=True)
            st.session_state.all_tasks = all_tasks
            save_tasks(all_tasks)
            st.rerun()
    else:
        st.info("You haven't added any tasks yet. Add your first task above.")

# =========================================================
# PAGE 2: COMPLETED TASKS
# =========================================================
else:
    st.title("✅ Completed Tasks")
    comp = all_tasks[all_tasks["Status"] == "Completed"].copy()

    if comp.empty:
        st.info("No completed tasks yet. Mark a task as Completed on the Today page.")
    else:
        lo, hi = comp["Date Completed"].min(), comp["Date Completed"].max()
        rng = st.date_input("Completed between", value=(lo, hi))
        if isinstance(rng, tuple) and len(rng) == 2:
            comp = comp[(comp["Date Completed"] >= rng[0]) & (comp["Date Completed"] <= rng[1])]

        c1, c2 = st.columns(2)
        c1.metric("Tasks completed", len(comp))
        c2.metric("Of which were rolled over", int((comp["Days Rolled"] > 0).sum()))

        comp = comp.sort_values("Date Completed", ascending=False)
        st.dataframe(
            comp[["Date Completed", "Task", "Impact", "Ease", "Score", "Action", "Days Rolled"]],
            use_container_width=True, hide_index=True,
        )
        st.download_button("⬇️ Export CSV", comp.to_csv(index=False), "completed_tasks.csv")
