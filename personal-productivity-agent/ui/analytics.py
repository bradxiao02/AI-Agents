
import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics.analytics_manager import get_analytics_data
from ui.components import render_page_header, render_section_title


def render_metric(label, value, help_text=None):
    st.metric(
        label=label,
        value=value,
        help=help_text,
    )


def render_analytics_page():
    render_page_header(
        "Analytics",
        "Understand your productivity through real-time performance insights.",
    )

    period = st.selectbox(
        "Analysis Period",
        options=[7, 14, 30, 60, 90],
        index=2,
        format_func=lambda days: f"Last {days} days",
    )

    try:
        data = get_analytics_data(days=period)

    except Exception as error:
        st.error(f"Unable to load analytics: {error}")
        return

    tasks = data["task_statistics"]
    goals = data["goal_statistics"]
    schedules = data["schedule_statistics"]

    st.divider()

    render_section_title("Productivity Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_metric("Total Tasks", tasks["total_tasks"])

    with col2:
        render_metric("Completed", tasks["completed_tasks"])

    with col3:
        render_metric("Pending", tasks["pending_tasks"])

    with col4:
        render_metric("Overdue", tasks["overdue_tasks"])

    completion_rate = (
        round(
            tasks["completed_tasks"] / tasks["total_tasks"] * 100,
            1,
        )
        if tasks["total_tasks"] else 0
    )

    st.caption(f"Overall task completion rate: {completion_rate}%")
    st.progress(completion_rate / 100)

    st.divider()

    render_section_title("Task Performance")

    col1, col2 = st.columns(2)

    with col1:
        trend = data["completion_trend"]

        trend_df = pd.DataFrame(trend)

        fig = px.line(
            trend_df,
            x="date",
            y="completed",
            markers=True,
            title="Daily Task Completion",
            labels={
                "date": "Date",
                "completed": "Completed Tasks",
            },
        )

        fig.update_layout(
            height=350,
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        status = data["status_distribution"]

        if status:
            status_df = pd.DataFrame(status)

            fig = px.pie(
                status_df,
                names="status",
                values="task_count",
                hole=0.55,
                title="Task Status Distribution",
            )

            fig.update_layout(
                height=350,
                template="plotly_white",
                margin=dict(l=20, r=20, t=50, b=20),
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No task status data available.")

    st.divider()

    render_section_title("Priority Analysis")

    priority = data["priority_distribution"]

    if priority:
        priority_df = pd.DataFrame(priority)

        fig = px.bar(
            priority_df,
            x="priority",
            y="task_count",
            title="Tasks by Priority",
            labels={
                "priority": "Priority",
                "task_count": "Number of Tasks",
            },
            text="task_count",
        )

        fig.update_layout(
            height=350,
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No priority data available.")

    st.divider()

    render_section_title("Category Performance")

    categories = data["category_statistics"]

    if categories:
        category_df = pd.DataFrame(categories)

        fig = px.bar(
            category_df,
            x="category",
            y=["completed_tasks", "overdue_tasks"],
            barmode="group",
            title="Completed and Overdue Tasks by Category",
            labels={
                "category": "Category",
                "value": "Number of Tasks",
                "variable": "Task Status",
            },
        )

        fig.update_layout(
            height=380,
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            category_df,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No category data available yet.")

    st.divider()

    render_section_title("Goal Performance")

    col1, col2, col3 = st.columns(3)

    with col1:
        render_metric("Total Goals", goals["total_goals"])

    with col2:
        render_metric("Completed Goals", goals["completed_goals"])

    with col3:
        render_metric(
            "Average Progress",
            f"{goals['average_progress']}%",
        )

    goal_progress = data["goal_progress"]

    if goal_progress:
        goal_df = pd.DataFrame(goal_progress)

        fig = px.bar(
            goal_df,
            x="progress",
            y="title",
            orientation="h",
            color="status",
            range_x=[0, 100],
            title="Individual Goal Progress",
            labels={
                "progress": "Progress (%)",
                "title": "Goal",
                "status": "Status",
            },
        )

        fig.update_layout(
            height=max(300, len(goal_df) * 55),
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No goals available yet.")

    st.divider()

    render_section_title("Scheduling Statistics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_metric(
            "Total Activities",
            schedules["total_schedules"],
        )

    with col2:
        render_metric(
            "Scheduled",
            schedules["scheduled_activities"],
        )

    with col3:
        render_metric(
            "Completed",
            schedules["completed_activities"],
        )

    with col4:
        render_metric(
            "Scheduled Hours",
            f"{schedules['scheduled_hours']} hrs",
        )

    st.divider()

    if st.button("Refresh Analytics", use_container_width=True):
        st.rerun()
