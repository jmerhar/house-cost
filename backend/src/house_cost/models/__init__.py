"""The database models. Importing this package registers every table on ``Base.metadata``."""

from jigkit.models import Base, TimestampMixin, UtcDateTime, utcnow

from .admin import (
    Adjustment,
    AppSetting,
    AuditEvent,
    Reconciliation,
    ReconciliationShare,
    ReconciliationStatus,
    SentNotification,
)
from .ledger import (
    WHOLE,
    Attachment,
    Bill,
    BillLine,
    BillLineShare,
    BillReading,
    Category,
    Settlement,
    SplitRule,
    SplitRuleShare,
)
from .papers import Document, Service, Supplier
from .people import Household, Invitation, Passkey, Person, Role, Session

__all__ = [
    "WHOLE",
    "Adjustment",
    "AppSetting",
    "Attachment",
    "AuditEvent",
    "Base",
    "Bill",
    "BillLine",
    "BillLineShare",
    "BillReading",
    "Category",
    "Document",
    "Household",
    "Passkey",
    "Invitation",
    "Person",
    "Reconciliation",
    "ReconciliationShare",
    "ReconciliationStatus",
    "Role",
    "SentNotification",
    "Service",
    "Session",
    "Settlement",
    "SplitRule",
    "SplitRuleShare",
    "Supplier",
    "TimestampMixin",
    "UtcDateTime",
    "utcnow",
]
