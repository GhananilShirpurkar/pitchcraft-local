import httpx
import pytest

from pitchcraft.errors import ModelError
from pitchcraft.ollama_client import OllamaAdapter
from pitchcraft.schemas import Proposal


def transport_adapter(config, handler):
    adapter = OllamaAdapter(config.inference)
    adapter.client.close()
    from ollama import Client

    adapter.client = Client(
        host=config.inference.endpoint,
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
        trust_env=False,
    )
    return adapter


def test_ready_and_request(config, draft):
    import json

    def handler(request):
        assert request.url.host == "127.0.0.1"
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"model": "qwen2.5:3b"}]})
        data = json.loads(request.content)
        assert data["model"] == "qwen2.5:3b"
        assert data["format"] == Proposal.model_json_schema()
        assert data["stream"] is False and data["keep_alive"] == 0
        assert data["options"]["num_gpu"] == 0
        return httpx.Response(
            200, json={"message": {"role": "assistant", "content": json.dumps(draft)}}
        )

    with_adapter = transport_adapter(config, handler)
    assert with_adapter.check_ready() == ["qwen2.5:3b"]
    assert json.loads(with_adapter.complete([], Proposal.model_json_schema())) == draft
    with_adapter.close()


@pytest.mark.parametrize("operation", ["ready", "complete"])
@pytest.mark.parametrize("kind", ["timeout", "connection", "404", "500", "redirect"])
def test_errors_are_safe(config, operation, kind):
    def handler(request):
        if kind == "timeout":
            raise httpx.ReadTimeout("SECRET_BRIEF", request=request)
        if kind == "connection":
            raise httpx.ConnectError("SECRET_BRIEF", request=request)
        if kind == "redirect":
            return httpx.Response(307, headers={"Location": "https://example.com"})
        return httpx.Response(int(kind), text="SECRET_BRIEF")

    adapter = transport_adapter(config, handler)
    with pytest.raises(ModelError) as error:
        adapter.check_ready() if operation == "ready" else adapter.complete([], {})
    assert "SECRET_BRIEF" not in str(error.value)
    adapter.close()


def test_missing_model(config):
    adapter = transport_adapter(config, lambda r: httpx.Response(200, json={"models": []}))
    with pytest.raises(ModelError, match="not installed"):
        adapter.check_ready()
    adapter.close()


def test_ignores_proxy_and_host_environment(config, monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://example.com:8080")
    monkeypatch.setenv("OLLAMA_HOST", "https://example.com")
    monkeypatch.setenv("OLLAMA_API_KEY", "SECRET_API_KEY")
    adapter = OllamaAdapter(config.inference)
    assert adapter.client._client.base_url.host == "127.0.0.1"
    assert not adapter.client._client.follow_redirects
    assert not adapter.client._client._trust_env
    assert adapter.client._client.headers["authorization"] == "Local-only"
    adapter.close()


@pytest.mark.parametrize("operation", ["ready", "complete"])
def test_malformed_api_response(config, operation):
    adapter = transport_adapter(config, lambda r: httpx.Response(200, content=b"bad JSON"))
    with pytest.raises(ModelError, match="Invalid local API response"):
        adapter.check_ready() if operation == "ready" else adapter.complete([], {})
    adapter.close()
