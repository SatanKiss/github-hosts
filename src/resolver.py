"""Resolve domains to the best IP using multiple DNS sources and TCP probing."""

from __future__ import annotations

import asyncio
import concurrent.futures
import ipaddress
import socket
import sys
import time
from dataclasses import dataclass
from typing import Any

import requests

PING_TIMEOUT_SEC = 1.0
HTTPS_PORT = 443
TCP_PROBES = 3
DISCARD_IPS = {"1.0.1.1", "1.2.1.1", "127.0.0.1", "0.0.0.0", "::1", "::"}

DOH_SERVERS = [
    ("https://dns.alidns.com/resolve", "alidns"),
    ("https://doh.pub/dns-query", "dnspod"),
    ("https://1.1.1.1/dns-query", "cloudflare-doh"),
    ("https://dns.google/resolve", "google-doh"),
]

DNS_SERVER_LIST = [
    "223.5.5.5",          # AliDNS IPv4
    "223.6.6.6",
    "2400:3200::1",       # AliDNS IPv6
    "2400:3200:baba::1",
    "119.29.29.29",       # DNSPod IPv4
    "2402:4e00::",        # DNSPod IPv6
    "180.76.76.76",       # Baidu DNS IPv4
    "2400:da00::6666",    # Baidu DNS IPv6
    "114.114.114.114",    # 114DNS
    "1.1.1.1",
    "8.8.8.8",            # Google DNS
    "4.4.4.4",            # Google DNS
]


@dataclass
class ResolveResult:
    domain: str
    ip: str | None
    latency_ms: float | None
    source: str
    candidates: list[str]


_ping_cache: dict[str, float] = {}


def _is_ip(value: str) -> bool:
    """Filter out CNAME targets / non-IP data."""
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def tcp_latency_ms(ip: str, port: int = HTTPS_PORT, timeout: float = PING_TIMEOUT_SEC) -> float:
    """Measure TCP connect latency (ms). Returns timeout*1000 on failure."""
    if ip in _ping_cache:
        return _ping_cache[ip]
    latencies: list[float] = []
    for _ in range(TCP_PROBES):
        try:
            start = time.perf_counter()
            with socket.create_connection((ip, port), timeout=timeout):
                latencies.append((time.perf_counter() - start) * 1000)
        except Exception:
            latencies.append(timeout * 1000)
    latencies.sort()
    median = latencies[len(latencies) // 2]
    _ping_cache[ip] = median
    return median


def _query_doh(domain: str, session: requests.Session, qtype: str) -> list[tuple[str, str]]:
    """Query a single record type (A or AAAA) via DoH JSON API."""
    # DNS wire type: A=1, AAAA=28
    expected_type = 1 if qtype.upper() == "A" else 28
    results: list[tuple[str, str]] = []
    for url, name in DOH_SERVERS:
        try:
            resp = session.get(
                url,
                params={"name": domain, "type": qtype},
                headers={"Accept": "application/dns-json"},
                timeout=5,
            )
            data = resp.json()
            if data.get("Status") == 0 and data.get("Answer"):
                for ans in data["Answer"]:
                    if ans.get("type") == expected_type and ans.get("data"):
                        ip = ans["data"]
                        if _is_ip(ip):
                            results.append((ip, f"doh:{name}"))
        except Exception:
            continue
    return results


def get_ips_from_doh(domain: str, session: requests.Session) -> list[tuple[str, str]]:
    return _query_doh(domain, session, "A")


def get_ips_from_doh_ipv6(domain: str, session: requests.Session) -> list[tuple[str, str]]:
    return _query_doh(domain, session, "AAAA")


def _windows_event_loop_policy() -> None:
    if sys.platform == "win32":
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception:
            pass


async def get_ips_from_dns(domain: str) -> list[tuple[str, str]]:
    """Query A and AAAA records via UDP DNS using aiodns if available."""
    try:
        import aiodns  # type: ignore
    except Exception:
        # Fallback to system resolver (IPv4 + IPv6)
        results: list[tuple[str, str]] = []
        try:
            infos = socket.getaddrinfo(
                domain, None, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM
            )
            for info in infos:
                family, ip = info[0], info[4][0]
                if not _is_ip(ip):
                    continue
                src = "system:v6" if family == socket.AF_INET6 else "system:v4"
                results.append((ip, src))
        except Exception:
            pass
        return results

    resolver = aiodns.DNSResolver()
    resolver.nameservers = DNS_SERVER_LIST
    results: list[tuple[str, str]] = []

    async def _query(qtype: str, src: str) -> None:
        try:
            answers = await resolver.query(domain, qtype)
        except Exception:
            return
        if not isinstance(answers, list):
            answers = [answers]
        for a in answers:
            ip = getattr(a, "host", None)
            if ip and _is_ip(ip):
                results.append((ip, src))

    await asyncio.gather(
        _query("A", "dns:udp:v4"),
        _query("AAAA", "dns:udp:v6"),
    )
    return results


def _run_async(coro: Any) -> Any:
    _windows_event_loop_policy()
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        # No running loop: safe to use asyncio.run
        return asyncio.run(coro)
    # Already inside a running loop (unusual for this sync entry point);
    # run the coroutine in a dedicated thread with its own loop.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


def resolve_best_ip(domain: str, session: requests.Session) -> ResolveResult:
    candidates: list[tuple[str, str]] = []
    candidates.extend(get_ips_from_doh(domain, session))
    candidates.extend(get_ips_from_doh_ipv6(domain, session))
    candidates.extend(_run_async(get_ips_from_dns(domain)))

    # Dedupe while preserving source preference order; keep all sources for debug.
    seen: set[str] = set()
    unique_ips: list[str] = []
    for ip, _src in candidates:
        if ip in DISCARD_IPS:
            continue
        if ip not in seen:
            seen.add(ip)
            unique_ips.append(ip)

    if not unique_ips:
        return ResolveResult(domain=domain, ip=None, latency_ms=None, source="none", candidates=[])

    timeout_ms = PING_TIMEOUT_SEC * 1000
    scored: list[tuple[float, str]] = [(tcp_latency_ms(ip), ip) for ip in unique_ips]
    scored.sort(key=lambda x: x[0])

    reachable = [(lat, ip) for lat, ip in scored if lat < timeout_ms]
    if not reachable:
        return ResolveResult(
            domain=domain,
            ip=None,
            latency_ms=None,
            source="timeout",
            candidates=unique_ips,
        )

    best_latency, best_ip = reachable[0]

    source = "mixed"
    for ip, src in candidates:
        if ip == best_ip:
            source = src
            break

    return ResolveResult(
        domain=domain,
        ip=best_ip,
        latency_ms=round(best_latency, 2),
        source=source,
        candidates=unique_ips,
    )