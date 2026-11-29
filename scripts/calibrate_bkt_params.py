"""Calibrate one skill's BKT p_l0/p_t from held-out practice sequences.

Dry-run is the default. Use --promote only after reviewing the holdout report.
    cd backend && python ../scripts/calibrate_bkt_params.py --skill-id sk010101
    cd backend && python ../scripts/calibrate_bkt_params.py --skill-id sk010101 --promote
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.db import AsyncSessionLocal, close_db  # noqa: E402
from app.services.engine.bkt_calibration import calibrate_skill  # noqa: E402


async def _run(skill_id: str, promote: bool) -> dict:
    async with AsyncSessionLocal() as session:
        result = await calibrate_skill(session, skill_id, promote=promote)
        if promote and result.get("promoted"):
            await session.commit()
        else:
            await session.rollback()
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-id", required=True, help="exact skill ID to calibrate")
    parser.add_argument(
        "--promote",
        action="store_true",
        help="persist only if the minimum sample and holdout-improvement gates pass",
    )
    args = parser.parse_args()
    os.environ.setdefault("ENVIRONMENT", "development")
    try:
        result = asyncio.run(_run(args.skill_id, args.promote))
    finally:
        asyncio.run(close_db())
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("status") in {"accepted", "insufficient_data"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
