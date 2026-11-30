
import streamlit as st

from src.ai.context_builder import get_productivity_context
from src.ai.productivity_engine import (
    prioritize_tasks,
    generate_daily_plan,
    generate_weekly_plan,
    break_down_task,
    generate_productivity_insights,
)
from src.ai.ollama_client import OllamaError
from ui.components import render_page_header


def render_ai_planner():

    render_page_header(
        "AI Planner",
        "Turn your tasks and goals into an intelligent productivity plan."
    )

    # ==========================================
    # LOAD PRODUCTIVITY CONTEXT
    # ==========================================

    try:
        context = get_productivity_context()

        tasks = context["tasks"]
        goals = context["goals"]
        summary = context["summary"]

    except Exception as error:
        st.error(f"Unable to load productivity data: {error}")
        return

    # ==========================================
    # WORKLOAD SUMMARY
    # ==========================================

    st.subheader("Your productivity snapshot")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tasks", summary["total_tasks"])
    col2.metric("Completed", summary["completed_tasks"])
    col3.metric("Overdue", summary["overdue_tasks"])
    col4.metric("Active Goals", summary["total_goals"])

    st.divider()

    # ==========================================
    # PLANNER TABS
    # ==========================================

    daily_tab, weekly_tab, priority_tab, breakdown_tab, insights_tab = st.tabs([
        "Daily Plan",
        "Weekly Plan",
        "Smart Priorities",
        "Task Breakdown",
        "Productivity Insights",
    ])

    # ==========================================
    # DAILY PLANNER
    # ==========================================

    with daily_tab:

        st.subheader("Plan your day")

        st.write(
            "Generate a realistic schedule based on your "
            "current workload and available time."
        )

        available_hours = st.slider(
            "Available working hours",
            min_value=1,
            max_value=16,
            value=8,
            key="daily_available_hours",
        )

        if st.button(
            "Generate Daily Plan",
            type="primary",
            key="generate_daily_plan",
        ):

            try:
                with st.spinner("Your AI planner is organizing your day..."):

                    result = generate_daily_plan(
                        tasks=tasks,
                        goals=goals,
                        available_minutes=available_hours * 60,
                    )

                st.session_state["daily_ai_plan"] = result

            except (OllamaError, ValueError) as error:
                st.error(str(error))

            except Exception as error:
                st.error(f"Unable to generate daily plan: {error}")

        if st.session_state.get("daily_ai_plan"):
            st.markdown("### Your Daily Plan")
            st.markdown(st.session_state["daily_ai_plan"])

    # ==========================================
    # WEEKLY PLANNER
    # ==========================================

    with weekly_tab:

        st.subheader("Plan your week")

        st.write(
            "Let AI distribute your workload across the week "
            "while considering deadlines and active goals."
        )

        if st.button(
            "Generate Weekly Plan",
            type="primary",
            key="generate_weekly_plan",
        ):

            try:
                with st.spinner("Your AI planner is building your week..."):

                    result = generate_weekly_plan(
                        tasks=tasks,
                        goals=goals,
                    )

                st.session_state["weekly_ai_plan"] = result

            except OllamaError as error:
                st.error(str(error))

            except Exception as error:
                st.error(f"Unable to generate weekly plan: {error}")

        if st.session_state.get("weekly_ai_plan"):
            st.markdown("### Your Weekly Plan")
            st.markdown(st.session_state["weekly_ai_plan"])

    # ==========================================
    # SMART PRIORITIZATION
    # ==========================================

    with priority_tab:

        st.subheader("Intelligent task prioritization")

        st.write(
            "Discover which tasks deserve your attention first."
        )

        if st.button(
            "Analyze My Tasks",
            type="primary",
            key="analyze_task_priorities",
        ):

            try:
                with st.spinner("Analyzing your tasks..."):

                    result = prioritize_tasks(tasks)

                st.session_state["priority_ai_result"] = result

            except OllamaError as error:
                st.error(str(error))

            except Exception as error:
                st.error(f"Unable to analyze tasks: {error}")

        if st.session_state.get("priority_ai_result"):
            st.markdown("### Recommended Task Priorities")
            st.markdown(st.session_state["priority_ai_result"])

    # ==========================================
    # TASK BREAKDOWN
    # ==========================================

    with breakdown_tab:

        st.subheader("Break down a task")

        st.write(
            "Turn a large task into smaller, manageable actions."
        )

        with st.form("task_breakdown_form"):

            task_title = st.text_input(
                "Task title",
                placeholder="e.g. Develop a cybersecurity application",
            )

            description = st.text_area(
                "Task description",
                placeholder="Describe what you want to accomplish...",
            )

            estimated_hours = st.number_input(
                "Estimated duration (hours)",
                min_value=0.0,
                max_value=500.0,
                value=2.0,
                step=0.5,
            )

            submitted = st.form_submit_button(
                "Break Down Task",
                type="primary",
            )

        if submitted:

            if not task_title.strip():
                st.warning("Please enter a task title.")

            else:

                try:
                    with st.spinner(
                        "Breaking your task into actionable steps..."
                    ):

                        result = break_down_task(
                            task_title=task_title,
                            description=description,
                            estimated_minutes=int(estimated_hours * 60),
                        )

                    st.session_state["breakdown_ai_result"] = result

                except (OllamaError, ValueError) as error:
                    st.error(str(error))

                except Exception as error:
                    st.error(f"Unable to break down task: {error}")

        if st.session_state.get("breakdown_ai_result"):
            st.markdown("### Your Task Breakdown")
            st.markdown(st.session_state["breakdown_ai_result"])

    # ==========================================
    # PRODUCTIVITY INSIGHTS
    # ==========================================

    with insights_tab:

        st.subheader("AI Productivity Insights")

        st.write(
            "Understand your productivity patterns, identify "
            "potential problems and discover opportunities to improve."
        )

        insight_col1, insight_col2 = st.columns(2)

        with insight_col1:
            st.metric(
                "Task Completion",
                f'{summary["completed_tasks"]}/{summary["total_tasks"]}',
            )

        with insight_col2:
            st.metric(
                "Active Goals",
                summary["total_goals"],
            )

        st.divider()

        if st.button(
            "Generate Productivity Insights",
            type="primary",
            use_container_width=True,
            key="generate_productivity_insights",
        ):

            try:
                with st.spinner(
                    "AI is analyzing your productivity data..."
                ):

                    result = generate_productivity_insights(
                        tasks=tasks,
                        goals=goals,
                    )

                st.session_state["productivity_ai_insights"] = result

            except OllamaError as error:
                st.error(str(error))

            except Exception as error:
                st.error(
                    f"Unable to generate productivity insights: {error}"
                )

        insights = st.session_state.get("productivity_ai_insights")

        if insights:

            st.markdown("### Your Productivity Analysis")
            st.markdown(insights)

        else:

            st.info(
                "Generate your first productivity analysis to receive "
                "personalized recommendations based on your tasks and goals."
            )

    # ==========================================
    # FOOTER
    # ==========================================

    st.divider()

    st.caption(
        "AI-generated plans and insights are recommendations. "
        "They do not automatically modify your tasks or schedules."
    )
