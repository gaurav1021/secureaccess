"""Strategy adapters exposing the common interface of CLAUDE.md 4.3."""

from secureaccess.adapters.base import (
    Authorizer,
    DepthLimitExceeded,
    MutationResult,
    RevokeTimeConflict,
)
from secureaccess.adapters.cte import CteAdapter

__all__ = ["Authorizer", "CteAdapter", "DepthLimitExceeded", "MutationResult", "RevokeTimeConflict"]
