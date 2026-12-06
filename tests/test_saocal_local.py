"""Unit tests for SaoCal Local API client and metadata consistency."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parent.parent
COMPONENT_DIR = ROOT / "custom_components" / "saocal_local"


def _ensure_aiohttp_stub() -> None:
    """Provide a minimal aiohttp stub when running without third-party deps."""
    try:
        import aiohttp  # noqa: F401
    except ModuleNotFoundError:
        stub = types.ModuleType("aiohttp")

        class ClientError(Exception):
            pass

        class ClientTimeout:
            def __init__(self, total: float | None = None) -> None:
                self.total = total

        class ClientSession:
            pass

        stub.ClientError = ClientError
        stub.ClientTimeout = ClientTimeout
        stub.ClientSession = ClientSession
        sys.modules["aiohttp"] = stub


def _load_api_module():
    _ensure_aiohttp_stub()
    spec = importlib.util.spec_from_file_location("saocal_api", COMPONENT_DIR / "api.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["saocal_api"] = module
    spec.loader.exec_module(module)
    return module


class _FakeResponse:
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self._body = body

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def text(self) -> str:
        return self._body

    async def json(self, content_type=None):
        return json.loads(self._body)


class _FakeSession:
    def __init__(self, response: _FakeResponse) -> None:
        self._response = response
        self.last_url: str | None = None

    def get(self, url, headers=None, timeout=None, allow_redirects=False):
        self.last_url = url
        return self._response


class TestSaoCalApiClient(unittest.IsolatedAsyncioTestCase):
    """Tests for SaoCalLocalApiClient without Home Assistant runtime."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.api = _load_api_module()

    def test_url_normalization(self) -> None:
        self.assertEqual(
            self.api.build_get_all_url("10.5.25.61", 5333, "saocal/"),
            "http://10.5.25.61:5333/saocal/get/all",
        )
        self.assertEqual(
            self.api.build_get_all_url("fe80::1", 5333, "/saocal"),
            "http://[fe80::1]:5333/saocal/get/all",
        )

    async def test_async_get_all_success(self) -> None:
        sample = {
            "SRN": 241302796,
            "DID": "M241302796",
            "CNA": "SaoCal 250",
            "MAN": "Husty",
            "FLO": 0,
            "RES": 2541,
            "PRS": 40,
        }
        session = _FakeSession(_FakeResponse(200, json.dumps(sample)))
        client = self.api.SaoCalLocalApiClient(session, "10.5.25.61", 5333, "/saocal")
        result = await client.async_get_all()
        self.assertEqual(session.last_url, "http://10.5.25.61:5333/saocal/get/all")
        self.assertEqual(result["SRN"], 241302796)
        self.assertEqual(result["RES"], 2541)

    async def test_async_get_all_http_error(self) -> None:
        session = _FakeSession(_FakeResponse(500, "internal error"))
        client = self.api.SaoCalLocalApiClient(session, "10.5.25.61")
        with self.assertRaises(self.api.SaoCalConnectionError):
            await client.async_get_all()

    async def test_async_get_all_missing_serial(self) -> None:
        session = _FakeSession(_FakeResponse(200, json.dumps({"FLO": 0})))
        client = self.api.SaoCalLocalApiClient(session, "10.5.25.61")
        with self.assertRaises(self.api.SaoCalInvalidResponseError):
            await client.async_get_all()

    async def test_async_get_all_invalid_json(self) -> None:
        session = _FakeSession(_FakeResponse(200, "not json"))
        client = self.api.SaoCalLocalApiClient(session, "10.5.25.61")
        with self.assertRaises(self.api.SaoCalInvalidResponseError):
            await client.async_get_all()


class TestIntegrationMetadata(unittest.TestCase):
    """Validate manifest, HACS config, and translation files."""

    def test_json_files_valid_and_keys_aligned(self) -> None:
        manifest = json.loads((COMPONENT_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["domain"], "saocal_local")
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["iot_class"], "local_polling")

        hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
        self.assertEqual(hacs["name"], "SaoCal Local")

        strings = json.loads((COMPONENT_DIR / "strings.json").read_text(encoding="utf-8"))
        pl = json.loads((COMPONENT_DIR / "translations" / "pl.json").read_text(encoding="utf-8"))
        en = json.loads((COMPONENT_DIR / "translations" / "en.json").read_text(encoding="utf-8"))

        for lang_data in (pl, en):
            self.assertEqual(
                set(strings["entity"]["sensor"].keys()),
                set(lang_data["entity"]["sensor"].keys()),
            )
            self.assertEqual(
                set(strings["entity"]["binary_sensor"].keys()),
                set(lang_data["entity"]["binary_sensor"].keys()),
            )


if __name__ == "__main__":
    unittest.main()
