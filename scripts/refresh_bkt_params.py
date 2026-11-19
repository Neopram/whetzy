"""Recompute the per-skill BKT parameters of the whole catalogue.

BUILD-08, gap G1. `BKTModel.set_params()` was dead code: nothing ever called
it, so every skill used the same four constants. The parameters now live in
`skill_bkt_params` and the engine reads them.

This script recomputes them for every skill that has questions. It lives in
`scripts/` rather than in the content service on purpose: the content service
must not import the engine service (that boundary is enforced by
`backend/tests/unit/test_service_boundaries.py`), and the parameters belong to
the engine group.

The engine derives a skill's parameters on demand anyway (`ensure_params`, on
the production answer paths), so running this script is an optimisation and a
convenience, not a requirement: it makes the whole catalogue's priors exist
up front, which is what the calibration work wants.

    cd backend && python ../scripts/refresh_bkt_params.py --dry-run
    cd backend && python ../scripts/refresh_bkt_params.py
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from sqlalchemy import func, select  # noqa: E402

from app.core.db import AsyncSessionLocal, close_db  # noqa: E402
from app.models.bkt import SkillBKTParams  # noqa: E402
from app.services.engine.bkt_params import (  # noqa: E402
    collect_populations,
    derive_params,
)


async def _run(dry_run: bool) -> int:
    async with AsyncSessionLocal() as session:
        populations = await collect_populations(session)
        if not populations:
            print("No questions in the database: nothing to do.")
            return 0

        existing = {
            row.skill_id: row
            for row in (await session.execute(select(SkillBKTParams))).scalars().all()
        }

        written = 0
        skipped = 0
        for skill_id, population in sorted(populations.items()):
            row = existing.get(skill_id)
            if row is not None and row.source == "calibrated":
                # A calibrated row was fitted from observed answers; a prior
                # computed from the content does not get to overwrite it.
                skipped += 1
                continue
            params = derive_params(population)
            if dry_run:
                print(
                    f"{skill_id}: p_g={params.p_g:.3f} p_s={params.p_s:.3f} "
                    f"(n={population.n_questions})"
                )
                continue
            if row is None:
                row = SkillBKTParams(skill_id=skill_id)
                session.add(row)
            row.p_l0 = params.p_l0
            row.p_t = params.p_t
            row.p_g = params.p_g
            row.p_s = params.p_s
            row.p_dk_known = params.p_dk_known
            row.p_dk_unknown = params.p_dk_unknown
            row.source = "prior"
            written += 1

        if not dry_run:
            await session.commit()
            total = (
                await session.execute(select(func.count(SkillBKTParams.skill_id)))
            ).scalar_one()
            print(f"Written: {written} skills. Total rows: {total}.")
        else:
            print(f"Would write: {written} skills ({skipped} calibrated left alone).")
        return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print what would change without writing anything",
    )
    args = parser.parse_args()

    os.environ.setdefault("ENVIRONMENT", "development")

    try:
        written = asyncio.run(_run(args.dry_run))
    finally:
        asyncio.run(close_db())
    return 0 if written >= 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
