from datetime import UTC, datetime
from time import monotonic
from uuid import uuid4

import httpx2

from app.services import chat


def test_selected_messages_use_only_owned_selections_and_bounded_plain_text(monkeypatch):
    class Database:
        def scalars(self, statement):
            assert "chat_selections.owner_id" in str(statement)
            return ["spaces/allowed"]

    calls = []

    def serve(request):
        calls.append(request.url.path)
        assert request.url.path == "/v1/spaces/allowed/messages"
        assert request.url.params["pageSize"] == "5"
        assert request.url.params["orderBy"] == "createTime DESC"
        assert "createTime >" in request.url.params["filter"]
        assert request.url.params["showDeleted"] == "false"
        return httpx2.Response(
            200,
            json={
                "messages": [
                    {
                        "name": "spaces/allowed/messages/first",
                        "text": "<script>hostile</script>" + "x" * 300,
                        "createTime": datetime.now(UTC).isoformat(),
                        "sender": {"displayName": "Pessoa"},
                    },
                    {"name": "spaces/other/messages/foreign", "text": "Outra conversa"},
                ]
            },
        )

    owner = uuid4()
    with httpx2.Client(transport=httpx2.MockTransport(serve)) as client:
        messages, detail = chat.selected_messages(
            Database(), client, "fixture", owner, monotonic() + 4
        )
    assert len(messages) == 1 and len(messages[0]["subject"]) == 240
    assert messages[0]["chat_space"] == "spaces/allowed" and messages[0]["source"] == "chat"
    assert calls == ["/v1/spaces/allowed/messages"] and "1 conversa" in detail


def test_no_selection_never_reads_google():
    class Database:
        def scalars(self, statement):
            return []

    def unexpected(request):
        raise AssertionError("Nenhuma conversa foi selecionada")

    with httpx2.Client(transport=httpx2.MockTransport(unexpected)) as client:
        messages, detail = chat.selected_messages(
            Database(), client, "fixture", uuid4(), monotonic() + 4
        )
    assert messages == [] and "Selecione" in detail


def test_unavailable_conversation_does_not_hide_other_selected_messages():
    class Database:
        def scalars(self, statement):
            return ["spaces/unavailable", "spaces/available"]

    def serve(request):
        if "unavailable" in request.url.path:
            return httpx2.Response(403, json={"error": "private"})
        return httpx2.Response(200, json={"messages": []})

    with httpx2.Client(transport=httpx2.MockTransport(serve)) as client:
        messages, detail = chat.selected_messages(
            Database(), client, "fixture", uuid4(), monotonic() + 4
        )
    assert messages == [] and "1 conversa(s) indisponível" in detail
