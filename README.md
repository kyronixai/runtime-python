# kyronix-runtime

Official Python Runtime SDK for **Kyronix** (`v1.2.0`).

## Install

From PyPI (once published):
```bash
pip install kyronix-runtime
```

Or directly from a public GitHub repo:
```bash
pip install "git+https://github.com/kyronixai/runtime-python.git"
```

## Quickstart

```python
from kyronix_runtime import Kyronix

ky = Kyronix(api_key="kyr_...")
res = ky.run_custom_agent(
    agent_id="your-agent-id",
    input="Summarize the latest logs",
    response_type="json",  # 'kml' (default) or 'json'
)
print(res.response)
```
