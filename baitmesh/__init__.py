"""BaitMesh zero-dependency thin Python client & CLI (MIT)."""

from .client import (
    DEFAULT_BASE_URL,
    BaitMeshClient,
    BaitMeshError,
    PaymentRequiredError,
    canonical_json,
    sha256_hex,
    verify_canonical_digest,
)

__version__ = "0.1.0"
__all__ = [
    "__version__",
    "DEFAULT_BASE_URL",
    "BaitMeshClient",
    "BaitMeshError",
    "PaymentRequiredError",
    "canonical_json",
    "sha256_hex",
    "verify_canonical_digest",
]
