"""Client library for the Nginx reverse proxy service registration API.

Provides a typed async and sync client for registering services, allocating ports,
unregistering, health checks, and listing services.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


class ProxyAPIError(Exception):
    """Raised when the proxy API returns an error response."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")


@dataclass
class ServiceInfo:
    """Represents a registered service."""

    port: int
    url_suffix: str
    description: str
    accessibility: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ServiceInfo:
        return cls(
            port=int(data["port"]),
            url_suffix=data["url_suffix"],
            description=data["description"],
            accessibility=data["accessibility"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "port": self.port,
            "url_suffix": self.url_suffix,
            "description": self.description,
            "accessibility": self.accessibility,
        }


class ProxyClient:
    """Synchronous client for the service registration API.

    Args:
        base_url: Base URL of the API (e.g. http://127.0.0.1:8000).
        timeout: Request timeout in seconds.
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client = httpx.Client(base_url=self._base_url, timeout=timeout)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> ProxyClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        response = self._client.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text
            raise ProxyAPIError(response.status_code, str(detail))
        return response.json()

    def health(self) -> bool:
        """Check if the API is healthy.

        Returns:
            True if the API is healthy, False otherwise.
        """
        try:
            self._request("GET", "/health")
            return True
        except (ProxyAPIError, httpx.RequestError):
            return False

    def register(
        self,
        port: int,
        url_suffix: str,
        description: str = "",
        accessibility: str = "public",
    ) -> ServiceInfo:
        """Register a service with a known port.

        Args:
            port: The port the service is running on.
            url_suffix: The URL suffix for the service (e.g. "myapp").
            description: Optional description of the service.
            accessibility: Either "public" or "private".

        Returns:
            ServiceInfo with the registered service details.

        Raises:
            ProxyAPIError: If the API returns an error (e.g. 409 conflict).
        """
        data = self._request(
            "POST",
            "/register",
            json={
                "port": port,
                "url_suffix": url_suffix,
                "description": description,
                "accessibility": accessibility,
            },
        )
        return ServiceInfo.from_dict(data)

    def allocate(
        self,
        url_suffix: str,
        description: str = "",
        accessibility: str = "public",
    ) -> ServiceInfo:
        """Register a service and let the API allocate a free port.

        Args:
            url_suffix: The URL suffix for the service (e.g. "myapp").
            description: Optional description of the service.
            accessibility: Either "public" or "private".

        Returns:
            ServiceInfo with the allocated port and registered service details.

        Raises:
            ProxyAPIError: If the API returns an error (e.g. 409 conflict).
        """
        data = self._request(
            "POST",
            "/allocate",
            json={
                "url_suffix": url_suffix,
                "description": description,
                "accessibility": accessibility,
            },
        )
        return ServiceInfo.from_dict(data)

    def unregister(self, url_suffix: str) -> dict[str, str]:
        """Unregister a service by URL suffix.

        Args:
            url_suffix: The URL suffix of the service to remove.

        Returns:
            Dict with the unregistration status.

        Raises:
            ProxyAPIError: If the service is not found (404).
        """
        return self._request("DELETE", f"/unregister/{url_suffix}")

    def list_services(self) -> list[ServiceInfo]:
        """List all registered services.

        Returns:
            List of ServiceInfo objects.
        """
        data = self._request("GET", "/services")
        return [ServiceInfo.from_dict(s) for s in data]

    def get_public_directory(self) -> str:
        """Get the public services directory page as HTML.

        Returns:
            HTML string of the public directory page.
        """
        response = self._client.get("/pubdir")
        return response.text

    def get_private_directory(self) -> str:
        """Get the private services directory page as HTML.

        Returns:
            HTML string of the private directory page.
        """
        response = self._client.get("/privatedir")
        return response.text


class AsyncProxyClient:
    """Asynchronous client for the service registration API.

    Args:
        base_url: Base URL of the API (e.g. http://127.0.0.1:8000).
        timeout: Request timeout in seconds.
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client = httpx.AsyncClient(base_url=self._base_url, timeout=timeout)

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> AsyncProxyClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        response = await self._client.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text
            raise ProxyAPIError(response.status_code, str(detail))
        return response.json()

    async def health(self) -> bool:
        """Check if the API is healthy.

        Returns:
            True if the API is healthy, False otherwise.
        """
        try:
            await self._request("GET", "/health")
            return True
        except (ProxyAPIError, httpx.RequestError):
            return False

    async def register(
        self,
        port: int,
        url_suffix: str,
        description: str = "",
        accessibility: str = "public",
    ) -> ServiceInfo:
        """Register a service with a known port.

        Args:
            port: The port the service is running on.
            url_suffix: The URL suffix for the service (e.g. "myapp").
            description: Optional description of the service.
            accessibility: Either "public" or "private".

        Returns:
            ServiceInfo with the registered service details.

        Raises:
            ProxyAPIError: If the API returns an error (e.g. 409 conflict).
        """
        data = await self._request(
            "POST",
            "/register",
            json={
                "port": port,
                "url_suffix": url_suffix,
                "description": description,
                "accessibility": accessibility,
            },
        )
        return ServiceInfo.from_dict(data)

    async def allocate(
        self,
        url_suffix: str,
        description: str = "",
        accessibility: str = "public",
    ) -> ServiceInfo:
        """Register a service and let the API allocate a free port.

        Args:
            url_suffix: The URL suffix for the service (e.g. "myapp").
            description: Optional description of the service.
            accessibility: Either "public" or "private".

        Returns:
            ServiceInfo with the allocated port and registered service details.

        Raises:
            ProxyAPIError: If the API returns an error (e.g. 409 conflict).
        """
        data = await self._request(
            "POST",
            "/allocate",
            json={
                "url_suffix": url_suffix,
                "description": description,
                "accessibility": accessibility,
            },
        )
        return ServiceInfo.from_dict(data)

    async def unregister(self, url_suffix: str) -> dict[str, str]:
        """Unregister a service by URL suffix.

        Args:
            url_suffix: The URL suffix of the service to remove.

        Returns:
            Dict with the unregistration status.

        Raises:
            ProxyAPIError: If the service is not found (404).
        """
        return await self._request("DELETE", f"/unregister/{url_suffix}")

    async def list_services(self) -> list[ServiceInfo]:
        """List all registered services.

        Returns:
            List of ServiceInfo objects.
        """
        data = await self._request("GET", "/services")
        return [ServiceInfo.from_dict(s) for s in data]

    async def get_public_directory(self) -> str:
        """Get the public services directory page as HTML.

        Returns:
            HTML string of the public directory page.
        """
        response = await self._client.get("/pubdir")
        return response.text

    async def get_private_directory(self) -> str:
        """Get the private services directory page as HTML.

        Returns:
            HTML string of the private directory page.
        """
        response = await self._client.get("/privatedir")
        return response.text
