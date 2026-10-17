"""Strict loopback parsing, without DNS resolution or substring host matching."""

import ipaddress
import re
from urllib.parse import urlsplit


def local_endpoint(value: str) -> str:
    if not isinstance(value, str) or len(value) > 200 or any(c.isspace() for c in value):
        raise ValueError("Use an HTTP(S) loopback URL, e.g. http://127.0.0.1:11434")
    if any(c in value for c in ("\\", "%", "?", "#")):
        raise ValueError("Endpoint must not contain escapes, queries or fragments")
    try:
        url = urlsplit(value)
        host, port = url.hostname, url.port
        if url.scheme not in {"http", "https"} or not host or url.username is not None:
            raise ValueError
        if url.password is not None or url.path not in {"", "/"}:
            raise ValueError
        if host.lower() == "localhost":
            host = "127.0.0.1"  # Pin the address; never trust hosts-file/DNS overrides.
        authority_pattern = (
            r"\[[^]\s]+\](?::[0-9]+)?" if ":" in host else r"[A-Za-z0-9.]+(?::[0-9]+)?"
        )
        if not re.fullmatch(authority_pattern, url.netloc):
            raise ValueError
        address = ipaddress.ip_address(host)
        if not address.is_loopback or getattr(address, "ipv4_mapped", None) is not None:
            raise ValueError
        port = port if port is not None else (443 if url.scheme == "https" else 80)
        if not 1 <= port <= 65535 or url.netloc.endswith(":"):
            raise ValueError
    except ValueError:
        raise ValueError(
            "Only literal loopback IPs or localhost with a valid port are allowed"
        ) from None
    authority = f"[{address.compressed}]" if address.version == 6 else address.compressed
    return f"{url.scheme}://{authority}:{port}"


def local_model(value: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) > 100
        or not re.fullmatch(r"(?:[a-zA-Z0-9_-]+/)?[a-zA-Z0-9_.-]+(?::[a-zA-Z0-9_.-]+)?", value)
    ):
        raise ValueError("Use a local Ollama model identifier")
    if "cloud" in value.lower() or "://" in value or ".." in value:
        raise ValueError("Cloud model identifiers are disabled; use qwen2.5:3b")
    # Registry-qualified names can mask remote services; namespaces without dots are allowed.
    if "." in value.split("/")[0] and "/" in value:
        raise ValueError("Registry-qualified model identifiers are disabled")
    return value
