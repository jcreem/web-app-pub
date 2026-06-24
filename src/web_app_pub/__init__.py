"""Python client library for the Nginx reverse proxy service registration API."""

from web_app_pub.client import ProxyAPIError, ProxyClient, ServiceInfo

__all__ = ["ProxyAPIError", "ProxyClient", "ServiceInfo"]
__version__ = "0.1.0"
