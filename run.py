"""Production entrypoint — bind 0.0.0.0 on Railway PORT (default 8080)."""

import os
import sys
import traceback


def _resolve_port() -> int:
    for key in ("PORT", "RAILWAY_TCP_APPLICATION_PORT"):
        raw = (os.environ.get(key) or "").strip()
        if not raw:
            continue
        try:
            port = int(raw)
        except ValueError:
            print(f"WARN: ignoring invalid {key}={raw!r}", flush=True)
            continue
        if 1 <= port <= 65535:
            return port
        print(f"WARN: ignoring out-of-range {key}={port}", flush=True)
    return 8080


def _log_env() -> None:
    keys = sorted(k for k in os.environ if "PORT" in k or k.startswith("RAILWAY_"))
    print("Environment:", flush=True)
    for key in keys:
        print(f"  {key}={os.environ[key]}", flush=True)


if __name__ == "__main__":
    try:
        port = _resolve_port()
        _log_env()
        print(f"Starting Shift Rotation API on 0.0.0.0:{port}", flush=True)

        import uvicorn

        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=port,
            log_level="info",
            proxy_headers=True,
            forwarded_allow_ips="*",
        )
    except Exception:
        print("FATAL: server failed to start", flush=True)
        traceback.print_exc()
        sys.exit(1)
