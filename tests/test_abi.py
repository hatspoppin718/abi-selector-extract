import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from abiextract.__main__ import main
from abiextract.abi import AbiError, canonical_type, event_topics, function_selectors, signature
from abiextract.keccak import keccak256

TRANSFER_ABI = [
    {
        "type": "function",
        "name": "transfer",
        "inputs": [
            {"name": "to", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
    },
    {
        "type": "event",
        "name": "Transfer",
        "inputs": [
            {"name": "from", "type": "address", "indexed": True},
            {"name": "to", "type": "address", "indexed": True},
            {"name": "value", "type": "uint256", "indexed": False},
        ],
    },
]


class KeccakTest(unittest.TestCase):
    def test_empty_digest(self):
        digest = keccak256(b"").hex()
        self.assertEqual(
            digest,
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470",
        )

    def test_known_selector(self):
        self.assertEqual(keccak256(b"transfer(address,uint256)")[:4].hex(), "a9059cbb")


class SignatureTest(unittest.TestCase):
    def test_nested_tuple(self):
        parameter = {"type": "tuple[]", "components": [{"type": "uint256"}, {"type": "address"}]}
        self.assertEqual(canonical_type(parameter), "(uint256,address)[]")

    def test_tuple_inside_function(self):
        entry = {
            "type": "function",
            "name": "fill",
            "inputs": [
                {"type": "tuple", "components": [{"type": "uint256"}, {"type": "address"}]},
                {"type": "bytes32"},
            ],
        }
        self.assertEqual(signature(entry), "fill((uint256,address),bytes32)")

    def test_missing_type_raises(self):
        with self.assertRaises(AbiError):
            canonical_type({})


class ExtractionTest(unittest.TestCase):
    def test_function_selector(self):
        [entry] = function_selectors(TRANSFER_ABI)
        self.assertEqual(entry["signature"], "transfer(address,uint256)")
        self.assertEqual(entry["selector"], "a9059cbb")

    def test_event_topic(self):
        [entry] = event_topics(TRANSFER_ABI)
        self.assertEqual(
            entry["topic"],
            "ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
        )
        self.assertFalse(entry["anonymous"])


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "token.abi.json"
        self.path.write_text(json.dumps({"abi": TRANSFER_ABI}), encoding="utf-8")

    def test_text_output(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main([str(self.path), "--selectors"])
        self.assertEqual(code, 0)
        self.assertEqual(buffer.getvalue().strip(), "a9059cbb  transfer(address,uint256)")

    def test_json_report(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main([str(self.path), "--events", "--json"])
        payload = json.loads(buffer.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload["events"][0]["signature"], "Transfer(address,address,uint256)")

    def test_missing_file_exits_two(self):
        with redirect_stderr(io.StringIO()):
            code = main([str(self.path.parent / "absent.json"), "--selectors"])
        self.assertEqual(code, 2)

    def test_mode_is_required(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([str(self.path)])
