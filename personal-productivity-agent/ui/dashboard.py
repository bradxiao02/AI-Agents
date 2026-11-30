
import streamlit as st
import pandas as pd
import plotly.express as px
import html

from datetime import datetime, date

from database.operations import fetch_all, get_table_counts

from ui.components import (
    render_metric_card,
    render_section_title,
    render_empty_state,
)


def safe(value):
    """Escape database content before inserting it into HTML."""
    return html.escape(str(value or ""))


def get_greeting():
    hour = datetime.now().hour

    if hour < 12:
        return "Good morning"

    if hour < 17:
        return "Good afternoon"

    return "Good evening"


def get_dashboard_statistics():
    """Retrieve task statistics from the database."""

    today = date.today().isoformat()

    tasks = fetch_all(
        "SELECT * FROM tasks"
    )

    total_tasks = len(tasks)

    completed_tasks = sum(
        1 for task in tasks
        if task["status"] == "Completed"
    )

    pending_tasks = sum(
        1 for task in tasks
        if task["status"] == "Pending"
    )

    overdue_tasks = sum(
        1 for task in tasks
        if task["due_date"]
        and task["due_date"] < today
        and task["status"] not in ("Completed", "Cancelled")
    )

    return {
        "total": total_tasks,
        "completed": completed_tasks,
        "pending": pending_tasks,
        "overdue": overdue_tasks,
    }


def render_greeting():
    st.html(
        f"""
        <div class="welcome-section">
            <div class="welcome-text">
                <h2>{get_greeting()}, welcome back.</h2>
                <p>
                    Here's an overview of your productivity today.
                </p>
            </div>
        </div>
        """
    )


def render_task_metrics():
    """Display task overview cards."""

    stats = get_dashboard_statistics()

    columns = st.columns(4)

    metrics = [
        ("TOTAL TASKS", stats["total"], "▤", "All your tasks"),
        ("COMPLETED", stats["completed"], "✓", "Successfully finished"),
        ("PENDING", stats["pending"], "◷", "Waiting to be completed"),
        ("OVERDUE", stats["overdue"], "!", "Past their deadlines"),
    ]

    for column, metric in zip(columns, metrics):
        with column:
            render_metric_card(
                label=metric[0],
                value=metric[1],
                icon=metric[2],
                description=metric[3],
            )


def render_productivity_chart():
    """Display task completion distribution."""

    tasks = fetch_all(
        """
        SELECT status, COUNT(*) AS total
        FROM tasks
        GROUP BY status
        """
    )

    if not tasks:
        render_empty_state(
            "No productivity data yet",
            "Create your first task to start tracking your progress."
        )
        return

    dataframe = pd.DataFrame(
        [
            {
                "Status": task["status"],
                "Tasks": task["total"],
            }
            for task in tasks
        ]
    )

    figure = px.pie(
        dataframe,
        names="Status",
        values="Tasks",
        hole=0.68,
        color="Status",
        color_discrete_map={
            "Completed": "#10B981",
            "Pending": "#94A3B8",
            "In Progress": "#3B82F6",
            "Cancelled": "#EF4444",
        },
    )

    figure.update_layout(
        showlegend=True,
        margin=dict(l=10, r=10, t=20, b=10),
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            y=-0.15,
            x=0.5,
            xanchor="center",
        ),
    )

    figure.update_traces(
        textposition="inside",
        textinfo="percent",
        hole=0.68,
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    stats = get_dashboard_statistics()

    completion_rate = (
        round(
            stats["completed"] / stats["total"] * 100
        )
        if stats["total"] > 0
        else 0
    )

    st.markdown(
        f"**Overall completion:** {completion_rate}%"
    )


def render_recent_tasks():
    """Display the five highest-priority active tasks."""

    tasks = fetch_all(
        """
        SELECT
            tasks.*,
            categories.name AS category_name
        FROM tasks
        LEFT JOIN categories
            ON tasks.category_id = categories.id
        WHERE tasks.status NOT IN ('Completed', 'Cancelled')
        ORDER BY
            CASE tasks.priority
                WHEN 'Critical' THEN 1
                WHEN 'High' THEN 2
                WHEN 'Medium' THEN 3
                WHEN 'Low' THEN 4
                ELSE 5
            END,
            tasks.due_date ASC
        LIMIT 5
        """
    )

    if not tasks:
        render_empty_state(
            "You're all caught up",
            "No active tasks. Add a task to get started."
        )
        return

    for task in tasks:
        title = safe(task["title"])
        priority = safe(task["priority"])
        status = safe(task["status"])
        category = safe(task["category_name"] or "Uncategorized")
        due_date = safe(task["due_date"] or "No deadline")

        priority_class = priority.lower()

        st.html(
            f"""
            <div class="task-card">
                <div class="task-card-content">
                    <div class="task-title">
                        {title}
                    </div>

                    <div class="task-meta">
                        <span>{category}</span>
                        <span>Due: {due_date}</span>
                    </div>
                </div>

                <div class="task-card-right">
                    <span class="priority-badge {priority_class}">
                        {priority}
                    </span>

                    <span class="task-status">
                        {status}
                    </span>
                </div>
            </div>
            """
        )


def render_active_goals():
    """Display active goals and their progress."""

    goals = fetch_all(
        """
        SELECT *
        FROM goals
        WHERE status = 'Active'
        ORDER BY target_date ASC
        LIMIT 4
        """
    )

    if not goals:
        render_empty_state(
            "No active goals",
            "Create a goal to start tracking your progress."
        )
        return

    for goal in goals:
        title = safe(goal["title"])
        progress = max(
            0,
            min(100, int(goal["progress"] or 0))
        )
        target_date = safe(
            goal["target_date"] or "No target date"
        )

        st.html(
            f"""
            <div class="goal-card">
                <div class="goal-header">
                    <strong>{title}</strong>
                    <span>{progress}%</span>
                </div>

                <div class="goal-progress-track">
                    <div
                        class="goal-progress-fill"
                        style="width: {progress}%;">
                    </div>
                </div>

                <div class="goal-footer">
                    Target: {target_date}
                </div>
            </div>
            """
        )


def render_upcoming_activities():
    """Display upcoming scheduled activities."""

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    activities = fetch_all(
        """
        SELECT *
        FROM schedules
        WHERE start_time >= ?
        AND status != 'Cancelled'
        ORDER BY start_time ASC
        LIMIT 5
        """,
        (now,),
    )

    if not activities:
        render_empty_state(
            "Nothing scheduled",
            "Your upcoming activities will appear here."
        )
        return

    for activity in activities:
        title = safe(activity["title"])
        start_time = safe(activity["start_time"])
        end_time = safe(activity["end_time"] or "")
        status = safe(activity["status"])

        st.html(
            f"""
            <div class="activity-card">
                <div class="activity-indicator"></div>

                <div class="activity-content">
                    <strong>{title}</strong>

                    <div class="activity-time">
                        {start_time}
                        {f" — {end_time}" if end_time else ""}
                    </div>
                </div>

                <span class="activity-status">
                    {status}
                </span>
            </div>
            """
        )


def render_dashboard():
    """Main dashboard entry point."""

    render_greeting()

    st.write("")

    render_task_metrics()

    st.write("")

    left_column, right_column = st.columns(
        [1.15, 0.85],
        gap="large",
    )

    with left_column:
        render_section_title("Productivity overview")
        render_productivity_chart()

        st.write("")

        render_section_title("Priority tasks")
        render_recent_tasks()

    with right_column:
        render_section_title("Active goals")
        render_active_goals()

        st.write("")

        render_section_title("Upcoming activities")
        render_upcoming_activities()
