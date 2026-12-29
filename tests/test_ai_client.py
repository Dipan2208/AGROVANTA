import asyncio
from types import SimpleNamespace

import pytest

from backend.ai.client import (
    AIAuthenticationError,
    AIConfigurationError,
    AIQuotaError,
    AITimeoutError,
    EmptyAIResponseError,
    IncompleteAIResponseError,
    GeminiTextClient,
    SafetyBlockedAIResponseError,
)
from google.genai import errors


class FakeModels:
    def __init__(self, response_text="Test AI response"):
        self.response_text = response_text
        self.last_request = None

    async def generate_content(self, **kwargs):
        self.last_request = kwargs
        return SimpleNamespace(
            text=self.response_text,
            candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name="STOP"))],
        )

    async def generate_content_stream(self, **kwargs):
        self.last_request = kwargs

        async def chunks():
            yield SimpleNamespace(
                text="Streamed answer",
                candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name="STOP"))],
            )

        return chunks()


class FakeAIO:
    def __init__(self, response_text="Test AI response"):
        self.models = FakeModels(response_text)
        self.closed = False

    async def aclose(self):
        self.closed = True


class FakeGemini:
    def __init__(self, response_text="Test AI response"):
        self.aio = FakeAIO(response_text)


def test_missing_api_key_raises_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    with pytest.raises(AIConfigurationError):
        GeminiTextClient()


def test_missing_model_raises_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    with pytest.raises(AIConfigurationError):
        GeminiTextClient()


def test_generate_image_response_uses_inline_image_bytes():
    fake_client = FakeGemini("Visual crop response")
    client = GeminiTextClient(
        api_key="test-key",
        model="test-model",
        client=fake_client,
    )

    answer = asyncio.run(
        client.generate_image_response(
            instructions="Screen the plant image conservatively.",
            user_input="The leaf has spots.",
            image_bytes=b"image-data",
            mime_type="image/jpeg",
        )
    )

    assert answer == "Visual crop response"
    request = fake_client.aio.models.last_request
    assert request["model"] == "test-model"
    assert len(request["contents"]) == 1


def test_generate_text_uses_gemini_api():
    fake_client = FakeGemini()

    client = GeminiTextClient(
        api_key="test-key",
        model="test-model",
        client=fake_client,
    )

    answer = asyncio.run(
        client.generate_text(
            instructions="Answer clearly.",
            user_input="What is crop rotation?",
        )
    )

    request = fake_client.aio.models.last_request

    assert answer == "Test AI response"
    assert request["model"] == "test-model"
    assert request["contents"] == "What is crop rotation?"
    assert request["config"].system_instruction == "Answer clearly."
    assert request["config"].max_output_tokens == 1800
    assert request["config"].temperature == 0.45
    assert request["config"].candidate_count == 1


def test_empty_response_raises_error():
    fake_client = FakeGemini(response_text="   ")

    client = GeminiTextClient(
        api_key="test-key",
        model="test-model",
        client=fake_client,
    )

    with pytest.raises(EmptyAIResponseError):
        asyncio.run(
            client.generate_text(
                instructions="Answer clearly.",
                user_input="Test question",
            )
        )


def test_close_closes_client():
    fake_client = FakeGemini()

    client = GeminiTextClient(
        api_key="test-key",
        model="test-model",
        client=fake_client,
    )

    asyncio.run(client.close())

    assert fake_client.aio.closed is True


def test_max_token_finish_reason_is_distinguished():
    fake_client = FakeGemini()
    fake_client.aio.models.generate_content = async_generate_with_reason("MAX_TOKENS")
    client = GeminiTextClient(api_key="test-key", model="test-model", client=fake_client)

    with pytest.raises(IncompleteAIResponseError):
        asyncio.run(client.generate_text(instructions="Answer.", user_input="Question"))


def test_provider_safety_finish_reason_is_distinguished():
    fake_client = FakeGemini()
    fake_client.aio.models.generate_content = async_generate_with_reason("SAFETY")
    client = GeminiTextClient(api_key="test-key", model="test-model", client=fake_client)

    with pytest.raises(SafetyBlockedAIResponseError):
        asyncio.run(client.generate_text(instructions="Answer.", user_input="Question"))


def async_generate_with_reason(reason):
    async def generate(**kwargs):
        return SimpleNamespace(
            text="Partial answer",
            candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name=reason))],
        )

    return generate


def test_quota_and_authentication_errors_are_distinguished():
    for status, expected in ((429, AIQuotaError), (401, AIAuthenticationError)):
        fake_client = FakeGemini()

        async def fail(**kwargs):
            raise errors.APIError(status, {"error": {"message": "safe test error"}})

        fake_client.aio.models.generate_content = fail
        client = GeminiTextClient(api_key="test-key", model="test-model", client=fake_client)
        with pytest.raises(expected):
            asyncio.run(client.generate_text(instructions="Answer.", user_input="Question"))


def test_timeout_is_distinguished():
    fake_client = FakeGemini()

    async def fail(**kwargs):
        raise TimeoutError("test timeout")

    fake_client.aio.models.generate_content = fail
    client = GeminiTextClient(api_key="test-key", model="test-model", client=fake_client)
    with pytest.raises(AITimeoutError):
        asyncio.run(client.generate_text(instructions="Answer.", user_input="Question"))


def test_native_stream_returns_chunks_and_passes_conversation_history():
    fake_client = FakeGemini()
    client = GeminiTextClient(api_key="test-key", model="test-model", client=fake_client)

    async def collect():
        return [chunk async for chunk in client.generate_text_stream(
            instructions="Answer.",
            user_input="Give an example using rice.",
            conversation_history=[
                {"role": "user", "content": "Why do plants need sunlight?"},
                {"role": "assistant", "content": "For photosynthesis."},
            ],
        )]

    assert asyncio.run(collect()) == ["Streamed answer"]
    request = fake_client.aio.models.last_request
    assert request["contents"][0].role == "user"
    assert request["contents"][1].role == "model"
    assert request["contents"][2].role == "user"
