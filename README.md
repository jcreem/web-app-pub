# web_app_pub

Python client library for the Nginx reverse proxy service registration API.

## Installation

```bash
pip install web-app-pub
```

For development:

```bash
pip install -e ".[dev]"
```

## Quick Start

### Register a service with a known port

```python
from web_app_pub import ProxyClient

with ProxyClient("http://127.0.0.1:8000") as client:
    service = client.register(
        port=8900,
        url_suffix="myapp",
        description="My awesome app",
        accessibility="public",
    )
    print(f"Registered at /{service.url_suffix} on port {service.port}")
```

### Let the API allocate a port for you

```python
from web_app_pub import ProxyClient

with ProxyClient("http://127.0.0.1:8000") as client:
    service = client.allocate(
        url_suffix="myapp",
        description="My awesome app",
        accessibility="private",
    )
    print(f"Allocated port {service.port}")
```

### Health check

```python
from web_app_pub import ProxyClient

with ProxyClient("http://127.0.0.1:8000") as client:
    if client.health():
        print("API is healthy")
```

### Unregister a service

```python
from web_app_pub import ProxyClient

with ProxyClient("http://127.0.0.1:8000") as client:
    client.unregister("myapp")
```

### List all services

```python
from web_app_pub import ProxyClient

with ProxyClient("http://127.0.0.1:8000") as client:
    for svc in client.list_services():
        print(f"/{svc.url_suffix} -> :{svc.port} ({svc.accessibility})")
```

### Async usage

```python
import asyncio
from web_app_pub import AsyncProxyClient

async def main():
    async with AsyncProxyClient("http://127.0.0.1:8000") as client:
        service = await client.register(
            port=8900,
            url_suffix="myapp",
            description="My app",
        )
        print(f"Registered: {service}")

asyncio.run(main())
```

## API Reference

### `ProxyClient(base_url, timeout)`

Synchronous client. Supports context manager (`with` statement).

| Method | Description |
|--------|-------------|
| `health()` | Returns `True` if the API is healthy. |
| `register(port, url_suffix, description, accessibility)` | Register a service with a known port. |
| `allocate(url_suffix, description, accessibility)` | Register a service and auto-allocate a port. |
| `unregister(url_suffix)` | Unregister a service. |
| `list_services()` | List all registered services. |
| `get_public_directory()` | Get the public directory page as HTML. |
| `get_private_directory()` | Get the private directory page as HTML. |

### `AsyncProxyClient(base_url, timeout)`

Asynchronous client. Supports async context manager (`async with` statement).

Same methods as `ProxyClient` but all return coroutines.

### `ServiceInfo`

Dataclass with fields: `port`, `url_suffix`, `description`, `accessibility`.

### `ProxyAPIError`

Exception raised on API errors. Has `status_code` and `detail` attributes.

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check src/ tests/

# Format
ruff format src/ tests/
```

## License

MIT
