"""Unit tests for the ProxyClient and AsyncProxyClient."""

from __future__ import annotations

import httpx
import pytest
import respx

from web_app_pub.client import AsyncProxyClient, ProxyAPIError, ProxyClient, ServiceInfo

BASE_URL = "http://127.0.0.1:8000"


# ---------------------------------------------------------------------------
# ServiceInfo
# ---------------------------------------------------------------------------


class TestServiceInfo:
    def test_from_dict(self) -> None:
        data = {
            "port": 8900,
            "url_suffix": "rot13",
            "description": "A rot13 encryptor",
            "accessibility": "public",
        }
        svc = ServiceInfo.from_dict(data)
        assert svc.port == 8900
        assert svc.url_suffix == "rot13"
        assert svc.description == "A rot13 encryptor"
        assert svc.accessibility == "public"

    def test_to_dict(self) -> None:
        svc = ServiceInfo(port=8900, url_suffix="rot13", description="test", accessibility="public")
        d = svc.to_dict()
        assert d == {
            "port": 8900,
            "url_suffix": "rot13",
            "description": "test",
            "accessibility": "public",
        }

    def test_roundtrip(self) -> None:
        svc = ServiceInfo(port=10000, url_suffix="hello", description="world", accessibility="private")
        assert ServiceInfo.from_dict(svc.to_dict()) == svc


# ---------------------------------------------------------------------------
# ProxyClient (sync)
# ---------------------------------------------------------------------------


class TestProxyClient:
    @respx.mock
    def test_health_ok(self) -> None:
        respx.get(f"{BASE_URL}/health").mock(return_value=httpx.Response(200, json={"status": "ok"}))
        with ProxyClient(BASE_URL) as client:
            assert client.health() is True

    @respx.mock
    def test_health_fail(self) -> None:
        respx.get(f"{BASE_URL}/health").mock(side_effect=httpx.ConnectError("refused"))
        with ProxyClient(BASE_URL) as client:
            assert client.health() is False

    @respx.mock
    def test_register(self) -> None:
        respx.post(f"{BASE_URL}/register").mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": "registered",
                    "port": 8900,
                    "url_suffix": "rot13",
                    "description": "test",
                    "accessibility": "public",
                },
            )
        )
        with ProxyClient(BASE_URL) as client:
            svc = client.register(port=8900, url_suffix="rot13", description="test", accessibility="public")
            assert svc.port == 8900
            assert svc.url_suffix == "rot13"

    @respx.mock
    def test_register_conflict(self) -> None:
        respx.post(f"{BASE_URL}/register").mock(
            return_value=httpx.Response(409, json={"detail": "Service 'rot13' already registered"})
        )
        with ProxyClient(BASE_URL) as client:
            with pytest.raises(ProxyAPIError) as exc_info:
                client.register(port=8900, url_suffix="rot13")
            assert exc_info.value.status_code == 409
            assert "already registered" in exc_info.value.detail

    @respx.mock
    def test_allocate(self) -> None:
        respx.post(f"{BASE_URL}/allocate").mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": "allocated",
                    "port": 10000,
                    "url_suffix": "hello",
                    "description": "test",
                    "accessibility": "private",
                },
            )
        )
        with ProxyClient(BASE_URL) as client:
            svc = client.allocate(url_suffix="hello", description="test", accessibility="private")
            assert svc.port == 10000
            assert svc.url_suffix == "hello"

    @respx.mock
    def test_unregister(self) -> None:
        respx.delete(f"{BASE_URL}/unregister/rot13").mock(
            return_value=httpx.Response(200, json={"status": "unregistered", "url_suffix": "rot13"})
        )
        with ProxyClient(BASE_URL) as client:
            result = client.unregister("rot13")
            assert result["status"] == "unregistered"

    @respx.mock
    def test_unregister_not_found(self) -> None:
        respx.delete(f"{BASE_URL}/unregister/missing").mock(
            return_value=httpx.Response(404, json={"detail": "Service 'missing' not found"})
        )
        with ProxyClient(BASE_URL) as client:
            with pytest.raises(ProxyAPIError) as exc_info:
                client.unregister("missing")
            assert exc_info.value.status_code == 404

    @respx.mock
    def test_list_services(self) -> None:
        respx.get(f"{BASE_URL}/services").mock(
            return_value=httpx.Response(
                200,
                json=[
                    {"port": 8900, "url_suffix": "rot13", "description": "test", "accessibility": "public"},
                    {"port": 10000, "url_suffix": "hello", "description": "world", "accessibility": "private"},
                ],
            )
        )
        with ProxyClient(BASE_URL) as client:
            services = client.list_services()
            assert len(services) == 2
            assert services[0].url_suffix == "rot13"
            assert services[1].url_suffix == "hello"

    @respx.mock
    def test_list_services_empty(self) -> None:
        respx.get(f"{BASE_URL}/services").mock(return_value=httpx.Response(200, json=[]))
        with ProxyClient(BASE_URL) as client:
            assert client.list_services() == []

    @respx.mock
    def test_get_public_directory(self) -> None:
        respx.get(f"{BASE_URL}/pubdir").mock(return_value=httpx.Response(200, text="<html>Public</html>"))
        with ProxyClient(BASE_URL) as client:
            html = client.get_public_directory()
            assert "Public" in html

    @respx.mock
    def test_get_private_directory(self) -> None:
        respx.get(f"{BASE_URL}/privatedir").mock(return_value=httpx.Response(200, text="<html>Private</html>"))
        with ProxyClient(BASE_URL) as client:
            html = client.get_private_directory()
            assert "Private" in html


# ---------------------------------------------------------------------------
# AsyncProxyClient
# ---------------------------------------------------------------------------


class TestAsyncProxyClient:
    @respx.mock
    @pytest.mark.asyncio
    async def test_health_ok(self) -> None:
        respx.get(f"{BASE_URL}/health").mock(return_value=httpx.Response(200, json={"status": "ok"}))
        async with AsyncProxyClient(BASE_URL) as client:
            assert await client.health() is True

    @respx.mock
    @pytest.mark.asyncio
    async def test_register(self) -> None:
        respx.post(f"{BASE_URL}/register").mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": "registered",
                    "port": 8900,
                    "url_suffix": "rot13",
                    "description": "test",
                    "accessibility": "public",
                },
            )
        )
        async with AsyncProxyClient(BASE_URL) as client:
            svc = await client.register(port=8900, url_suffix="rot13", description="test")
            assert svc.port == 8900

    @respx.mock
    @pytest.mark.asyncio
    async def test_allocate(self) -> None:
        respx.post(f"{BASE_URL}/allocate").mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": "allocated",
                    "port": 10000,
                    "url_suffix": "hello",
                    "description": "test",
                    "accessibility": "public",
                },
            )
        )
        async with AsyncProxyClient(BASE_URL) as client:
            svc = await client.allocate(url_suffix="hello", description="test")
            assert svc.port == 10000

    @respx.mock
    @pytest.mark.asyncio
    async def test_unregister(self) -> None:
        respx.delete(f"{BASE_URL}/unregister/rot13").mock(
            return_value=httpx.Response(200, json={"status": "unregistered", "url_suffix": "rot13"})
        )
        async with AsyncProxyClient(BASE_URL) as client:
            result = await client.unregister("rot13")
            assert result["status"] == "unregistered"

    @respx.mock
    @pytest.mark.asyncio
    async def test_list_services(self) -> None:
        respx.get(f"{BASE_URL}/services").mock(
            return_value=httpx.Response(
                200,
                json=[{"port": 8900, "url_suffix": "rot13", "description": "test", "accessibility": "public"}],
            )
        )
        async with AsyncProxyClient(BASE_URL) as client:
            services = await client.list_services()
            assert len(services) == 1
            assert services[0].url_suffix == "rot13"
