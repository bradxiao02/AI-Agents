
import pytest

from src.ai.conversation_manager import (
    create_conversation,
    get_conversations,
    get_messages,
    add_message,
    update_conversation_title,
    delete_conversation,
)


def test_create_conversation():
    conversation_id = create_conversation()

    assert conversation_id is not None
    assert conversation_id > 0


def test_add_and_retrieve_messages():
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Help me plan my day.")
    add_message(conversation_id, "assistant", "Let's organize your tasks.")

    messages = get_messages(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_get_conversations():
    conversation_id = create_conversation("Test Chat")

    conversations = get_conversations()

    assert any(
        item["id"] == conversation_id
        for item in conversations
    )


def test_update_conversation_title():
    conversation_id = create_conversation()

    result = update_conversation_title(
        conversation_id,
        "Productivity Discussion",
    )

    assert result is True

    conversations = get_conversations()

    conversation = next(
        item for item in conversations
        if item["id"] == conversation_id
    )

    assert conversation["title"] == "Productivity Discussion"


def test_delete_conversation():
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Test message")

    result = delete_conversation(conversation_id)

    assert result is True
    assert get_messages(conversation_id) == []


def test_invalid_message_role():
    conversation_id = create_conversation()

    with pytest.raises(ValueError):
        add_message(conversation_id, "invalid", "Test")


def test_empty_message():
    conversation_id = create_conversation()

    with pytest.raises(ValueError):
        add_message(conversation_id, "user", "   ")
