"""Aggregates every v1 endpoint router under a single `api_router`."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    admin_academic,
    admin_moderation,
    admin_studio,
    admin_users,
    analytics,
    auth,
    auth_hardening,
    billing,
    bootcamp,
    content,
    duels,
    economy,
    email_prefs,
    exams,
    experiments,
    export,
    glossary,
    instructor_marketplace,
    lessons,
    mastery_reports,
    ml,
    moderation,
    newsletter,
    oauth,
    placement,
    privacy,
    profiles,
    progress,
    project,
    push,
    quiz,
    reports,
    social,
    tutor,
    webhooks,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(oauth.router, prefix="/auth/oauth", tags=["auth"])
api_router.include_router(auth_hardening.router, prefix="/auth", tags=["auth"])
api_router.include_router(quiz.router, prefix="/quiz", tags=["quiz"])
api_router.include_router(email_prefs.router, prefix="/email", tags=["email"])
api_router.include_router(placement.router, prefix="/placement", tags=["placement"])
api_router.include_router(progress.router, prefix="/progress", tags=["progress"])
api_router.include_router(glossary.router, prefix="/glossary", tags=["glossary"])
api_router.include_router(lessons.router, prefix="/lessons", tags=["lessons"])
api_router.include_router(tutor.router, prefix="/tutor", tags=["tutor"])
api_router.include_router(social.router, tags=["social"])
api_router.include_router(duels.router, prefix="/duels", tags=["duels"])
api_router.include_router(exams.router, prefix="/exams", tags=["exams"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(moderation.router, prefix="/moderation", tags=["moderation"])
api_router.include_router(export.router, prefix="/export", tags=["export"])
api_router.include_router(ml.router, prefix="/ml", tags=["ml"])
api_router.include_router(content.router, prefix="/content", tags=["content"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
api_router.include_router(push.router, prefix="/push", tags=["push"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_academic.router, prefix="/admin/academic", tags=["admin"])
api_router.include_router(admin_studio.router, prefix="/admin/content/studio", tags=["admin"])
api_router.include_router(admin_users.router, prefix="/admin/users", tags=["admin"])
api_router.include_router(admin_users.log_router, prefix="/admin/action-log", tags=["admin"])
api_router.include_router(admin_moderation.router, prefix="/admin/moderation", tags=["admin"])
api_router.include_router(instructor_marketplace.router, prefix="/instructor", tags=["instructor"])
api_router.include_router(economy.router, prefix="/economy", tags=["economy"])
api_router.include_router(experiments.router, prefix="/experiments", tags=["experiments"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(bootcamp.router, prefix="/bootcamps", tags=["bootcamps"])
api_router.include_router(project.router, prefix="/projects", tags=["projects"])
api_router.include_router(privacy.router, prefix="/privacy", tags=["privacy"])
api_router.include_router(profiles.router, prefix="/profiles", tags=["profiles"])
api_router.include_router(mastery_reports.router, prefix="/mastery-reports", tags=["economy"])
api_router.include_router(newsletter.router, prefix="/newsletter", tags=["newsletter"])
