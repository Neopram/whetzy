"""Leagues, badges, and daily missions business logic."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Literal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.mastery import mastered_clause
from app.models.content import Module, Skill
from app.models.economy import Referral
from app.models.gamification import Badge, League, LeagueEntry, Mission, UserMission
from app.models.session import Response, StudySession
from app.models.user import User, UserBadge, UserSkillState
from app.schemas.gamification import (
    BadgeRead,
    LeagueHistoryEntry,
    LeagueRead,
    LeagueStandingEntry,
    LeagueStandingsResponse,
    MissionRead,
    UserBadgeWithDetail,
    UserMissionRead,
)
from app.services import lesson_gate
from app.services.blocklist import blocked_user_ids

PROMOTION_ZONE_SIZE = 5
DEMOTION_ZONE_SIZE = 5
MIN_LEAGUE_SIZE_FOR_ZONES = 10
DEFAULT_DAILY_MISSION_COUNT = 3

Movement = Literal["promoted", "demoted", "stayed"]


def week_start_of(d: date) -> date:
    """Monday of the ISO week containing `d`."""
    return d - timedelta(days=d.weekday())


async def _lowest_tier_league(db: AsyncSession) -> League | None:
    result = await db.execute(select(League).order_by(League.min_xp.asc()).limit(1))
    return result.scalar_one_or_none()


async def _tiers_in_order(db: AsyncSession) -> list[League]:
    result = await db.execute(select(League).order_by(League.min_xp.asc()))
    return list(result.scalars().all())


async def _movement(db: AsyncSession, prev: LeagueEntry) -> Movement:
    """Cómo acabó `prev` en su liga y semana: «promoted», «demoted» o «stayed».

    Mismas reglas que las zonas que se pintan (`get_current_standings`): solo con
    `MIN_LEAGUE_SIZE_FOR_ZONES` miembros o más, sin contar a quien salió de las
    ligas. Rango = 1 + quienes sacaron estrictamente más XP, y lo mismo por abajo:
    un empate en la frontera no castiga a nadie.
    """
    same_cohort = (
        LeagueEntry.league_id == prev.league_id,
        LeagueEntry.week_start == prev.week_start,
        User.leagues_opt_out.is_(False),
    )

    async def count(*extra: ColumnElement[bool]) -> int:
        q = select(func.count()).select_from(LeagueEntry).join(User, User.id == LeagueEntry.user_id)
        return int((await db.execute(q.where(*same_cohort, *extra))).scalar_one())

    if await count() < MIN_LEAGUE_SIZE_FOR_ZONES:
        return "stayed"
    if await count(LeagueEntry.xp_earned > prev.xp_earned) < PROMOTION_ZONE_SIZE:
        return "promoted"
    if await count(LeagueEntry.xp_earned < prev.xp_earned) < DEMOTION_ZONE_SIZE:
        return "demoted"
    return "stayed"


async def _league_after(db: AsyncSession, prev: LeagueEntry, movement: Movement) -> str:
    tiers = await _tiers_in_order(db)
    ids = [t.id for t in tiers]
    if prev.league_id not in ids:
        return prev.league_id
    i = ids.index(prev.league_id)
    if movement == "promoted":
        i = min(i + 1, len(ids) - 1)
    elif movement == "demoted":
        i = max(i - 1, 0)
    return ids[i]


async def last_week_movement(db: AsyncSession, user: User, week: date) -> Movement | None:
    """El movimiento que llevó a `user` a su liga de `week`; None si no viene de la semana
    inmediatamente anterior (primera semana, o vuelta tras semanas fuera)."""
    prev = (
        await db.execute(
            select(LeagueEntry).where(
                LeagueEntry.user_id == user.id, LeagueEntry.week_start == week - timedelta(weeks=1)
            )
        )
    ).scalar_one_or_none()
    return await _movement(db, prev) if prev is not None else None


async def get_or_create_current_entry(db: AsyncSession, user: User) -> LeagueEntry | None:
    today_week = week_start_of(date.today())

    result = await db.execute(
        select(LeagueEntry).where(
            LeagueEntry.user_id == user.id, LeagueEntry.week_start == today_week
        )
    )
    entry = result.scalar_one_or_none()
    if entry is not None:
        return entry

    # La liga de la semana anterior, con su ascenso o descenso aplicado
    # (2026-10-21; antes se copiaba tal cual y las zonas no hacían nada). Si la
    # última semana jugada no es la inmediatamente anterior, se retoma esa liga.
    # Sin semanas previas, el nivel más bajo.
    prev_result = await db.execute(
        select(LeagueEntry)
        .where(LeagueEntry.user_id == user.id, LeagueEntry.week_start < today_week)
        .order_by(LeagueEntry.week_start.desc())
        .limit(1)
    )
    prev_entry = prev_result.scalar_one_or_none()
    league_id = prev_entry.league_id if prev_entry else None
    if prev_entry is not None and prev_entry.week_start == today_week - timedelta(weeks=1):
        league_id = await _league_after(db, prev_entry, await _movement(db, prev_entry))

    if league_id is None:
        league = await _lowest_tier_league(db)
        if league is None:
            return None
        league_id = league.id

    # Two requests can reach this point for the same learner/week at once.
    # A SELECT followed by ORM flush is not atomic: the losing request raises
    # uq_league_entry and leaves an unhandled IntegrityError in the API logs.
    # Use the database uniqueness constraint as the concurrency arbiter and
    # then read the winner's row. PostgreSQL is production; SQLite is used by
    # the unit suite.
    dialect = db.get_bind().dialect.name
    values = {
        "user_id": user.id,
        "league_id": league_id,
        "week_start": today_week,
        "xp_earned": 0,
    }
    if dialect == "postgresql":
        statement = pg_insert(LeagueEntry).values(**values).on_conflict_do_nothing(
            constraint="uq_league_entry"
        )
    elif dialect == "sqlite":
        statement = sqlite_insert(LeagueEntry).values(**values).on_conflict_do_nothing(
            index_elements=["user_id", "league_id", "week_start"]
        )
    else:
        raise RuntimeError(f"unsupported database dialect for atomic league entry: {dialect}")

    await db.execute(statement)
    entry_result = await db.execute(
        select(LeagueEntry).where(
            LeagueEntry.user_id == user.id,
            LeagueEntry.league_id == league_id,
            LeagueEntry.week_start == today_week,
        )
    )
    entry = entry_result.scalar_one_or_none()
    if entry is None:
        raise RuntimeError("league entry insert-or-select did not produce a row")
    return entry


async def _opted_out_view(db: AsyncSession, user: User) -> LeagueStandingsResponse | None:
    """Lo que ve quien salió de las ligas: su última liga (o la primera), sin
    clasificación. Volver a entrar la retoma desde ahí."""
    prev = await db.execute(
        select(League)
        .join(LeagueEntry, LeagueEntry.league_id == League.id)
        .where(LeagueEntry.user_id == user.id)
        .order_by(LeagueEntry.week_start.desc())
        .limit(1)
    )
    league = prev.scalar_one_or_none() or await _lowest_tier_league(db)
    if league is None:
        return None
    return LeagueStandingsResponse(
        league=LeagueRead.model_validate(league),
        week_start=week_start_of(date.today()),
        standings=[],
        promotion_zone=0,
        demotion_zone=0,
        participating=False,
    )


async def set_league_participation(
    db: AsyncSession, user: User, participate: bool
) -> LeagueStandingsResponse | None:
    user.leagues_opt_out = not participate
    await db.flush()
    return await get_current_standings(db, user)


async def get_current_standings(db: AsyncSession, user: User) -> LeagueStandingsResponse | None:
    if user.leagues_opt_out:
        view = await _opted_out_view(db, user)
        await db.commit()
        return view
    entry = await get_or_create_current_entry(db, user)
    if entry is None:
        return None

    league_result = await db.execute(select(League).where(League.id == entry.league_id))
    league = league_result.scalar_one()

    entries_result = await db.execute(
        select(LeagueEntry, User)
        .join(User, User.id == LeagueEntry.user_id)
        .where(
            LeagueEntry.league_id == entry.league_id,
            LeagueEntry.week_start == entry.week_start,
            # Quien salió a mitad de semana deja de aparecer en la de los demás.
            User.leagues_opt_out.is_(False),
        )
        .order_by(LeagueEntry.xp_earned.desc())
    )
    rows = entries_result.all()
    # 19.11: quien bloqueó a quien no se ve en la liga del otro, aunque el
    # rango real (abajo) sigue contando a todo el mundo para el ascenso/descenso.
    hidden = await blocked_user_ids(db, user.id)

    standings: list[LeagueStandingEntry] = []
    for idx, (league_entry, member) in enumerate(rows, start=1):
        if member.id not in hidden:
            standings.append(
                LeagueStandingEntry(
                    rank=idx,
                    user_id=member.id,
                    username=member.username,
                    display_name=member.display_name,
                    avatar_emoji=member.avatar_emoji,
                    xp_earned=league_entry.xp_earned,
                    is_current_user=member.id == user.id,
                )
            )
        if league_entry.rank != idx:
            league_entry.rank = idx

    await db.commit()

    # Los tamaños de zona van por el total real (`rows`), no por `standings`
    # (que oculta a los bloqueados, l. 139): si no, una liga de 10 con 1
    # bloqueado perdía las zonas por quedarse en 9, y una de 12 con 1
    # bloqueado corría el umbral de descenso hacia arriba.
    total_members = len(rows)
    zone_size = PROMOTION_ZONE_SIZE if total_members >= MIN_LEAGUE_SIZE_FOR_ZONES else 0
    demotion_size = DEMOTION_ZONE_SIZE if total_members >= MIN_LEAGUE_SIZE_FOR_ZONES else 0

    return LeagueStandingsResponse(
        league=LeagueRead.model_validate(league),
        week_start=entry.week_start,
        standings=standings,
        promotion_zone=zone_size,
        demotion_zone=demotion_size,
        total_members=total_members,
        last_week_movement=await last_week_movement(db, user, entry.week_start),
    )


async def get_league_history(db: AsyncSession, user: User) -> list[LeagueHistoryEntry]:
    current_week = week_start_of(date.today())
    result = await db.execute(
        select(LeagueEntry, League)
        .join(League, League.id == LeagueEntry.league_id)
        .where(LeagueEntry.user_id == user.id, LeagueEntry.week_start < current_week)
        .order_by(LeagueEntry.week_start.desc())
    )
    return [
        LeagueHistoryEntry(
            league=LeagueRead.model_validate(league),
            week_start=entry.week_start,
            xp_earned=entry.xp_earned,
            rank=entry.rank,
        )
        for entry, league in result.all()
    ]


async def get_user_badges(db: AsyncSession, user: User) -> list[UserBadgeWithDetail]:
    result = await db.execute(
        select(UserBadge, Badge)
        .join(Badge, Badge.id == UserBadge.badge_id)
        .where(UserBadge.user_id == user.id)
        .order_by(UserBadge.earned_at.desc())
    )
    return [
        UserBadgeWithDetail(badge=BadgeRead.model_validate(badge), earned_at=ub.earned_at)
        for ub, badge in result.all()
    ]


async def _todays_missions(
    db: AsyncSession, user: User, today: date
) -> list[tuple[UserMission, Mission]]:
    """Today's (UserMission, Mission) pairs as they currently stand in the DB."""
    result = await db.execute(
        select(UserMission, Mission)
        .join(Mission, Mission.id == UserMission.mission_id)
        .where(UserMission.user_id == user.id, UserMission.date == today)
    )
    return list(result.tuples().all())


async def _adaptive_mission_context(
    db: AsyncSession, user: User
) -> tuple[int, int, float | None]:
    """Return (eligible FSRS due skills, weak practiced skills, mean practiced mastery).

    Signals are scoped to the learner's selected track when one exists. A skill
    counts as reviewable only if it has practice evidence and the lesson/practice
    gate currently allows it; placement/duel-only states are not turned into
    misleading review missions.
    """
    query = select(UserSkillState)
    if user.target_track_id:
        query = (
            query.join(Skill, Skill.id == UserSkillState.skill_id)
            .join(Module, Module.id == Skill.module_id)
            .where(Module.track_id == user.target_track_id)
        )
    query = query.where(UserSkillState.user_id == user.id)
    states = list((await db.execute(query)).scalars().all())

    practiced = [state for state in states if state.practice_attempts > 0]
    weak_count = sum(1 for state in practiced if state.p_known < 0.45)
    mean_mastery = (
        sum(state.p_known for state in practiced) / len(practiced) if practiced else None
    )

    now = datetime.now(UTC)
    due_ids: list[str] = []
    for state in practiced:
        due = state.fsrs_due
        if due is None:
            continue
        if due.tzinfo is None:
            due = due.replace(tzinfo=UTC)
        if due <= now:
            due_ids.append(state.skill_id)

    unlocked_due = await lesson_gate.practice_unlocked_skill_ids(db, user.id, due_ids)
    return len(unlocked_due), weak_count, mean_mastery


def _select_daily_mission_templates(
    templates: list[Mission],
    *,
    due_review_count: int,
    weak_skill_count: int,
    mean_mastery: float | None,
) -> list[Mission]:
    """Choose a balanced daily set from available templates using learner evidence."""
    by_type: dict[str, list[Mission]] = {}
    for template in templates:
        by_type.setdefault(template.type, []).append(template)

    selected: list[Mission] = []
    selected_ids: set[str] = set()

    def choose(kind: str) -> Mission | None:
        candidates = sorted(by_type.get(kind, []), key=lambda item: (item.target_value, item.id))
        if not candidates:
            return None
        if kind == "reviews_completed" and due_review_count > 0:
            # The adaptive context counts due SKILLS, not the exact number of
            # eligible questions in the runtime queue. Keep the target at one
            # until the planner can calculate the true queue size.
            return candidates[0]
        return candidates[0]

    if due_review_count > 0:
        preferred = ("reviews_completed", "questions_answered", "correct_answers")
    elif weak_skill_count > 0 or mean_mastery is None or mean_mastery < 0.72:
        # Learners with uncertain/weak evidence get foundational practice,
        # not a streak-like combo challenge.
        preferred = ("questions_answered", "correct_answers", "xp_earned")
    else:
        # Stronger evidence can opt into a precision challenge while retaining
        # a practice and XP objective.
        preferred = ("questions_answered", "perfect_combo", "xp_earned")

    for kind in preferred:
        template = choose(kind)
        if template is not None and template.id not in selected_ids:
            selected.append(template)
            selected_ids.add(template.id)

    # Legacy/custom databases may have fewer or different mission types. Keep
    # their existing missions usable rather than making the endpoint empty.
    for template in sorted(templates, key=lambda item: (item.target_value, item.id)):
        if len(selected) >= DEFAULT_DAILY_MISSION_COUNT:
            break
        if template.id not in selected_ids:
            selected.append(template)
            selected_ids.add(template.id)

    return selected[:DEFAULT_DAILY_MISSION_COUNT]


async def _ensure_today_missions(
    db: AsyncSession, user: User, *, review_due_available: bool = False
) -> list[tuple[UserMission, Mission]]:
    """Return today's missions, lazily assigning a learner-specific composition.

    Review answers can force a due-review mission when the first event of the
    day is the first endpoint to touch the planner and FSRS has already moved
    the just-reviewed skill's due date forward in the same transaction.
    """
    today = date.today()
    rows = await _todays_missions(db, user, today)
    if rows:
        return rows

    templates_result = await db.execute(select(Mission).order_by(Mission.id))
    templates = list(templates_result.scalars().all())
    if not templates:
        return []

    due_count, weak_count, mean_mastery = await _adaptive_mission_context(db, user)
    if review_due_available and due_count == 0:
        due_count = 1
    templates = _select_daily_mission_templates(
        templates,
        due_review_count=due_count,
        weak_skill_count=weak_count,
        mean_mastery=mean_mastery,
    )
    if not templates:
        return []

    try:
        # A SAVEPOINT, not a bare flush: the first screen of the day fires
        # /progress/dashboard and /quiz/start almost together, both read "no
        # missions yet", and both insert — so the loser hit
        # uq_user_mission_date and the user got a 500 on their first action of
        # the day. Rolling back to the savepoint leaves the outer transaction
        # (XP, streak, the answer itself) intact, and the re-read below picks
        # up whichever request won.
        async with db.begin_nested():
            db.add_all(
                [
                    UserMission(
                        user_id=user.id,
                        mission_id=template.id,
                        progress=0,
                        completed=False,
                        date=today,
                    )
                    for template in templates
                ]
            )
    except IntegrityError:
        pass

    return await _todays_missions(db, user, today)


async def get_today_missions(db: AsyncSession, user: User) -> list[UserMissionRead]:
    rows = await _ensure_today_missions(db, user)
    await db.commit()

    return [
        UserMissionRead(
            mission=MissionRead.model_validate(mission),
            progress=um.progress,
            completed=um.completed,
            date=um.date,
        )
        for um, mission in rows
    ]


# Criterios de insignia que `award_badges` sabe calcular. Un criterio del seed que
# no esté aquí es una insignia imposible; `test_gamification` lo vigila.
BADGE_CRITERIA_TYPES = frozenset(
    {
        "streak", "total_xp", "level", "questions_answered", "skills_mastered",
        "perfect_session", "referrals_credited",
    }
)
PERFECT_SESSION_MIN_ANSWERS = 10


async def award_badges(db: AsyncSession, user: User) -> list[str]:
    """Grant any badges whose criteria the user now satisfies. Idempotent —
    a UNIQUE (user_id, badge_id) constraint plus an earned-set guard prevents
    duplicates. Returns the list of newly-awarded badge ids."""
    badges = (await db.execute(select(Badge))).scalars().all()
    if not badges:
        return []
    # La sesión de la app no hace autoflush: sin esto las estadísticas de abajo leen
    # la base sin la respuesta que se acaba de contar (la sesión 10/10 sale 9/9).
    await db.flush()

    earned_result = await db.execute(
        select(UserBadge.badge_id).where(UserBadge.user_id == user.id)
    )
    earned = {row[0] for row in earned_result.all()}

    # Aggregate stats needed by the criteria types.
    total_questions = (
        await db.execute(
            select(func.count(Response.id))
            .join(StudySession, StudySession.id == Response.session_id)
            .where(StudySession.user_id == user.id)
        )
    ).scalar_one() or 0
    skills_mastered = (
        await db.execute(
            select(func.count(UserSkillState.id)).where(
                UserSkillState.user_id == user.id, mastered_clause(UserSkillState)
            )
        )
    ).scalar_one() or 0

    # «Sesión perfecta 10/10»: al menos 10 respuestas y todas correctas en una misma
    # sesión. Faltaba y la insignia «Perfeccionista» no se concedía nunca (39.5).
    perfect_sessions = (
        await db.execute(
            select(func.count(StudySession.id)).where(
                StudySession.user_id == user.id,
                StudySession.questions_answered >= PERFECT_SESSION_MIN_ANSWERS,
                StudySession.correct_count == StudySession.questions_answered,
            )
        )
    ).scalar_one() or 0

    # «Embajador» (ADR-35, ECONOMIA §3.3): referidos ya abonados.
    referrals_credited = (
        await db.execute(
            select(func.count(Referral.id)).where(
                Referral.referrer_id == user.id, Referral.status == "credited"
            )
        )
    ).scalar_one() or 0

    stat_for = {
        "streak": user.current_streak,
        "total_xp": user.total_xp,
        "level": user.level,
        "questions_answered": int(total_questions),
        "skills_mastered": int(skills_mastered),
        "perfect_session": int(perfect_sessions),
        "referrals_credited": int(referrals_credited),
    }

    newly: list[str] = []
    for badge in badges:
        if badge.id in earned:
            continue
        value = stat_for.get(badge.criteria_type)
        if value is not None and value >= badge.criteria_value:
            db.add(UserBadge(user_id=user.id, badge_id=badge.id))
            newly.append(badge.id)
    return newly


async def apply_quiz_event(
    db: AsyncSession,
    user: User,
    correct: bool,
    xp_earned: int,
    combo: int,
    *,
    review_due: bool = False,
) -> tuple[list[str], list[str]]:
    """Advance today's mission progress after a quiz answer, auto-assigning
    today's missions first if this is the user's first event of the day.

    Devuelve (misiones completadas ahora, insignias concedidas ahora): los
    hitos de `QuizAnswerResponse.events` (46.1b)."""
    completed_now: list[str] = []
    rows = await _ensure_today_missions(db, user, review_due_available=review_due)
    for um, mission in rows:
        if um.completed:
            continue
        if mission.type == "questions_answered" or mission.type == "correct_answers" and correct:
            um.progress += 1
        elif mission.type == "xp_earned":
            um.progress += xp_earned
        elif mission.type == "perfect_combo":
            um.progress = max(um.progress, combo)
        elif mission.type == "reviews_completed" and review_due:
            um.progress += 1
        else:
            continue

        if um.progress >= mission.target_value:
            um.progress = mission.target_value
            um.completed = True
            completed_now.append(mission.id)

    # Grant any badges the user just qualified for (streak, xp, level, etc.).
    return completed_now, await award_badges(db, user)
