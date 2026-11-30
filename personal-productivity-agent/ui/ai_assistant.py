
import streamlit as st

from src.ai.context_builder import get_productivity_context
from src.ai.conversation_manager import (
    create_conversation,
    get_conversations,
    get_messages,
    add_message,
    update_conversation_title,
    delete_conversation,
)
from src.ai.productivity_engine import ask_productivity_question
from src.ai.ollama_client import OllamaError
from ui.components import render_page_header


def render_conversation_sidebar():
    """Render conversation history and controls."""

    conversations = get_conversations()

    if "assistant_active_conversation" not in st.session_state:
        st.session_state.assistant_active_conversation = (
            conversations[0]["id"] if conversations else None
        )

    active_id = st.session_state.assistant_active_conversation

    if active_id not in [item["id"] for item in conversations]:
        active_id = conversations[0]["id"] if conversations else None
        st.session_state.assistant_active_conversation = active_id

    with st.sidebar:
        st.divider()
        st.subheader("AI Conversations")

        if st.button(
            "+ New Conversation",
            use_container_width=True,
            key="assistant_new_conversation",
        ):
            new_id = create_conversation()

            st.session_state.assistant_active_conversation = new_id

            st.rerun()

        st.markdown("---")

        if conversations:
            for conversation in conversations:

                conversation_id = conversation["id"]
                title = conversation["title"]

                is_active = conversation_id == active_id

                if st.button(
                    title,
                    key=f"assistant_select_{conversation_id}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state.assistant_active_conversation = (
                        conversation_id
                    )
                    st.rerun()

            st.markdown("---")

            if st.button(
                "Delete Current Conversation",
                use_container_width=True,
                key="assistant_delete_current",
            ):
                delete_conversation(active_id)

                remaining = get_conversations()

                new_active_id = (
                    remaining[0]["id"] if remaining else None
                )

                st.session_state.assistant_active_conversation = (
                    new_active_id
                )

                st.rerun()

            selected_conversation = next(
                (
                    item for item in conversations
                    if item["id"] == active_id
                ),
                None,
            )

            if selected_conversation:
                st.caption(
                    f'{selected_conversation["message_count"]} messages'
                )

        else:
            st.caption("No conversations yet.")

    return st.session_state.assistant_active_conversation


def render_productivity_snapshot(summary):

    st.markdown("### Your productivity snapshot")

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        ("Total Tasks", summary["total_tasks"]),
        ("Completed", summary["completed_tasks"]),
        ("In Progress", summary["in_progress_tasks"]),
        ("Overdue", summary["overdue_tasks"]),
    ]

    for column, (label, value) in zip(
        [col1, col2, col3, col4],
        metrics,
    ):
        with column:
            st.metric(label, value)


def render_ai_assistant():

    render_page_header(
        "AI Assistant",
        "Your intelligent productivity companion. "
        "Ask questions, analyze your workload and organize your goals.",
    )

    try:
        active_id = render_conversation_sidebar()

        # Automatically create a conversation if none exists.
        if active_id is None:
            active_id = create_conversation()
            st.session_state.assistant_active_conversation = active_id
            st.rerun()

        context = get_productivity_context()

        tasks = context["tasks"]
        goals = context["goals"]
        summary = context["summary"]

        render_productivity_snapshot(summary)

        st.divider()

        messages = get_messages(active_id)

        # Welcome screen and suggested prompts.
        if not messages:

            st.markdown("### How can I help you today?")

            st.write(
                "I can help you organize your tasks, "
                "prioritize deadlines and plan your productivity."
            )

            suggestions = [
                "Create a daily productivity plan for me.",
                "Which tasks should I prioritize?",
                "Analyze my current workload.",
                "How can I improve my productivity?",
            ]

            suggestion_columns = st.columns(2)

            for index, suggestion in enumerate(suggestions):

                with suggestion_columns[index % 2]:

                    if st.button(
                        suggestion,
                        key=f"assistant_suggestion_{index}",
                        use_container_width=True,
                    ):
                        st.session_state.assistant_suggested_prompt = (
                            suggestion
                        )
                        st.rerun()

        # Display conversation history.
        for message in messages:

            with st.chat_message(message["role"]):

                st.markdown(message["content"])

        # Handle suggested prompts.
        suggested_prompt = st.session_state.pop(
            "assistant_suggested_prompt",
            None,
        )

        user_prompt = st.chat_input(
            "Ask anything about your productivity..."
        )

        if suggested_prompt:
            user_prompt = suggested_prompt

        if user_prompt:

            # Save the user's message.
            add_message(
                active_id,
                "user",
                user_prompt,
            )

            # Set conversation title from the first message.
            if not messages:

                title = user_prompt.strip()

                if len(title) > 40:
                    title = title[:37] + "..."

                update_conversation_title(
                    active_id,
                    title,
                )

            # Retrieve recent conversation history.
            previous_messages = get_messages(active_id)

            recent_history = previous_messages[-10:]

            conversation_history = "\n".join(
                f'{message["role"]}: {message["content"]}'
                for message in recent_history[:-1]
            )

            if conversation_history:

                question = (
                    f"Previous conversation:\n"
                    f"{conversation_history}\n\n"
                    f"Current question:\n{user_prompt}"
                )

            else:
                question = user_prompt

            # Generate AI response.
            with st.chat_message("assistant"):

                with st.spinner("Thinking..."):

                    try:

                        response = ask_productivity_question(
                            question,
                            tasks,
                            goals,
                        )

                        st.markdown(response)

                        add_message(
                            active_id,
                            "assistant",
                            response,
                        )

                    except OllamaError as error:

                        st.error(
                            f"AI service error: {error}"
                        )

                    except Exception as error:

                        st.error(
                            f"Something went wrong: {error}"
                        )

            st.rerun()

    except Exception as error:

        st.error(
            f"Unable to load the AI Assistant: {error}"
        )
