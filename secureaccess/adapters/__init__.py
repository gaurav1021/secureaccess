"""Strategy adapters exposing the common interface of CLAUDE.md 4.3."""

from secureaccess.adapters.base import (
    Authorizer,
    DepthLimitExceeded,
    MutationResult,
    RevokeTimeConflict,
)
from secureaccess.adapters.closure import ClosureAdapter
from secureaccess.adapters.cte import CteAdapter
from secureaccess.adapters.rbac import RbacAdapter, RbacStats

__all__ = ["Authorizer", "ClosureAdapter", "CteAdapter", "DepthLimitExceeded", "MutationResult",
           "RbacAdapter", "RbacStats", "RevokeTimeConflict"]
