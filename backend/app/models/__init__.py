"""SQLAlchemy models. Import this module (or any symbol from it) before
calling `Base.metadata.create_all` / running Alembic autogenerate so every
mapped class is registered on `Base.metadata`.

**Todo modulo de `app/models/` tiene que aparecer aqui.** Un modulo que
falte no esta en `Base.metadata`, y entonces `alembic --autogenerate`
compara la base contra un metadata incompleto y propone **borrar** sus
tablas. Paso con siete —admin, campaign, economy, experiment, instructor,
oauth, payment— que tenian migraciones aplicadas y datos en produccion.
`tests/test_modelos_registrados.py` lo vigila.
"""

from app.core.db import Base
from app.models.admin import AdminActionFailure, AdminActionLog, GDPRRequest
from app.models.analytics import AnalyticsEvent
from app.models.antifraud import DeviceFingerprint, FraudReviewQueue
from app.models.auth import AuditLog, LoginAttempt, RefreshToken, User2FA, UserSession
from app.models.bkt import SkillBKTParams
from app.models.bootcamp import Bootcamp, BootcampEnrollment, BootcampWeek
from app.models.campaign import Campaign, CampaignClick
from app.models.content import Domain, GlossaryTerm, Module, Question, Skill, Track
from app.models.duel import Duel
from app.models.economy import (
    CreditExpenseCap,
    CreditLedger,
    MasteryReport,
    PromoCode,
    PromoCodeRedemption,
    Referral,
    ReferralCode,
)
from app.models.email_verification import EmailVerificationToken
from app.models.exam import Certificate, CertificationPurchase, MockExamAttempt
from app.models.experiment import Experiment, ExperimentAssignment
from app.models.gamification import Badge, League, LeagueEntry, Mission, UserMission
from app.models.instructor import (
    Instructor,
    InstructorCourse,
    InstructorEnrollment,
    InstructorPayout,
)
from app.models.job import Job
from app.models.learning_assistance import LearningAssistanceEvent
from app.models.lesson_completion import LessonCompletion
from app.models.lesson_view import LessonView
from app.models.llm_call import LLMCall
from app.models.moderation import UserBlock, UserReport
from app.models.newsletter import NewsletterSubscriber
from app.models.oauth import OAuthAccount, OAuthState
from app.models.paddle_event import PaddleEvent
from app.models.password_reset import PasswordResetToken
from app.models.payment_provider_event import BillingProviderEvent
from app.models.payment import (
    InstructorPayoutMethod,
    PaddleSubscription,
    PaymentRailConfig,
    PaymentWebhook,
    StripeCustomer,
)
from app.models.project import Project, ProjectStep, ProjectSubmission
from app.models.push_subscription import PushSubscription
from app.models.question_report import QuestionReport
from app.models.session import Response, StudySession
from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget
from app.models.tutor_usage import TutorUsage
from app.models.user import User, UserBadge, UserSkillState

__all__ = [
    "AdminActionFailure",
    "AdminActionLog",
    "AdminRequestNonce",
    "AnalyticsEvent",
    "AuditLog",
    "Badge",
    "BillingProviderEvent",
    "Base",
    "Bootcamp",
    "BootcampEnrollment",
    "BootcampWeek",
    "Campaign",
    "CampaignClick",
    "Certificate",
    "CertificationPurchase",
    "CreditExpenseCap",
    "CreditLedger",
    "DeviceFingerprint",
    "Domain",
    "Duel",
    "EmailVerificationToken",
    "Experiment",
    "ExperimentAssignment",
    "FraudReviewQueue",
    "GDPRRequest",
    "GlossaryTerm",
    "Instructor",
    "InstructorCourse",
    "InstructorEnrollment",
    "InstructorPayout",
    "InstructorPayoutMethod",
    "Job",
    "LLMCall",
    "LLMDailyBudget",
    "League",
    "LeagueEntry",
    "LessonCompletion",
    "LessonView",
    "LearningAssistanceEvent",
    "LoginAttempt",
    "MasteryReport",
    "Mission",
    "MockExamAttempt",
    "Module",
    "NewsletterSubscriber",
    "OAuthAccount",
    "OAuthState",
    "PaddleEvent",
    "PaddleSubscription",
    "PasswordResetToken",
    "PaymentRailConfig",
    "PaymentWebhook",
    "Project",
    "ProjectStep",
    "ProjectSubmission",
    "PromoCode",
    "PromoCodeRedemption",
    "PushSubscription",
    "Question",
    "QuestionReport",
    "Referral",
    "ReferralCode",
    "RefreshToken",
    "Response",
    "Skill",
    "SkillBKTParams",
    "StripeCustomer",
    "StudySession",
    "Track",
    "TutorUsage",
    "User",
    "User2FA",
    "UserBadge",
    "UserBlock",
    "UserMission",
    "UserReport",
    "UserSession",
    "UserSkillState",
]
