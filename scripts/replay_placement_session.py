"""Read-only replay of one persisted Placement session."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import UUID

os.environ.setdefault("ENVIRONMENT", "development")

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.db import AsyncSessionLocal, close_db  # noqa: E402
from app.services.placement_audit import (  # noqa: E402
    PlacementAuditError,
    replay_placement_session,
)


async def _run(session_id: UUID) -> dict[str, object]:
    async with AsyncSessionLocal() as db:
        return await replay_placement_session(db, session_id)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-id", required=True, type=UUID)
    args = parser.parse_args()
    try:
        result = asyncio.run(_run(args.session_id))
    except PlacementAuditError as exc:
        result = {"replay_status": "unreplayable", "reason": str(exc)}
    finally:
        asyncio.run(close_db())
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0 if result.get("replay_status") in {"verified", "partial_verified"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
