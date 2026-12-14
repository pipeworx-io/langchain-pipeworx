import json

import httpx
import pytest

from langchain_pipeworx import PipeworxAskTool, PipeworxDiscoverTool, PipeworxToolkit


def make(handler):
    return httpx.MockTransport(handler)


def test_ask_posts_question_and_returns_json():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        seen["key"] = request.headers.get("x-api-key")
        return httpx.Response(200, json={"answer": "42", "citations": [{"source": "x"}]})

    tool = PipeworxAskTool(transport=make(handler))
    out = json.loads(tool.invoke({"question": "meaning of life"}))
    assert seen["method"] == "POST"
    assert seen["url"] == "https://gateway.pipeworx.io/ask"
    assert seen["body"] == {"question": "meaning of life"}
    assert seen["key"] is None
    assert out["answer"] == "42"


def test_api_key_sent_as_x_api_key():
    seen = {}

    def handler(request):
        seen["key"] = request.headers.get("x-api-key")
        return httpx.Response(200, json={"ok": True})

    PipeworxAskTool(api_key="pw_test", transport=make(handler)).invoke({"question": "q"})
    assert seen["key"] == "pw_test"


def test_discover_sends_query_and_limit():
    seen = {}

    def handler(request):
        seen["method"] = request.method
        seen["params"] = dict(request.url.params)
        return httpx.Response(200, json={"count": 1, "tools": [{"name": "weather_get_forecast"}]})

    tool = PipeworxDiscoverTool(transport=make(handler))
    out = json.loads(tool.invoke({"query": "weather", "limit": 3}))
    assert seen["method"] == "GET"
    assert seen["params"] == {"q": "weather", "limit": "3"}
    assert out["tools"][0]["name"] == "weather_get_forecast"


def test_http_error_raises():
    tool = PipeworxAskTool(transport=make(lambda r: httpx.Response(429, json={"error": "rate limited"})))
    with pytest.raises(Exception) as exc:
        tool.invoke({"question": "q"})
    assert "429" in str(exc.value)


def test_toolkit_returns_both_tools():
    names = {t.name for t in PipeworxToolkit(api_key="k").get_tools()}
    assert names == {"ask_pipeworx", "discover_tools"}
