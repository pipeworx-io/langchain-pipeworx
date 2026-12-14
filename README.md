# langchain-pipeworx

[LangChain](https://python.langchain.com) tools for [Pipeworx](https://pipeworx.io), an open gateway that connects AI agents to live public data (SEC filings, FDA, economic statistics, government records, weather, patents and more). Answers carry source citations.

Two tools:

| Tool | Gateway call | Purpose |
|------|--------------|---------|
| `ask_pipeworx` | `POST https://gateway.pipeworx.io/ask` | Ask a plain-English question; Pipeworx picks the data source and returns a cited answer. |
| `discover_tools` | `GET https://gateway.pipeworx.io/tools?q=&limit=` | Search the tool catalog. |

## Install

```bash
pip install langchain-pipeworx
```

## Use

```python
from langchain_pipeworx import PipeworxToolkit

tools = PipeworxToolkit().get_tools()          # anonymous works
# tools = PipeworxToolkit(api_key="pw_...").get_tools()   # optional key, sent as X-API-Key

print(tools[0].invoke({"question": "What was Apple's latest annual revenue?"}))
```

With an agent:

```python
from langchain.agents import create_agent
agent = create_agent("anthropic:claude-sonnet-4-5", PipeworxToolkit().get_tools())
```

Get a free key at https://pipeworx.io. The key is optional; set it for higher limits.

## Develop

```bash
pip install -e ".[test]"
pytest
```

Tests mock HTTP; nothing in the test suite touches the network.

## License

MIT
