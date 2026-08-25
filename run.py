"""Production entrypoint — bind 0.0.0.0 on Railway PORT (default 8080)."""

import os
import sys


def _resolve_port() -> int:
    raw = os.environ.get("PORT") or os.environ.get("RAILWAY_TCP_APPLICATION_PORT") or "8080"
    return int(raw)


def _log_env() -> None:
    keys = sorted(k for k in os.environ if "PORT" in k or k.startswith("RAILWAY_"))
    print("Environment:", flush=True)
    for key in keys:
        print(f"  {key}={os.environ[key]}", flush=True)


if __name__ == "__main__":
    port = _resolve_port()
    _log_env()
    print(f"Starting Shift Rotation API on 0.0.0.0:{port}", flush=True)

    try:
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
        raise
