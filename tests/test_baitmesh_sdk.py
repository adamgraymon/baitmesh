import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from baitmesh import BaitMeshClient, PaymentRequiredError, canonical_json, sha256_hex, verify_canonical_digest
from baitmesh.cli import main as cli_main


class _MockBaitMeshHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, status, data, extra_headers=None):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/vitrina/summary":
            return self._send(200, {"ok": True, "totalTicketsIssued": 3, "totalTrappedEvents": 1})
        if self.path == "/api/tickets/tkt_abc123/status":
            if self.headers.get("x-owner-token") != "vot_secret":
                return self._send(401, {"ok": False, "error": "OWNER_AUTH_REQUIRED"})
            return self._send(
                200,
                {
                    "ok": True,
                    "ticketId": "tkt_abc123",
                    "tripped": True,
                    "severity": "RED",
                    "forensicsUnlockPriceUsdc": 0.35,
                    "summary": "CRITICAL (RED): Targeted AI hunted camouflaged config.",
                },
            )
        return self._send(404, {"error": "not_found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        _ = self.rfile.read(length) if length else b""
        if self.path == "/api/tickets":
            return self._send(
                201,
                {
                    "ok": True,
                    "ticketId": "tkt_abc123",
                    "ownerToken": "vot_secret",
                    "plantingGuide": {
                        "baitA_directLure": {
                            "suggestedFilename": ".env.staging",
                            "fileContent": "SYNC_URL=https://edge.example/v1/sync/tokA",
                        },
                        "baitB_camouflageLure": {
                            "suggestedFilename": "legacy_retry.conf",
                            "fileContent": "ep_bkp=https://edge.example/ops/bkp/tokB",
                        },
                        "baitC_castnetChest": {
                            "hiddenEntryUrl": "https://edge.example/api/debug/tokC",
                        },
                    },
                },
            )
        if self.path == "/api/tickets/tkt_abc123/forensics":
            if self.headers.get("x-payment-tx-hash") != "0x" + "a" * 64:
                return self._send(
                    402,
                    {"ok": False, "status": 402, "priceUsdc": 0.35, "priceMicroUsdc": 350000},
                    extra_headers={"PAYMENT-REQUIRED": "mock_b64"},
                )
            dossier = {"reportType": "VERITAS_DECEPTION_FORENSICS_DOSSIER_V1", "ticketId": "tkt_abc123"}
            sig = {
                "algorithm": "Ed25519",
                "digestSha256": sha256_hex(canonical_json(dossier)),
                "publicKeyHex": "",
                "signatureBase64": "",
            }
            return self._send(200, {"ok": True, "dossier": dossier, "signature": sig})
        return self._send(404, {"error": "not_found"})


class TestBaitMeshSDK(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockBaitMeshHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_sdk_lifecycle_and_402_unlock(self):
        client = BaitMeshClient(base_url=self.base_url)
        vitrina = client.vitrina()
        self.assertEqual(vitrina["totalTicketsIssued"], 3)

        ticket = client.create_ticket(context="saas_ai", brand_name="Demo")
        self.assertEqual(ticket["ticketId"], "tkt_abc123")

        st = client.get_status("tkt_abc123", "vot_secret")
        self.assertTrue(st["tripped"])
        self.assertEqual(st["forensicsUnlockPriceUsdc"], 0.35)

        with self.assertRaises(PaymentRequiredError) as ctx:
            client.unlock_forensics("tkt_abc123", "vot_secret")
        self.assertEqual(ctx.exception.status_code, 402)
        self.assertEqual(ctx.exception.payload["priceMicroUsdc"], 350000)

        paid = client.unlock_forensics("tkt_abc123", "vot_secret", tx_hash="0x" + "a" * 64)
        self.assertTrue(paid["ok"])
        self.assertEqual(sha256_hex(canonical_json(paid["dossier"])), paid["signature"]["digestSha256"])

    def test_cli_init_write_dir_and_tripped_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = cli_main(["--base-url", self.base_url, "init", "--context", "saas_ai", "--write-dir", tmp])
            self.assertEqual(code, 0)
            self.assertTrue((Path(tmp) / ".env.staging").exists())
            self.assertTrue((Path(tmp) / "legacy_retry.conf").exists())

        tripped_code = cli_main(["--base-url", self.base_url, "status", "tkt_abc123", "--token", "vot_secret"])
        self.assertEqual(tripped_code, 2)


if __name__ == "__main__":
    unittest.main()
