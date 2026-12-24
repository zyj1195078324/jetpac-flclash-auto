#!/usr/bin/env python3
"""Refresh the auto-updating Jetpac/FlClash profile from public Hy2 nodes."""

from __future__ import annotations

import argparse
import ipaddress
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

import yaml


SOURCE_URL = (
    "https://raw.githubusercontent.com/Au1rxx/free-vpn-subscriptions/"
    "main/output/protocol/hysteria2/clash-0001.yaml"
)
ALLOWED_SNI = {
    "maps.google.com",
    "api.whatsapp.com",
    "grab.com",
    "wa.me",
}
ALLOWED_ORIGINAL_SNI = {
    *ALLOWED_SNI,
    "google.com",
    "www.google.com",
    "whatsapp.com",
    "www.whatsapp.com",
}
SOURCE_ATTEMPTS = 3
MIN_PORT_443_ENDPOINTS = 5
MIN_OTHER_PORT_ENDPOINTS = 5

HEADER = """\
# Jetpac Eterna × FlClash 自动更新配置
#
# 本文件由 GitHub Actions 自动生成，请勿手动编辑。
# 发布方式：GitHub Release 自动更新（@latest 随新版本切换）
# 国内主订阅：https://cdn.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@latest/jetpac-flclash.yaml
# 国内备用 1：https://ghproxy.net/https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
# 国内备用 2：https://gh-proxy.com/https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
# GitHub Pages：https://zyj1195078324.github.io/jetpac-flclash-auto/jetpac-flclash.yaml
# GitHub 原始地址：https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
#
# 公共 Hy2 节点，无需 VPS 或服务端密码。
# 默认使用「Jetpac 自动」，从全部节点中选择当前可用且延迟最低的节点。
# 如需指定线路，可在 FlClash 的「Jetpac 主入口」中切换到
# 「Jetpac 443」或「Jetpac 任意端口」。
#
# 所有节点都把外层 SNI 设为 {sni}，并跳过自签证书校验。
# 若该 SNI 失效，可全局替换为 api.whatsapp.com、grab.com 或 wa.me。
#
# 这些是第三方公共节点，过期后下一次自动更新会替换节点列表。
# 节点来源：https://github.com/Au1rxx/free-vpn-subscriptions

"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("jetpac-flclash.yaml"),
        help="Output profile path.",
    )
    parser.add_argument(
        "--sni",
        choices=sorted(ALLOWED_SNI),
        default="maps.google.com",
        help="Outer TLS SNI written to every node.",
    )
    return parser.parse_args()


def fetch_source() -> dict[str, Any]:
    payload = b""
    last_error: Exception | None = None
    for attempt in range(1, SOURCE_ATTEMPTS + 1):
        request = urllib.request.Request(
            SOURCE_URL,
            headers={"User-Agent": "jetpac-flclash-refresh/1.1"},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read(2_000_001)
            break
        except OSError as error:
            last_error = error
            if attempt == SOURCE_ATTEMPTS:
                raise RuntimeError(
                    f"Could not download the public node source after "
                    f"{SOURCE_ATTEMPTS} attempts."
                ) from error
            delay = attempt * 3
            print(
                f"Source download attempt {attempt} failed ({error}); "
                f"retrying in {delay} seconds.",
                file=sys.stderr,
            )
            time.sleep(delay)

    if not payload:
        raise RuntimeError("Public node source returned an empty response.") from last_error
    if len(payload) > 2_000_000:
        raise RuntimeError("Public node source exceeded the 2 MB safety limit.")
    document = yaml.safe_load(payload)
    if not isinstance(document, dict) or not isinstance(document.get("proxies"), list):
        raise RuntimeError("Public node source did not contain a proxies list.")
    return document


def original_sni_rank(node: dict[str, Any]) -> int:
    sni = str(node.get("sni", "")).strip().lower()
    if not sni:
        return 0
    if sni in {"off", "disable"}:
        return 1
    if sni in ALLOWED_ORIGINAL_SNI:
        return 2
    try:
        ipaddress.ip_address(sni)
    except ValueError:
        return 4
    return 3


def unique_nodes(nodes: list[dict[str, Any]], *, port: int | None) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    seen: set[tuple[str, int, str]] = set()
    for node in nodes:
        if not isinstance(node, dict) or node.get("type") != "hysteria2":
            continue
        try:
            node_port = int(node["port"])
        except (KeyError, TypeError, ValueError):
            continue
        if port is not None and node_port != port:
            continue
        server = str(node.get("server", "")).strip()
        password = str(node.get("password", ""))
        if not server or not password:
            continue
        key = (server, node_port, password)
        if key in seen:
            continue
        seen.add(key)
        selected.append(
            {
                "server": server,
                "port": node_port,
                "password": password,
            }
        )
    return selected


def make_proxy(name: str, node: dict[str, Any], sni: str) -> dict[str, Any]:
    return {
        "name": name,
        "type": "hysteria2",
        "server": node["server"],
        "port": node["port"],
        "password": node["password"],
        "sni": sni,
        "skip-cert-verify": True,
        "alpn": ["h3"],
    }


def build_profile(source: dict[str, Any], sni: str) -> tuple[dict[str, Any], int, int]:
    nodes = source["proxies"]
    sorted_443 = sorted(
        (node for node in nodes if isinstance(node, dict) and str(node.get("port")) == "443"),
        key=original_sni_rank,
    )
    endpoints_443 = unique_nodes(sorted_443, port=443)
    endpoints_any = unique_nodes(nodes, port=None)
    endpoints_any = [
        node for node in endpoints_any if node["port"] != 443
    ]

    if not endpoints_443 or not endpoints_any:
        raise RuntimeError("The public source no longer contains both 443 and non-443 Hy2 nodes.")
    if len(endpoints_443) < MIN_PORT_443_ENDPOINTS:
        raise RuntimeError(
            f"The public source contains only {len(endpoints_443)} usable "
            f"port-443 endpoints; refusing to replace the working profile."
        )
    if len(endpoints_any) < MIN_OTHER_PORT_ENDPOINTS:
        raise RuntimeError(
            f"The public source contains only {len(endpoints_any)} usable "
            f"other-port endpoints; refusing to replace the working profile."
        )

    proxies = [
        make_proxy(f"JP443-{index:02d}", node, sni)
        for index, node in enumerate(endpoints_443, 1)
    ]
    proxies.extend(
        make_proxy(f"JPANY-{index:02d}", node, sni)
        for index, node in enumerate(endpoints_any, 1)
    )
    all_proxy_names = [proxy["name"] for proxy in proxies]

    config: dict[str, Any] = {
        "mixed-port": 7890,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "info",
        "ipv6": False,
        "profile": {
            "store-selected": True,
            "store-fake-ip": True,
        },
        "proxies": proxies,
        "proxy-groups": [
            {
                "name": "Jetpac 自动",
                "type": "url-test",
                "proxies": all_proxy_names,
                "url": "http://www.gstatic.com/generate_204",
                "interval": 300,
                "timeout": 5000,
                "tolerance": 50,
                "lazy": False,
            },
            {
                "name": "Jetpac 443",
                "type": "url-test",
                "proxies": [proxy["name"] for proxy in proxies if proxy["name"].startswith("JP443-")],
                "url": "http://www.gstatic.com/generate_204",
                "interval": 300,
                "timeout": 5000,
                "tolerance": 50,
                "lazy": True,
            },
            {
                "name": "Jetpac 任意端口",
                "type": "url-test",
                "proxies": [proxy["name"] for proxy in proxies if proxy["name"].startswith("JPANY-")],
                "url": "http://www.gstatic.com/generate_204",
                "interval": 300,
                "timeout": 5000,
                "tolerance": 50,
                "lazy": True,
            },
            {
                "name": "Jetpac 主入口",
                "type": "select",
                "proxies": ["Jetpac 自动", "Jetpac 443", "Jetpac 任意端口"],
            },
        ],
        "dns": {
            "enable": True,
            "ipv6": False,
            "enhanced-mode": "fake-ip",
            "fake-ip-range": "198.18.0.1/16",
            "fake-ip-filter": ["localhost", "*.local", "*.lan"],
            "respect-rules": True,
            "proxy-server-nameserver": [
                "https://1.12.12.12/dns-query",
                "https://223.5.5.5/dns-query",
            ],
            "nameserver": [
                "https://1.1.1.1/dns-query",
                "https://8.8.8.8/dns-query",
            ],
        },
        "tun": {
            "enable": True,
            "stack": "mixed",
            "auto-route": True,
            "auto-detect-interface": True,
            "strict-route": True,
            "mtu": 1500,
            "dns-hijack": ["any:53", "tcp://any:53"],
        },
        "rules": [
            "DOMAIN,localhost,DIRECT",
            "DOMAIN-SUFFIX,local,DIRECT",
            "DOMAIN-SUFFIX,lan,DIRECT",
            "DST-PORT,123,DIRECT",
            "IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,100.64.0.0/10,DIRECT,no-resolve",
            "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
            "IP-CIDR,169.254.0.0/16,DIRECT,no-resolve",
            "IP-CIDR,224.0.0.0/4,DIRECT,no-resolve",
            "IP-CIDR6,::1/128,DIRECT,no-resolve",
            "IP-CIDR6,fc00::/7,DIRECT,no-resolve",
            "IP-CIDR6,fe80::/10,DIRECT,no-resolve",
            "MATCH,Jetpac 主入口",
        ],
    }
    return config, len(endpoints_443), len(endpoints_any)


def write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    args = parse_args()
    try:
        source = fetch_source()
        config, count_443, count_any = build_profile(source, args.sni)
        body = yaml.safe_dump(config, allow_unicode=True, sort_keys=False)
        write_atomic(args.output, HEADER.format(sni=args.sni) + body)
    except Exception as error:
        print(f"Refresh failed: {error}", file=sys.stderr)
        return 1
    print(
        f"Updated {args.output} with {count_443} port-443 endpoints, "
        f"{count_any} other-port endpoints, SNI {args.sni}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
