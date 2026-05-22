# Production launcher wiring. `frontend.app.create_app(router=...)` is the
# framework-level factory (accepts a pre-built Router and adds nothing
# host-specific); this module owns the deployment-level choice of *which
# adapters are runnable on this host right now*.
#
# Gemini is deliberately excluded: gemini-cli was retired and its
# announced replacement (Antigravity CLI) doesn't run on `moon` (the
# marble-server chroot — see docs/DEPLOYMENT.md). When/if Antigravity is
# runnable, swap the relevant line below — no other code changes
# required, and no new toml schema is needed.
#
# Why this is a module and not a `freeloader.toml` knob: AGENT.md §
# "Scope discipline" disallows config knobs that don't serve a PLAN.md
# principle, and JOURNAL `4.4_config_schema` (2026-04-25) closed the
# per-provider toml surface. A named factory keeps the deployment-level
# adapter choice visible in code, in one place, and diffable — without
# re-opening either of those decisions.
from __future__ import annotations

from fastapi import FastAPI

from freeloader.adapters.claude import ClaudeAdapter
from freeloader.adapters.codex import CodexAdapter
from freeloader.config import load_router_config, resolve_data_dir
from freeloader.frontend.app import create_app
from freeloader.lifecycle import purge_cli_state
from freeloader.router import Router


def create_default_app() -> FastAPI:
    """Parameterless factory for `uvicorn --factory`. Wires the adapters
    that work on the canonical deployment host (Claude + Codex), runs
    `purge_cli_state` to clear orphaned per-conversation CLI state from
    any prior crash (PLAN decision #16: "no session persistence across
    FreelOAder restarts"), and applies operator-tuned thresholds from
    `freeloader.toml`."""
    purge_cli_state(resolve_data_dir())
    router = Router(
        claude=ClaudeAdapter(),
        codex=CodexAdapter(),
        **load_router_config(),
    )
    return create_app(router=router)
