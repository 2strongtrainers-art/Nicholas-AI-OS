"""Fail-closed spending policy for metered media generation.

Credentials establish access, not authorization to spend. This guard does not
alter the policy or apply to reuse/assembly of existing local media.
"""
import os


def require_paid_ai():
    if os.environ.get("ALLOW_PAID_AI", "").strip().lower() != "true":
        raise RuntimeError(
            "Metered media generation is disabled; explicit ALLOW_PAID_AI=true is required."
        )
