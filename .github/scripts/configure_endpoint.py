#!/usr/bin/env python3
"""Apply a validated HENDY game-server endpoint to the Unity product config."""
from __future__ import annotations
import argparse, ipaddress, json, re, sys
from pathlib import Path

HOST_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")

def validate_host(raw: str) -> str:
    host = raw.strip().rstrip(".")
    if not host:
        raise ValueError("Set server_host in workflow_dispatch or the HENDY_SERVER_HOST repository variable.")
    if ":" in host or host.lower() in {"localhost", "localhost.localdomain"}:
        raise ValueError("Use a real DNS hostname or IPv4 address; localhost and IPv6 are not supported for this NRO client.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if address.version != 4 or address.is_loopback or address.is_unspecified or address.is_multicast:
            raise ValueError("Use a non-loopback IPv4 address or DNS hostname for release builds.")
        return str(address)
    if re.fullmatch(r"\d+(?:\.\d+){3}", host):
        raise ValueError("Malformed IPv4 address.")
    if len(host) > 253 or "." not in host or any(not HOST_LABEL.fullmatch(label) for label in host.split(".")):
        raise ValueError("server_host must be a fully-qualified DNS hostname or IPv4 address.")
    return host

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()
    try:
        host = validate_host(args.host)
        if not 1 <= args.port <= 65535:
            raise ValueError("server_port must be between 1 and 65535.")
        config_path = args.project / "Assets" / "Resources" / "HendyProductConfig.json"
        if not config_path.is_file():
            raise FileNotFoundError(f"Unity product config is missing: {config_path}")
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("HendyProductConfig.json must contain a JSON object.")
        name = str(config.get("serverName") or config.get("productName") or "NRO HENDY").strip()
        language, priority = int(config.get("serverLanguage", 0)), int(config.get("serverPriority", 0))
        config["serverHost"], config["serverPort"] = host, args.port
        config["serverList"] = f"{name}:{host}:{args.port}:{language},{priority},0"
        config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Configured NRO-HENDY endpoint: {host}:{args.port} (server name: {name})")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
