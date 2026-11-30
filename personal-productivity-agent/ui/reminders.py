
import streamlit as st

from src.utils.reminder_manager import (
    get_reminders,
    get_reminder_summary,
)

from ui.components import render_page_header, render_section_title


REMINDER_LABELS = {
    "overdue": "Overdue Task",
    "due_today": "Due Today",
    "upcoming_deadline": "Upcoming Deadline",
    "happening_now": "Happening Now",
    "upcoming_activity": "Upcoming Activity",
}


def render_reminder_card(reminder):
    reminder_type = reminder["type"]
    label = REMINDER_LABELS.get(reminder_type, "Reminder")

    with st.container(border=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            st.markdown(f"**{reminder['title']}**")
            st.caption(label)
            st.write(reminder["message"])

            description = reminder.get("description")

            if description:
                st.caption(description)

        with col2:
            if reminder_type == "overdue":
                st.error("Overdue")
            elif reminder_type == "due_today":
                st.warning("Today")
            elif reminder_type == "happening_now":
                st.success("In progress")
            else:
                st.info("Upcoming")

        if reminder_type in ("overdue", "due_today", "upcoming_deadline"):
            st.caption(
                f"Priority: {reminder.get('priority', 'Not specified')}"
            )

            if reminder.get("due_date"):
                st.caption(f"Deadline: {reminder['due_date']}")

        elif reminder.get("start_time"):
            st.caption(f"Starts: {reminder['start_time']}")
            st.caption(f"Ends: {reminder['end_time']}")


def render_reminders_page():
    render_page_header(
        "Smart Reminders",
        "Stay ahead of deadlines and keep track of upcoming activities.",
    )

    days_ahead = st.selectbox(
        "Task deadline window",
        options=[1, 3, 7, 14, 30],
        index=2,
        format_func=lambda days: f"Next {days} days",
    )

    hours_ahead = st.selectbox(
        "Schedule reminder window",
        options=[6, 12, 24, 48, 72],
        index=2,
        format_func=lambda hours: f"Next {hours} hours",
    )

    try:
        summary = get_reminder_summary(
            days_ahead=days_ahead,
            hours_ahead=hours_ahead,
        )

        reminders = get_reminders(
            days_ahead=days_ahead,
            hours_ahead=hours_ahead,
        )

    except Exception as error:
        st.error(f"Unable to load reminders: {error}")
        return

    st.divider()

    render_section_title("Reminder Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Reminders", summary["total"])

    with col2:
        st.metric("Overdue Tasks", summary["overdue"])

    with col3:
        st.metric("Due Today", summary["due_today"])

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Upcoming Deadlines",
            summary["upcoming_deadlines"],
        )

    with col2:
        st.metric(
            "Happening Now",
            summary["happening_now"],
        )

    with col3:
        st.metric(
            "Upcoming Activities",
            summary["upcoming_activities"],
        )

    st.divider()

    render_section_title("Your Reminders")

    filter_options = {
        "All Reminders": "all",
        "Overdue Tasks": "overdue",
        "Due Today": "due_today",
        "Upcoming Deadlines": "upcoming_deadline",
        "Happening Now": "happening_now",
        "Upcoming Activities": "upcoming_activity",
    }

    selected_filter = st.selectbox(
        "Filter reminders",
        options=list(filter_options.keys()),
    )

    filter_value = filter_options[selected_filter]

    filtered_reminders = [
        reminder
        for reminder in reminders
        if filter_value == "all"
        or reminder["type"] == filter_value
    ]

    if not filtered_reminders:
        if not reminders:
            st.success("You're all caught up! No reminders at the moment.")
        else:
            st.info("There are no reminders matching this filter.")
    else:
        st.caption(
            f"Showing {len(filtered_reminders)} reminder(s)"
        )

        for reminder in filtered_reminders:
            render_reminder_card(reminder)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Refresh Reminders", use_container_width=True):
            st.rerun()

    with col2:
        st.caption(
            "Reminders are generated from your current tasks "
            "and calendar activities."
        )
