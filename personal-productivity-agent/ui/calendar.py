
import streamlit as st

from datetime import date, datetime, time, timedelta

from src.scheduling.schedule_manager import (
    create_schedule,
    get_schedules,
    update_schedule,
    delete_schedule,
)
from src.ai.context_builder import get_productivity_context
from ui.components import render_page_header


def render_calendar_page():

    render_page_header(
        "My Calendar",
        "Organize your activities, manage your schedule and track your time."
    )

    # ==========================================
    # LOAD TASKS
    # ==========================================

    try:
        context = get_productivity_context()
        tasks = context["tasks"]

    except Exception as error:
        st.error(f"Unable to load tasks: {error}")
        return

    task_options = {"No linked task": None}

    for task in tasks:
        task_options[f'{task["title"]} (ID: {task["id"]})'] = task["id"]

    # ==========================================
    # CALENDAR NAVIGATION
    # ==========================================

    today = date.today()

    view_col, date_col = st.columns([1, 2])

    with view_col:
        calendar_view = st.segmented_control(
            "Calendar view",
            options=["Daily", "Weekly"],
            default="Daily",
            key="calendar_view",
        )

    with date_col:
        selected_date = st.date_input(
            "Select date",
            value=today,
            key="calendar_selected_date",
        )

    if calendar_view == "Weekly":

        week_start = selected_date - timedelta(
            days=selected_date.weekday()
        )

        week_end = week_start + timedelta(days=6)

        start_date = week_start
        end_date = week_end

        st.markdown(
            f"### Week of {week_start.strftime('%d %B %Y')}"
        )

    else:

        start_date = selected_date
        end_date = selected_date

        st.markdown(
            f"### {selected_date.strftime('%A, %d %B %Y')}"
        )

    # ==========================================
    # LOAD SCHEDULES
    # ==========================================

    try:

        schedules = get_schedules(
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
        )

    except Exception as error:
        st.error(f"Unable to load calendar activities: {error}")
        return

    # ==========================================
    # CALENDAR METRICS
    # ==========================================

    total = len(schedules)

    scheduled = sum(
        item["status"] == "Scheduled"
        for item in schedules
    )

    completed = sum(
        item["status"] == "Completed"
        for item in schedules
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Activities", total)
    col2.metric("Scheduled", scheduled)
    col3.metric("Completed", completed)

    st.divider()

    # ==========================================
    # DISPLAY CALENDAR ACTIVITIES
    # ==========================================

    st.subheader("Your Activities")

    if not schedules:

        st.info(
            "No activities scheduled for this period. "
            "Create an activity to get started."
        )

    else:

        for schedule in schedules:

            start = datetime.fromisoformat(
                schedule["start_time"]
            )

            end = datetime.fromisoformat(
                schedule["end_time"]
            )

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    if calendar_view == "Weekly":
                        st.caption(
                            start.strftime("%A, %d %B %Y")
                        )

                    st.markdown(f"**{schedule['title']}**")

                    st.write(
                        f"{start.strftime('%I:%M %p')} - "
                        f"{end.strftime('%I:%M %p')}"
                    )

                    if schedule["description"]:
                        st.caption(schedule["description"])

                    if schedule["task_id"]:
                        st.caption(
                            f"Linked task ID: {schedule['task_id']}"
                        )

                with col2:

                    st.caption(schedule["status"])

                    if st.button(
                        "Edit",
                        key=f"edit_schedule_{schedule['id']}",
                        use_container_width=True,
                    ):
                        st.session_state["editing_schedule_id"] = (
                            schedule["id"]
                        )
                        st.rerun()

    # ==========================================
    # CREATE ACTIVITY
    # ==========================================

    st.divider()

    st.subheader("Create Activity")

    with st.expander("Add a new calendar activity"):

        with st.form("create_schedule_form"):

            title = st.text_input(
                "Activity title",
                placeholder="e.g. Study cybersecurity",
            )

            description = st.text_area(
                "Description",
                placeholder="Describe the activity...",
            )

            task_label = st.selectbox(
                "Link to an existing task (optional)",
                options=list(task_options.keys()),
            )

            col1, col2 = st.columns(2)

            with col1:

                activity_date = st.date_input(
                    "Activity date",
                    value=today,
                    key="new_activity_date",
                )

                start_time = st.time_input(
                    "Start time",
                    value=time(9, 0),
                    key="new_activity_start",
                )

            with col2:

                end_date = st.date_input(
                    "End date",
                    value=today,
                    key="new_activity_end_date",
                )

                end_time = st.time_input(
                    "End time",
                    value=time(10, 0),
                    key="new_activity_end",
                )

            submitted = st.form_submit_button(
                "Create Activity",
                type="primary",
                use_container_width=True,
            )

        if submitted:

            start_datetime = datetime.combine(
                activity_date,
                start_time,
            )

            end_datetime = datetime.combine(
                end_date,
                end_time,
            )

            try:

                schedule_id = create_schedule(
                    title=title,
                    description=description,
                    task_id=task_options[task_label],
                    start_time=start_datetime.isoformat(),
                    end_time=end_datetime.isoformat(),
                )

                st.success(
                    f"Activity created successfully. ID: {schedule_id}"
                )

                st.rerun()

            except ValueError as error:
                st.warning(str(error))

            except Exception as error:
                st.error(f"Unable to create activity: {error}")

    # ==========================================
    # EDIT ACTIVITY
    # ==========================================

    editing_id = st.session_state.get("editing_schedule_id")

    if editing_id is not None:

        selected_schedule = next(
            (
                item for item in schedules
                if item["id"] == editing_id
            ),
            None,
        )

        # Fetch the schedule even if it is outside the selected date.
        if selected_schedule is None:

            from src.scheduling.schedule_manager import get_schedule

            selected_schedule = get_schedule(editing_id)

        if selected_schedule is not None:

            st.divider()
            st.subheader("Edit Activity")

            original_start = datetime.fromisoformat(
                selected_schedule["start_time"]
            )

            original_end = datetime.fromisoformat(
                selected_schedule["end_time"]
            )

            with st.form("edit_schedule_form"):

                edited_title = st.text_input(
                    "Activity title",
                    value=selected_schedule["title"],
                )

                edited_description = st.text_area(
                    "Description",
                    value=selected_schedule["description"] or "",
                )

                col1, col2 = st.columns(2)

                with col1:

                    edited_date = st.date_input(
                        "Activity date",
                        value=original_start.date(),
                        key="edited_activity_date",
                    )

                    edited_start = st.time_input(
                        "Start time",
                        value=original_start.time(),
                        key="edited_activity_start",
                    )

                with col2:

                    edited_end_date = st.date_input(
                        "End date",
                        value=original_end.date(),
                        key="edited_activity_end_date",
                    )

                    edited_end = st.time_input(
                        "End time",
                        value=original_end.time(),
                        key="edited_activity_end",
                    )

                edited_status = st.selectbox(
                    "Status",
                    options=[
                        "Scheduled",
                        "Completed",
                        "Cancelled",
                    ],
                    index=[
                        "Scheduled",
                        "Completed",
                        "Cancelled",
                    ].index(selected_schedule["status"]),
                )

                save_changes = st.form_submit_button(
                    "Save Changes",
                    type="primary",
                )

            if save_changes:

                try:

                    update_schedule(
                        editing_id,
                        title=edited_title,
                        description=edited_description,
                        start_time=datetime.combine(
                            edited_date,
                            edited_start,
                        ).isoformat(),
                        end_time=datetime.combine(
                            edited_end_date,
                            edited_end,
                        ).isoformat(),
                        status=edited_status,
                    )

                    st.session_state.pop(
                        "editing_schedule_id",
                        None,
                    )

                    st.success("Activity updated successfully.")
                    st.rerun()

                except ValueError as error:
                    st.warning(str(error))

                except Exception as error:
                    st.error(f"Unable to update activity: {error}")

            if st.button(
                "Delete Activity",
                type="secondary",
                key=f"delete_schedule_{editing_id}",
            ):

                try:

                    delete_schedule(editing_id)

                    st.session_state.pop(
                        "editing_schedule_id",
                        None,
                    )

                    st.success("Activity deleted successfully.")
                    st.rerun()

                except Exception as error:
                    st.error(f"Unable to delete activity: {error}")

            if st.button(
                "Cancel Editing",
                key="cancel_schedule_edit",
            ):

                st.session_state.pop(
                    "editing_schedule_id",
                    None,
                )

                st.rerun()
