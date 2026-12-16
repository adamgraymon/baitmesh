"""Zero-dependency CLI entrypoint for `baitmesh` (`uvx baitmesh` / `pip install baitmesh`)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from .client import (
    DEFAULT_BASE_URL,
    SUPPORTED_CONTEXTS,
    BaitMeshClient,
    BaitMeshError,
    PaymentRequiredError,
    verify_canonical_digest,
)


def _write_decoy_files(write_dir: str, ticket: dict) -> list[str]:
    target = Path(write_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    guide = ticket.get("plantingGuide", {})
    for key in ("baitA_directLure", "baitB_camouflageLure"):
        bait = guide.get(key) or {}
        fname = os.path.basename(str(bait.get("suggestedFilename", "")).strip())
        content = str(bait.get("fileContent", ""))
        if fname and content:
            dest = target / fname
            dest.write_text(content + "\n", encoding="utf-8")
            written.append(str(dest))
    return written


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="baitmesh",
        description="BaitMesh zero-dep thin CLI: polymorphic decoy lures, real-time intrusion alerts & Ed25519 forensics.",
    )
    parser.add_argument("--base-url", default=None, help=f"Override edge URL (default: {DEFAULT_BASE_URL})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Mint a free polymorphic Dual-Bait + Castnet ticket")
    p_init.add_argument("--context", choices=SUPPORTED_CONTEXTS, default="saas_ai", help="Industry profile")
    p_init.add_argument("--brand", default="", help="Optional app/brand prefix for realistic correlation")
    p_init.add_argument("--webhook", default="", help="Optional HTTPS webhook (Discord/Slack/Telegram) for real-time alerts")
    p_init.add_argument("--no-burn", action="store_true", help="Keep ticket active after first catch instead of Burn-on-Sight")
    p_init.add_argument("--write-dir", default="", help="Optional directory where to save the two harmless decoy files")
    p_init.add_argument("--json", action="store_true", help="Output raw JSON")

    p_status = sub.add_parser("status", help="Free daily check (exit 0 = CLEAN, exit 2 = TRIPPED)")
    p_status.add_argument("ticket_id", help="Ticket ID (tkt_...)")
    p_status.add_argument("--token", required=True, help="Owner token (vot_...)")
    p_status.add_argument("--json", action="store_true", help="Output raw JSON")

    p_for = sub.add_parser("forensics", help="Get x402 quote or unlock Ed25519 Forensics Dossier")
    p_for.add_argument("ticket_id", help="Ticket ID (tkt_...)")
    p_for.add_argument("--token", required=True, help="Owner token (vot_...)")
    p_for.add_argument("--tx", default="", help="Base Mainnet USDC transaction hash (0x...)")
    p_for.add_argument("--x-payment", default="", help="Base64 x402 PAYMENT-SIGNATURE header")

    sub.add_parser("vitrina", help="Show global anonymized BaitMesh catch summary")

    p_ver = sub.add_parser("verify", help="Verify a downloaded BaitMesh Ed25519 dossier JSON offline")
    p_ver.add_argument("dossier_file", help="Path to saved forensics response JSON")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client = BaitMeshClient(base_url=args.base_url)

    try:
        if args.command == "vitrina":
            print(json.dumps(client.vitrina(), indent=2))
            return 0

        if args.command == "init":
            ticket = client.create_ticket(
                context=args.context,
                brand_name=args.brand,
                webhook_url=args.webhook,
                burn_on_sight=not args.no_burn,
            )
            written = _write_decoy_files(args.write_dir, ticket) if args.write_dir else []
            if args.json:
                print(json.dumps({"ticket": ticket, "writtenFiles": written}, indent=2))
                return 0
            guide = ticket["plantingGuide"]
            print(f"[OK] BaitMesh ticket minted: {ticket['ticketId']}")
            print(f"     SAVE YOUR OWNER TOKEN SECURELY: {ticket['ownerToken']}")
            print(f"\n--- Bait A (Direct .env Lure): {guide['baitA_directLure']['suggestedFilename']} ---")
            print(guide["baitA_directLure"]["fileContent"])
            print(f"\n--- Bait B (Camouflage 'Despiste' Lure): {guide['baitB_camouflageLure']['suggestedFilename']} ---")
            print(guide["baitB_camouflageLure"]["fileContent"])
            print(f"\n--- Bait C (Invisible Website Castnet HTML Comment) ---")
            print(f"<!-- fallback router sync: {guide['baitC_castnetChest']['hiddenEntryUrl']} -->")
            if written:
                print(f"\nWritten decoy files: {', '.join(written)}")
            return 0

        if args.command == "status":
            st = client.get_status(args.ticket_id, args.token)
            if args.json:
                print(json.dumps(st, indent=2))
            else:
                state_tag = "TRIPPED" if st.get("tripped") else "CLEAN"
                print(f"[{state_tag}] {st.get('severity')} | {st.get('summary')}")
                if st.get("tripped"):
                    print(f"Forensics unlock price: ${st.get('forensicsUnlockPriceUsdc')} USDC (Base Mainnet)")
            return 2 if st.get("tripped") else 0

        if args.command == "forensics":
            try:
                res = client.unlock_forensics(
                    args.ticket_id,
                    args.token,
                    tx_hash=args.tx,
                    payment_signature=args.x_payment,
                )
            except PaymentRequiredError as pay_err:
                print(json.dumps({"status": 402, "quote": pay_err.payload}, indent=2))
                return 4
            if "dossier" in res and "signature" in res:
                res["localDigestVerified"] = verify_canonical_digest(res["dossier"], res["signature"])
            print(json.dumps(res, indent=2))
            return 0

        if args.command == "verify":
            raw = json.loads(Path(args.dossier_file).read_text(encoding="utf-8"))
            ok = verify_canonical_digest(raw.get("dossier", {}), raw.get("signature", {}))
            print("VERIFIED_OK" if ok else "VERIFICATION_FAILED")
            return 0 if ok else 1

    except BaitMeshError as err:
        print(f"ERROR ({err.status_code or 'NET'}): {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
