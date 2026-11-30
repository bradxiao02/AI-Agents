
from datetime import date

import streamlit as st

from src.goals.goal_manager import (
    create_goal,
    get_goals,
    get_goal,
    update_goal,
    delete_goal,
    create_milestone,
    get_milestones,
    update_milestone,
    delete_milestone,
)

from ui.components import render_page_header, render_section_title


GOAL_STATUSES = ["Active", "Completed", "Paused", "Cancelled"]


def render_goal_card(goal):
    progress = int(goal["progress"] or 0)

    with st.container(border=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            st.subheader(goal["title"])
            st.caption(goal["description"] or "No description provided.")

        with col2:
            st.metric("Progress", f"{progress}%")

        st.progress(progress / 100)

        col1, col2, col3 = st.columns(3)

        with col1:
            st.caption(f"Status: {goal['status']}")

        with col2:
            target = goal["target_date"] or "Not set"
            st.caption(f"Target: {target}")

        with col3:
            st.caption(f"Goal ID: {goal['id']}")


def render_create_goal():
    st.subheader("Create a New Goal")

    with st.form("create_goal_form", clear_on_submit=True):
        title = st.text_input(
            "Goal Title",
            placeholder="e.g. Complete a cybersecurity certification",
        )

        description = st.text_area(
            "Description",
            placeholder="Describe what you want to achieve...",
        )

        has_target = st.checkbox("Set a target date")

        target_date = None

        if has_target:
            target_date = st.date_input(
                "Target Date",
                min_value=date.today(),
            )

        submitted = st.form_submit_button(
            "Create Goal",
            use_container_width=True,
        )

        if submitted:
            try:
                if not title.strip():
                    st.error("Please enter a goal title.")
                else:
                    goal_id = create_goal(
                        title=title.strip(),
                        description=description.strip(),
                        target_date=(
                            target_date.isoformat()
                            if target_date else None
                        ),
                    )

                    st.success(f"Goal created successfully. ID: {goal_id}")
                    st.rerun()

            except Exception as error:
                st.error(f"Unable to create goal: {error}")


def render_goal_details():
    goals = get_goals()

    if not goals:
        st.info("Create your first goal to start tracking your progress.")
        return

    goal_options = {
        f"{goal['title']} (ID: {goal['id']})": goal["id"]
        for goal in goals
    }

    selected_label = st.selectbox(
        "Select a goal",
        options=list(goal_options.keys()),
        key="goal_details_selector",
    )

    goal_id = goal_options[selected_label]
    goal = get_goal(goal_id)

    if not goal:
        st.error("Goal not found.")
        return

    st.divider()

    st.subheader(goal["title"])
    st.progress(int(goal["progress"] or 0) / 100)

    st.write(f"**Progress:** {goal['progress']}%")
    st.write(f"**Status:** {goal['status']}")
    st.write(f"**Description:** {goal['description'] or 'No description'}")
    st.write(f"**Target date:** {goal['target_date'] or 'Not set'}")

    st.divider()

    st.subheader("Edit Goal")

    with st.form("edit_goal_form"):
        new_title = st.text_input(
            "Title",
            value=goal["title"],
        )

        new_description = st.text_area(
            "Description",
            value=goal["description"] or "",
        )

        current_status = goal["status"]

        new_status = st.selectbox(
            "Status",
            GOAL_STATUSES,
            index=GOAL_STATUSES.index(current_status),
        )

        new_progress = st.slider(
            "Progress",
            min_value=0,
            max_value=100,
            value=int(goal["progress"] or 0),
        )

        update_submitted = st.form_submit_button(
            "Save Changes",
            use_container_width=True,
        )

        if update_submitted:
            try:
                update_goal(
                    goal_id,
                    title=new_title.strip(),
                    description=new_description.strip(),
                    status=new_status,
                    progress=new_progress,
                )

                st.success("Goal updated successfully.")
                st.rerun()

            except Exception as error:
                st.error(f"Unable to update goal: {error}")

    st.divider()

    st.subheader("Milestones")

    milestones = get_milestones(goal_id)

    if milestones:
        for milestone in milestones:
            with st.container(border=True):
                col1, col2 = st.columns([4, 1])

                with col1:
                    completed = bool(milestone["is_completed"])

                    st.write(
                        f"{'Completed' if completed else 'Pending'}: "
                        f"**{milestone['title']}**"
                    )

                    if milestone["description"]:
                        st.caption(milestone["description"])

                    if milestone["target_date"]:
                        st.caption(
                            f"Target: {milestone['target_date']}"
                        )

                with col2:
                    new_completed = st.checkbox(
                        "Done",
                        value=completed,
                        key=f"milestone_done_{milestone['id']}",
                    )

                    if new_completed != completed:
                        update_milestone(
                            milestone["id"],
                            is_completed=new_completed,
                        )
                        st.rerun()

                    if st.button(
                        "Delete",
                        key=f"delete_milestone_{milestone['id']}",
                    ):
                        delete_milestone(milestone["id"])
                        st.rerun()
    else:
        st.info("No milestones have been added to this goal.")

    with st.expander("Add a Milestone"):
        with st.form(f"add_milestone_form_{goal_id}"):
            milestone_title = st.text_input("Milestone Title")
            milestone_description = st.text_area(
                "Milestone Description"
            )

            milestone_has_date = st.checkbox(
                "Set milestone target date"
            )

            milestone_date = None

            if milestone_has_date:
                milestone_date = st.date_input(
                    "Milestone Date",
                    min_value=date.today(),
                    key=f"milestone_date_{goal_id}",
                )

            milestone_submitted = st.form_submit_button(
                "Add Milestone",
                use_container_width=True,
            )

            if milestone_submitted:
                try:
                    if not milestone_title.strip():
                        st.error("Enter a milestone title.")
                    else:
                        create_milestone(
                            goal_id=goal_id,
                            title=milestone_title.strip(),
                            description=milestone_description.strip(),
                            target_date=(
                                milestone_date.isoformat()
                                if milestone_date else None
                            ),
                        )

                        st.success("Milestone added successfully.")
                        st.rerun()

                except Exception as error:
                    st.error(f"Unable to add milestone: {error}")

    st.divider()

    with st.expander("Delete Goal"):
        st.warning(
            "Deleting this goal will also remove its associated milestones."
        )

        confirm_delete = st.checkbox(
            "I understand and want to delete this goal.",
            key=f"confirm_delete_goal_{goal_id}",
        )

        if st.button(
            "Delete Goal Permanently",
            disabled=not confirm_delete,
            type="primary",
        ):
            try:
                delete_goal(goal_id)
                st.success("Goal deleted successfully.")
                st.rerun()

            except Exception as error:
                st.error(f"Unable to delete goal: {error}")


def render_goals_page():
    render_page_header(
        "Goals",
        "Set meaningful objectives, track milestones, and measure progress.",
    )

    goals = get_goals()

    total_goals = len(goals)
    active_goals = sum(
        goal["status"] == "Active" for goal in goals
    )
    completed_goals = sum(
        goal["status"] == "Completed" for goal in goals
    )

    average_progress = (
        round(
            sum(int(goal["progress"] or 0) for goal in goals)
            / total_goals
        )
        if total_goals else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Goals", total_goals)

    with col2:
        st.metric("Active Goals", active_goals)

    with col3:
        st.metric("Completed Goals", completed_goals)

    with col4:
        st.metric("Average Progress", f"{average_progress}%")

    st.divider()

    overview_tab, create_tab, manage_tab = st.tabs(
        ["Overview", "Create Goal", "Manage Goals"]
    )

    with overview_tab:
        render_section_title("Your Goals")

        if goals:
            for goal in goals:
                render_goal_card(goal)
        else:
            st.info("No goals yet. Create one to get started.")

    with create_tab:
        render_create_goal()

    with manage_tab:
        render_goal_details()
