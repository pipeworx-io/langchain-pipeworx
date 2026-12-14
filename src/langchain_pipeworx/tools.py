"""LangChain tools for the Pipeworx gateway (https://pipeworx.io).

Two tools, both plain REST calls to the public gateway:

* ``ask_pipeworx``  POST {base}/ask   {"question": ...}
* ``discover_tools`` GET  {base}/tools?q=...&limit=...

An API key is optional and is sent as ``X-API-Key``.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Type

import httpx
from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import BaseModel, Field

DEFAULT_BASE_URL = "https://gateway.pipeworx.io"
_USER_AGENT = "langchain-pipeworx/0.1.0"


class _Base(BaseTool):
    """Shared HTTP plumbing."""

    api_key: Optional[str] = Field(default=None, repr=False)
    base_url: str = DEFAULT_BASE_URL
    timeout: float = 60.0
    # Test hook: an httpx.BaseTransport (e.g. httpx.MockTransport).
    transport: Optional[Any] = Field(default=None, exclude=True, repr=False)

    def _request(self, method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
        headers = {"User-Agent": _USER_AGENT, "Accept": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        extra = kwargs.pop("extra_headers", None)
        if extra:
            headers.update(extra)
        with httpx.Client(
            base_url=self.base_url.rstrip("/"),
            timeout=self.timeout,
            transport=self.transport,
        ) as client:
            resp = client.request(method, path, headers=headers, **kwargs)
        try:
            data = resp.json()
        except ValueError:
            data = {"error": resp.text[:500]}
        if resp.status_code >= 400:
            msg = data.get("error") if isinstance(data, dict) else None
            raise ValueError(f"Pipeworx returned HTTP {resp.status_code}: {msg or data}")
        return data


class AskInput(BaseModel):
    question: str = Field(description="A natural-language question about public data.")


class DiscoverInput(BaseModel):
    query: str = Field(default="", description="Keywords describing the task or data needed.")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum tools to return.")


class PipeworxAskTool(_Base):
    """Ask Pipeworx a question; it routes to the right data source and returns a cited answer."""

    name: str = "ask_pipeworx"
    description: str = (
        "Ask a question in plain English and get an answer drawn from live public "
        "data sources (SEC filings, FDA, economic statistics, government records, "
        "weather, patents and more). The result is JSON including the answer and "
        "its source citations."
    )
    args_schema: Type[BaseModel] = AskInput

    def _run(self, question: str, run_manager: Any = None) -> str:
        data = self._request("POST", "/ask", json={"question": question})
        return json.dumps(data, ensure_ascii=False)


class PipeworxDiscoverTool(_Base):
    """Search the Pipeworx tool catalog."""

    name: str = "discover_tools"
    description: str = (
        "Search the Pipeworx catalog of data tools by keyword. Returns tool names, "
        "descriptions and input schemas as JSON."
    )
    args_schema: Type[BaseModel] = DiscoverInput

    def _run(self, query: str = "", limit: int = 10, run_manager: Any = None) -> str:
        data = self._request("GET", "/tools", params={"q": query, "limit": limit})
        return json.dumps(data, ensure_ascii=False)


class PipeworxToolkit(BaseToolkit):
    """Both Pipeworx tools, sharing one key and base URL."""

    api_key: Optional[str] = None
    base_url: str = DEFAULT_BASE_URL

    def get_tools(self) -> List[BaseTool]:
        kw = {"api_key": self.api_key, "base_url": self.base_url}
        return [PipeworxAskTool(**kw), PipeworxDiscoverTool(**kw)]
