"""freeloader.server.create_default_app — the parameterless factory the
uvicorn `--factory` entrypoint targets in production.

Two contracts the deployment depends on:
  1. The active adapter pool is exactly {claude, codex} — Gemini is
     deliberately omitted (gemini-cli retired; Antigravity not runnable
     on `moon`). If the Router falls through to its default-ClaudeAdapter
     branch, only `freeloader/claude` would advertise on /v1/models and
     the deployment would be silently down a provider.
  2. `purge_cli_state(<data_dir>)` runs at factory time so a tmux-service
     respawn doesn't leak the previous boot's cli-state subdirs (PLAN
     decision #16; no session persistence across restarts).
"""

from __future__ import annotations

from pathlib import Path

import freeloader.server as server_mod
from freeloader.adapters.claude import ClaudeAdapter
from freeloader.adapters.codex import CodexAdapter


def test_create_default_app_wires_claude_and_codex_only() -> None:
    app = server_mod.create_default_app()
    # Same access pattern as frontend/app.py:115 — the /v1/models handler
    # reads r._adapters to advertise providers.
    router = app.state  # type: ignore[unused-ignore]
    # FastAPI doesn't expose the router on app.state; reach in via the
    # known route closure instead. /v1/models is the canonical surface,
    # but for a direct contract test we use the test client.
    from fastapi.testclient import TestClient

    client = TestClient(app)
    body = client.get("/v1/models").json()
    ids = sorted(m["id"] for m in body["data"])
    assert ids == [
        "freeloader/auto",
        "freeloader/claude",
        "freeloader/codex",
    ], f"unexpected providers advertised: {ids!r}"
    # Suppress unused-import lint for the type-only references.
    _ = (router, ClaudeAdapter, CodexAdapter)


def test_create_default_app_runs_purge(monkeypatch, tmp_path: Path) -> None:
    # Pin data_dir so the assertion has a known target. resolve_data_dir
    # honors FREELOADER_DATA_DIR first, before XDG and home fallbacks
    # (config.py:29-31).
    monkeypatch.setenv("FREELOADER_DATA_DIR", str(tmp_path))

    recorded: list[Path] = []

    def fake_purge(p: Path) -> None:
        recorded.append(Path(p))

    # Patch at the import site in server.py, not at the source — the
    # module already bound the name at import time.
    monkeypatch.setattr(server_mod, "purge_cli_state", fake_purge)

    server_mod.create_default_app()

    assert recorded == [tmp_path], (
        f"purge_cli_state should be called once with the resolved "
        f"data_dir; got {recorded!r}"
    )
