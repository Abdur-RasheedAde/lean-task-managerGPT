import streamlit as st
import pandas as pd


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="LeanTask",
    page_icon="🎯",
    layout="wide"
)


# ---------------------------------------------------------
# TITLE
# ---------------------------------------------------------

st.title("🎯 LeanTask")
st.subheader("Lean-based Daily Task Prioritization")

st.write(
    "Enter your tasks for today. LeanTask will rank them using "
    "Impact and Ease and recommend what you should do first."
)


# ---------------------------------------------------------
# PRIORITY LOGIC
# ---------------------------------------------------------

impact_score = {
    "High": 3,
    "Medium": 2,
    "Low": 1
}

ease_score = {
    "Easy": 3,
    "Medium": 2,
    "Hard": 1
}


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
# SESSION STATE
# ---------------------------------------------------------

if "tasks" not in st.session_state:
    st.session_state.tasks = []


# ---------------------------------------------------------
# ADD TASK SECTION
# ---------------------------------------------------------

st.header("➕ Add Today's Task")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    task = st.text_input(
        "Task",
        placeholder="e.g. Prepare monthly management report"
    )

with col2:
    impact = st.selectbox(
        "Impact",
        ["High", "Medium", "Low"]
    )

with col3:
    ease = st.selectbox(
        "Ease",
        ["Easy", "Medium", "Hard"]
    )


if st.button("Add Task", type="primary"):

    if task.strip() == "":
        st.warning("Please enter a task.")

    else:

        score, category = classify_task(
            impact,
            ease
        )

        st.session_state.tasks.append({
            "Task": task,
            "Impact": impact,
            "Ease": ease,
            "Score": score,
            "Action": category
        })

        st.success(f"Task added to {category}.")


# ---------------------------------------------------------
# TASK RESULTS
# ---------------------------------------------------------

if len(st.session_state.tasks) > 0:

    st.divider()

    st.header("📊 Today's Priority List")

    df = pd.DataFrame(st.session_state.tasks)

    # Sort from highest priority to lowest
    df = df.sort_values(
        by="Score",
        ascending=False
    ).reset_index(drop=True)

    # Add ranking
    df.insert(
        0,
        "Rank",
        range(1, len(df) + 1)
    )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    st.divider()

    st.header("🎯 Recommended Actions")

    immediate = df[df["Action"] == "IMMEDIATE"]
    plan = df[df["Action"] == "PLAN"]
    consider = df[df["Action"] == "CONSIDER"]
    drop = df[df["Action"] == "DROP"]


    # -----------------------------------------------------
    # IMMEDIATE
    # -----------------------------------------------------

    st.subheader("🔴 IMMEDIATE")

    if len(immediate) > 0:

        for _, row in immediate.iterrows():

            st.write(
                f"**{row['Rank']}. {row['Task']}** "
                f"— Impact: {row['Impact']} | "
                f"Ease: {row['Ease']} | "
                f"Score: {row['Score']}"
            )

    else:

        st.info("No immediate tasks.")


    # -----------------------------------------------------
    # PLAN
    # -----------------------------------------------------

    st.subheader("🟡 PLAN")

    if len(plan) > 0:

        for _, row in plan.iterrows():

            st.write(
                f"**{row['Rank']}. {row['Task']}** "
                f"— Impact: {row['Impact']} | "
                f"Ease: {row['Ease']} | "
                f"Score: {row['Score']}"
            )

    else:

        st.info("No tasks requiring planning.")


    # -----------------------------------------------------
    # CONSIDER
    # -----------------------------------------------------

    st.subheader("🟢 CONSIDER")

    if len(consider) > 0:

        for _, row in consider.iterrows():

            st.write(
                f"**{row['Rank']}. {row['Task']}** "
                f"— Impact: {row['Impact']} | "
                f"Ease: {row['Ease']} | "
                f"Score: {row['Score']}"
            )

    else:

        st.info("No tasks to consider.")


    # -----------------------------------------------------
    # DROP
    # -----------------------------------------------------

    st.subheader("⚪ DROP")

    if len(drop) > 0:

        for _, row in drop.iterrows():

            st.write(
                f"**{row['Rank']}. {row['Task']}** "
                f"— Impact: {row['Impact']} | "
                f"Ease: {row['Ease']} | "
                f"Score: {row['Score']}"
            )

    else:

        st.info("No tasks recommended for dropping.")


    # -----------------------------------------------------
    # RESET
    # -----------------------------------------------------

    st.divider()

    if st.button("🗑️ Clear Today's Tasks"):

        st.session_state.tasks = []

        st.rerun()

else:

    st.info(
        "You haven't added any tasks yet. "
        "Add your first task above."
    )
