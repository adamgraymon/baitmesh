"""
Zero-dependency thin HTTP client for BaitMesh.
Never reads unrelated local files, system certificates, or host environment secrets.
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://edge-sync-relay.cloud-sync-node.workers.dev"
SUPPORTED_CONTEXTS = ("ecommerce", "saas_ai", "fintech", "devops", "real_estate", "generic")


class BaitMeshError(Exception):
    """Raised when the BaitMesh edge API returns an error."""

    def __init__(self, message: str, status_code: int | None = None, payload: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload or {}


class PaymentRequiredError(BaitMeshError):
    """Raised on HTTP 402 with the x402 payment quote and headers."""

    def __init__(self, payload: dict[str, Any], headers: dict[str, str] | None = None) -> None:
        price = payload.get("priceUsdc", "unknown")
        super().__init__(f"HTTP 402 Payment Required (${price} USDC on Base Mainnet)", status_code=402, payload=payload)
        self.headers = headers or {}


def canonical_json(value: Any) -> str:
    """Deterministic canonical JSON matching BaitMesh Ed25519 notary serialization."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_canonical_digest(payload: dict[str, Any], signature_block: dict[str, Any]) -> bool:
    """
    Verifies the canonical SHA-256 digest of a signed BaitMesh dossier offline (0 deps).
    If the optional `cryptography` package is installed, also verifies the raw Ed25519 signature.
    """
    if not isinstance(signature_block, dict) or signature_block.get("algorithm") != "Ed25519":
        return False
    canonical = canonical_json(payload)
    if sha256_hex(canonical) != signature_block.get("digestSha256"):
        return False

    try:
        import base64
        from cryptography.hazmat.primitives.serialization import load_der_public_key

        pub_der = bytes.fromhex(str(signature_block.get("publicKeyHex", "")))
        pub_key = load_der_public_key(pub_der)
        sig = base64.b64decode(str(signature_block.get("signatureBase64", "")))
        pub_key.verify(sig, canonical.encode("utf-8"))
    except ImportError:
        # 0-dep mode: canonical SHA-256 digest matched cleanly
        return True
    except Exception:
        return False
    return True


class BaitMeshClient:
    """Thin zero-dependency client for BaitMesh Cloudflare Workers edge."""

    def __init__(self, base_url: str | None = None, timeout: float = 15.0) -> None:
        raw = base_url or os.environ.get("BAITMESH_BASE_URL") or DEFAULT_BASE_URL
        self.base_url = raw.rstrip("/")
        self.timeout = float(timeout)

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        req_headers = {
            "Accept": "application/json",
            "User-Agent": "baitmesh-python-sdk/0.1.0",
        }
        if headers:
            req_headers.update(headers)

        data: bytes | None = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            raw_err = err.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw_err)
            except Exception:
                parsed = {"error": raw_err or f"HTTP_{err.code}"}
            if err.code == 402:
                resp_headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
                raise PaymentRequiredError(parsed, headers=resp_headers) from None
            raise BaitMeshError(
                parsed.get("reason") or parsed.get("error") or f"HTTP {err.code}",
                status_code=err.code,
                payload=parsed,
            ) from None
        except urllib.error.URLError as err:
            raise BaitMeshError(f"Network error contacting BaitMesh edge: {err.reason}") from None

    def healthz(self) -> dict[str, Any]:
        return self._request("GET", "/healthz")

    def vitrina(self) -> dict[str, Any]:
        """Fetch strictly anonymized global aggregate catches."""
        return self._request("GET", "/api/vitrina/summary")

    def create_ticket(
        self,
        *,
        context: str = "generic",
        brand_name: str = "",
        webhook_url: str = "",
        burn_on_sight: bool = True,
    ) -> dict[str, Any]:
        """Mint a new polymorphic Dual-Bait + Castnet ticket (free)."""
        payload: dict[str, Any] = {
            "context": context if context in SUPPORTED_CONTEXTS else "generic",
            "brandName": brand_name,
            "burnOnSight": bool(burn_on_sight),
        }
        if webhook_url:
            payload["webhookUrl"] = webhook_url
        return self._request("POST", "/api/tickets", body=payload)

    def get_status(self, ticket_id: str, owner_token: str) -> dict[str, Any]:
        """Free owner-authenticated alarm & threat severity check."""
        return self._request(
            "GET",
            f"/api/tickets/{ticket_id}/status",
            headers={"x-owner-token": owner_token},
        )

    def unlock_forensics(
        self,
        ticket_id: str,
        owner_token: str,
        *,
        tx_hash: str = "",
        payment_signature: str = "",
    ) -> dict[str, Any]:
        """
        Unlock the Ed25519-signed Attacker Forensics Dossier ($0.05-$0.50 USDC on Base Mainnet).
        Raises PaymentRequiredError with exact x402 headers if unpaid.
        """
        hdrs: dict[str, str] = {"x-owner-token": owner_token}
        if tx_hash:
            hdrs["x-payment-tx-hash"] = tx_hash.strip()
        if payment_signature:
            hdrs["payment-signature"] = payment_signature.strip()
        return self._request("POST", f"/api/tickets/{ticket_id}/forensics", body={}, headers=hdrs)
