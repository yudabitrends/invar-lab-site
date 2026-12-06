#!/usr/bin/env python3
"""Report TLS certificate expiry for the site's hostnames. Needs no credentials.

  check-certs.py www.invarlab.org cn.invarlab.org [--warn-days 30] [--fail-days 15]

Connects to port 443 with normal certificate validation (never disabled) and
prints issuer and days remaining. Intended for the monthly check and for an
owner-enabled reminder; see docs/OPERATIONS.md.

Exit status: 0 = all certificates valid beyond --fail-days,
             1 = a certificate is invalid, unreachable, or expires within --fail-days.
Standard library only.
"""
from __future__ import annotations

import argparse
import socket
import ssl
import sys
from datetime import datetime, timezone


def inspect(host: str, timeout: float) -> dict:
    context = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=timeout) as raw:
        with context.wrap_socket(raw, server_hostname=host) as tls:
            cert = tls.getpeercert()
            protocol = tls.version()
    not_after = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc)
    issuer = dict(item[0] for item in cert.get("issuer", ()))
    return {
        "not_after": not_after,
        "days_left": (not_after - datetime.now(timezone.utc)).days,
        "issuer": issuer.get("organizationName") or issuer.get("commonName") or "unknown",
        "protocol": protocol,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("hosts", nargs="+")
    ap.add_argument("--warn-days", type=int, default=30)
    ap.add_argument("--fail-days", type=int, default=15)
    ap.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args(argv)
    failed = False
    for host in args.hosts:
        try:
            info = inspect(host, args.timeout)
        except Exception as exc:
            print(f"[FAIL] {host}: {exc.__class__.__name__}: {exc}")
            failed = True
            continue
        if info["days_left"] <= args.fail_days:
            level, failed = "FAIL", True
        elif info["days_left"] <= args.warn_days:
            level = "WARN"
        else:
            level = "OK"
        print(f"[{level}] {host}: expires {info['not_after']:%Y-%m-%d} ({info['days_left']} days), "
              f"issuer {info['issuer']}, {info['protocol']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
