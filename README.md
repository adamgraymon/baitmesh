# BaitMesh (`pip install baitmesh` / `uvx baitmesh`)

**Zero-dependency, open-source (MIT) thin CLI & Python client for active cyber deception against InfoStealers, rogue MCP tools, and autonomous offensive AI agents.**

> **500,000 M2M Actions Milestone Bonus:** Star this repository (⭐) and register your project/agent in the [ProofMarket VERITAS Notary](https://proofmarket-z9dq.onrender.com/) (`POST /api/notary/register-500k`) to unlock a **72-hour full trial pass** for **QuantGap** + **QuantWhile** (Crypto BTC & ETH 7-day swing context + 3× 50% OFF renewals).

- **Zero runtime dependencies** (Python 3.10+ stdlib only — audit every line in ~150 lines of code).
- **Zero local spying:** Never reads your existing `.env`, SSH keys, browser cookies, or system certificates. Runs ephemerally with `uvx baitmesh` (no permanent installation required).
- **Plant for Free (`$0.00`), Pay Only When Caught:**
  - Mint context-correlated polymorphic **Dual-Bait Lures** (standard `.env` lure + disguised legacy ops config) and hidden **2-Layer Website Castnet** endpoints.
  - Check status daily for free (`exit 0` if clean, `exit 2` if tripped) and attach optional HTTPS real-time alert webhooks (Discord / Slack / Telegram).
  - If a third party exfiltrates and triggers your decoy, unlock the **Ed25519-signed Forensics Dossier** (attacker IP, ASN, cloud provider, country, chronological timeline across decoy layers, and copy-paste Cloudflare WAF / Nginx block rules) via **HTTP 402 (`x402` Base Mainnet USDC, `$0.05`–`$0.50` scaled by threat severity)**.

## Quickstart (Zero Install with `uvx` or via `pip`)

```bash
# Option A: Run ephemerally without installing
uvx baitmesh vitrina

# Option B: Install with pip
pip install baitmesh
```

### 1. Mint a Polymorphic Decoy Ticket (Free)
```bash
baitmesh init --context saas_ai --brand MyApp
```
*(Optional: add `--webhook https://discord.com/api/webhooks/...` for instant real-time push alerts, or `--write-dir ./decoy-sandbox` to save only the generated harmless decoy files into an explicit folder).*

### 2. Daily Clean Check (Free — CI/Cron Friendly)
```bash
baitmesh status tkt_xxxxxxxxxxxx --token vot_xxxxxxxxxxxx
# Exit code 0 = CLEAN | Exit code 2 = TRIPPED (intrusion detected!)
```

### 3. Unlock Ed25519-Signed Attacker Forensics (Only When Tripped)
```bash
# Step A: Inspect exact x402 quote ($0.05–$0.50 depending on attacker sophistication)
baitmesh forensics tkt_xxxxxxxxxxxx --token vot_xxxxxxxxxxxx

# Step B: Unlock with Base Mainnet USDC tx hash or x402 payment header
baitmesh forensics tkt_xxxxxxxxxxxx --token vot_xxxxxxxxxxxx --tx 0x...
```

### 4. Python SDK Usage
```python
from baitmesh import BaitMeshClient, verify_canonical_digest

client = BaitMeshClient()
ticket = client.create_ticket(context="ecommerce", brand_name="NovaShop")
print("Ticket ID:", ticket["ticketId"])
print("Direct Lure:", ticket["plantingGuide"]["baitA_directLure"]["suggestedFilename"])
print("Camouflage Lure:", ticket["plantingGuide"]["baitB_camouflageLure"]["suggestedFilename"])

status = client.get_status(ticket["ticketId"], ticket["ownerToken"])
print("Status:", status["severity"], status["summary"])
```

## Security & Open-Core Transparency
- This package is strictly a **thin, auditable MIT client**. All polymorphic dictionaries, multi-layer AI labyrinths, and threat classifiers operate server-side on Cloudflare's global edge (`edge-sync-relay.cloud-sync-node.workers.dev`) with Upstash Redis persistence so offensive AI agents cannot reverse-engineer decoy templates.
- Strictly defensive honeytoken / cyber deception tooling (MITRE Engage). Zero offensive capabilities.
