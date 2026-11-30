
import streamlit as st
import pandas as pd

from datetime import date

from src.tasks.task_manager import (
    create_task,
    get_tasks,
    get_task,
    get_categories,
    update_task,
    update_task_status,
    delete_task,
    PRIORITIES,
    STATUSES,
)

from ui.components import (
    render_page_header,
    render_empty_state,
)


# ==========================================
# CATEGORY HELPERS
# ==========================================

def category_options(categories):
    """Build category dropdown options."""

    return [None] + [category["id"] for category in categories]


def category_label(category_id, categories):
    """Return a readable category label."""

    if category_id is None:
        return "Uncategorized"

    for category in categories:
        if category["id"] == category_id:
            return category["name"]

    return "Uncategorized"


# ==========================================
# CREATE TASK
# ==========================================

def render_create_task(categories):

    st.subheader("Create a new task")
    st.caption("Add an activity to your productivity workspace.")

    with st.form("create_task_form", clear_on_submit=True):

        title = st.text_input(
            "Task title *",
            placeholder="e.g. Complete cybersecurity research",
        )

        description = st.text_area(
            "Description",
            placeholder="Add details about this task...",
            height=100,
        )

        col1, col2 = st.columns(2)

        with col1:

            priority = st.selectbox(
                "Priority",
                PRIORITIES,
                index=1,
            )

            status = st.selectbox(
                "Status",
                STATUSES,
                index=0,
            )

            category_id = st.selectbox(
                "Category",
                category_options(categories),
                format_func=lambda value: category_label(
                    value,
                    categories,
                ),
            )

        with col2:

            start_enabled = st.checkbox(
                "Set a start date",
                value=False,
            )

            start_date = st.date_input(
                "Start date",
                value=date.today(),
                disabled=not start_enabled,
            )

            due_enabled = st.checkbox(
                "Set a deadline",
                value=True,
            )

            due_date = st.date_input(
                "Due date",
                value=date.today(),
                disabled=not due_enabled,
            )

        estimated_minutes = st.number_input(
            "Estimated duration (minutes)",
            min_value=0,
            max_value=100000,
            value=60,
            step=15,
        )

        submitted = st.form_submit_button(
            "Create Task",
            use_container_width=True,
            type="primary",
        )

        if submitted:

            try:

                task_id = create_task(
                    title=title,
                    description=description,
                    category_id=category_id,
                    priority=priority,
                    status=status,
                    start_date=start_date if start_enabled else None,
                    due_date=due_date if due_enabled else None,
                    estimated_minutes=(
                        int(estimated_minutes)
                        if estimated_minutes > 0
                        else None
                    ),
                )

                st.success(
                    f"Task #{task_id} created successfully."
                )

                st.rerun()

            except Exception as error:
                st.error(str(error))


# ==========================================
# TASK FILTERS
# ==========================================

def render_task_filters(categories):

    st.subheader("Your tasks")

    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:

        search = st.text_input(
            "Search tasks",
            placeholder="Search by title or description...",
            key="task_search",
        )

    with col2:

        status = st.selectbox(
            "Filter by status",
            ["All"] + STATUSES,
            key="task_status_filter",
        )

    with col3:

        priority = st.selectbox(
            "Filter by priority",
            ["All"] + PRIORITIES,
            key="task_priority_filter",
        )

    col4, col5 = st.columns(2)

    with col4:

        category_id = st.selectbox(
            "Filter by category",
            category_options(categories),
            format_func=lambda value: category_label(
                value,
                categories,
            ),
            key="task_category_filter",
        )

    with col5:

        sort_by = st.selectbox(
            "Sort tasks by",
            ["due_date", "priority", "created_at", "title"],
            format_func=lambda value: {
                "due_date": "Deadline",
                "priority": "Priority",
                "created_at": "Date created",
                "title": "Title",
            }[value],
            key="task_sort_filter",
        )

    return search, status, priority, category_id, sort_by


# ==========================================
# TASK LIST
# ==========================================

def render_task_list(categories):

    (
        search,
        status,
        priority,
        category_id,
        sort_by,
    ) = render_task_filters(categories)

    tasks = get_tasks(
        search=search,
        status=status,
        priority=priority,
        category_id=category_id,
        sort_by=sort_by,
    )

    if not tasks:

        render_empty_state(
            "No tasks found",
            "Try changing your filters or create a new task.",
        )

        return

    dataframe = pd.DataFrame(
        [
            {
                "ID": task["id"],
                "Task": task["title"],
                "Category": task["category_name"] or "Uncategorized",
                "Priority": task["priority"],
                "Status": task["status"],
                "Deadline": task["due_date"] or "Not set",
                "Duration (min)": (
                    task["estimated_minutes"]
                    if task["estimated_minutes"] is not None
                    else "-"
                ),
            }
            for task in tasks
        ]
    )

    st.caption(f"{len(tasks)} task(s) found")

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ID": st.column_config.NumberColumn(
                "ID",
                format="%d",
            ),
            "Priority": st.column_config.TextColumn(
                "Priority",
            ),
            "Status": st.column_config.TextColumn(
                "Status",
            ),
        },
    )


# ==========================================
# EDIT AND MANAGE TASKS
# ==========================================

def render_edit_task(categories):

    st.subheader("Manage an existing task")

    tasks = get_tasks()

    if not tasks:

        st.info("Create a task before using task management.")
        return

    task_options = {
        task["id"]: f'#{task["id"]} — {task["title"]}'
        for task in tasks
    }

    selected_id = st.selectbox(
        "Select a task",
        list(task_options.keys()),
        format_func=lambda value: task_options[value],
        key="edit_task_selector",
    )

    # Clear an old deletion confirmation when selection changes.
    if st.session_state.get("confirm_task_deletion") != selected_id:
        st.session_state.pop("confirm_task_deletion", None)

    task = get_task(selected_id)

    if not task:

        st.warning("This task no longer exists.")
        return

    # ======================================
    # EDIT FORM
    # ======================================

    with st.form(f"edit_task_form_{selected_id}"):

        title = st.text_input(
            "Task title",
            value=task["title"],
            key=f"edit_title_{selected_id}",
        )

        description = st.text_area(
            "Description",
            value=task["description"] or "",
            height=100,
            key=f"edit_description_{selected_id}",
        )

        col1, col2 = st.columns(2)

        with col1:

            priority = st.selectbox(
                "Priority",
                PRIORITIES,
                index=PRIORITIES.index(task["priority"]),
                key=f"edit_priority_{selected_id}",
            )

            status = st.selectbox(
                "Status",
                STATUSES,
                index=STATUSES.index(task["status"]),
                key=f"edit_status_{selected_id}",
            )

            available_categories = category_options(categories)

            current_category = (
                task["category_id"]
                if task["category_id"] in available_categories
                else None
            )

            category_id = st.selectbox(
                "Category",
                available_categories,
                index=available_categories.index(current_category),
                format_func=lambda value: category_label(
                    value,
                    categories,
                ),
                key=f"edit_category_{selected_id}",
            )

        with col2:

            has_start = bool(task["start_date"])
            has_due = bool(task["due_date"])

            start_enabled = st.checkbox(
                "Set a start date",
                value=has_start,
                key=f"edit_start_enabled_{selected_id}",
            )

            start_date = st.date_input(
                "Start date",
                value=(
                    date.fromisoformat(task["start_date"])
                    if has_start
                    else date.today()
                ),
                disabled=not start_enabled,
                key=f"edit_start_date_{selected_id}",
            )

            due_enabled = st.checkbox(
                "Set a deadline",
                value=has_due,
                key=f"edit_due_enabled_{selected_id}",
            )

            due_date = st.date_input(
                "Due date",
                value=(
                    date.fromisoformat(task["due_date"])
                    if has_due
                    else date.today()
                ),
                disabled=not due_enabled,
                key=f"edit_due_date_{selected_id}",
            )

        estimated_minutes = st.number_input(
            "Estimated duration (minutes)",
            min_value=0,
            max_value=100000,
            value=int(task["estimated_minutes"] or 0),
            step=15,
            key=f"edit_duration_{selected_id}",
        )

        submitted = st.form_submit_button(
            "Save Changes",
            use_container_width=True,
            type="primary",
        )

        if submitted:

            try:

                update_task(
                    task_id=selected_id,
                    title=title,
                    description=description,
                    category_id=category_id,
                    priority=priority,
                    status=status,
                    start_date=start_date if start_enabled else None,
                    due_date=due_date if due_enabled else None,
                    estimated_minutes=(
                        int(estimated_minutes)
                        if estimated_minutes > 0
                        else None
                    ),
                )

                st.success("Task updated successfully.")
                st.rerun()

            except Exception as error:
                st.error(str(error))

    st.divider()

    # ======================================
    # QUICK ACTIONS
    # ======================================

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Mark as Completed",
            use_container_width=True,
            disabled=task["status"] == "Completed",
            key=f"complete_task_{selected_id}",
        ):

            try:

                update_task_status(selected_id, "Completed")

                st.success("Task completed.")
                st.rerun()

            except Exception as error:
                st.error(str(error))

    with col2:

        if st.button(
            "Delete Task",
            use_container_width=True,
            type="secondary",
            key=f"delete_task_{selected_id}",
        ):

            st.session_state["confirm_task_deletion"] = selected_id

    # ======================================
    # DELETE CONFIRMATION
    # ======================================

    if st.session_state.get("confirm_task_deletion") == selected_id:

        st.warning(
            "Are you sure you want to permanently delete this task?"
        )

        confirm_col, cancel_col = st.columns(2)

        with confirm_col:

            if st.button(
                "Yes, delete task",
                type="primary",
                use_container_width=True,
                key=f"confirm_delete_{selected_id}",
            ):

                try:

                    delete_task(selected_id)

                    st.session_state.pop(
                        "confirm_task_deletion",
                        None,
                    )

                    st.success("Task deleted.")
                    st.rerun()

                except Exception as error:
                    st.error(str(error))

        with cancel_col:

            if st.button(
                "Cancel",
                use_container_width=True,
                key=f"cancel_delete_{selected_id}",
            ):

                st.session_state.pop(
                    "confirm_task_deletion",
                    None,
                )

                st.rerun()


# ==========================================
# MAIN TASK MANAGEMENT PAGE
# ==========================================

def render_tasks_page():
    """Main task management page."""

    render_page_header(
        "My Tasks",
        "Organize your work, manage priorities and stay on track.",
    )

    categories = get_categories()

    create_tab, list_tab, manage_tab = st.tabs(
        [
            "Create Task",
            "All Tasks",
            "Manage Tasks",
        ]
    )

    with create_tab:
        render_create_task(categories)

    with list_tab:
        render_task_list(categories)

    with manage_tab:
        render_edit_task(categories)
