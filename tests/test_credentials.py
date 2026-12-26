import asyncio
import importlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import types
from unittest import IsolatedAsyncioTestCase

import httpx
import jwt

package = "wizard_test_plugin"
module = types.ModuleType(package)
module.__path__ = [str(Path(__file__).resolve().parents[1])]
sys.modules[package] = module
creds = importlib.import_module(package + ".credentials")
weather = importlib.import_module(package + ".weather")


class Config(dict):
    def save_config(self):
        self.saved = dict(self)


class WizardTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / "credentials"
        self.config = Config(auth_mode="jwt", enable_event_listener=False)
        self.wizard = creds.CredentialWizard(self.config, self.directory)

    def payload(self, public, source="draft"):
        return {"mode":"jwt", "host":"qa.qweatherapi.com", "developer":"QTEST",
                "project":"project", "credential":"kid", "source":source, "key_id":public["id"]}

    def client(self, public=None, status=200):
        def fixture(req):
            if public:
                claims=jwt.decode(req.headers["Authorization"].split()[1], public["pem"],
                                   algorithms=["EdDSA"])
                self.assertEqual(claims["sub"],"project")
                self.assertEqual(jwt.get_unverified_header(req.headers["Authorization"].split()[1])["kid"],"kid")
                self.assertNotIn("X-QW-Api-Key",req.headers)
            else:
                self.assertEqual(req.headers["X-QW-Api-Key"],"test-key")
                self.assertNotIn("Authorization",req.headers)
            if status != 200:
                return httpx.Response(status)
            if req.url.path.startswith("/geo/"):
                return httpx.Response(200,json={"location":[{"name":"广州","lat":"23.12","lon":"113.26"}]})
            return httpx.Response(200,json={"hours":[{"forecastTime":"2026-12-26T10:00+08:00","temperature":{"value":20,"unit":"°C"},"condition":{"text":"晴"}}]})
        return httpx.AsyncClient(transport=httpx.MockTransport(fixture))

    async def test_generate_persist_and_concurrent(self):
        a,b = await asyncio.gather(self.wizard.generate(False), self.wizard.generate(False))
        self.assertEqual(a,b)
        self.assertNotIn("PRIVATE KEY",json.dumps(a))
        self.assertIn("PUBLIC KEY",a["draft"]["pem"])
        self.assertEqual(self.wizard.draft_file.stat().st_mode & 0o777,0o600)
        reloaded = creds.CredentialWizard(self.config,self.directory)
        self.assertEqual(reloaded.state(),a)
        self.assertIsNone(a["active"])

    async def test_jwt_test_save_restart_rotation(self):
        first=(await self.wizard.generate(False))["draft"]
        p=self.payload(first)
        with self.assertRaisesRegex(weather.WeatherError,"先测试"):
            await self.wizard.save(p,"admin")
        async with self.client(first) as client:
            await self.wizard.test(p,client,"admin")
        with self.assertRaisesRegex(weather.WeatherError,"先测试"):
            await self.wizard.save(p,"another")
        state=await self.wizard.save(p,"admin")
        self.assertEqual(state["active"]["id"],first["id"])
        self.assertFalse(state["draft"])
        self.assertEqual(self.config["jwt_private_key"],"")
        self.assertNotIn("PRIVATE KEY",json.dumps(self.config.saved))
        reloaded=creds.CredentialWizard(self.config,self.directory)
        self.assertIn("PRIVATE KEY",reloaded.effective_settings()["jwt_private_key"])
        self.assertEqual(reloaded.state()["active"]["id"],first["id"])
        with self.assertRaisesRegex(weather.WeatherError,"确认"):
            await reloaded.generate(False)
        draft=(await reloaded.generate(True))["draft"]
        self.assertNotEqual(draft["id"],first["id"])
        self.assertEqual(reloaded.state()["active"]["id"],first["id"])
        async with self.client(draft,401) as client:
            with self.assertRaisesRegex(weather.WeatherError,"认证失败"):
                await reloaded.test(self.payload(draft),client,"admin")
        self.assertEqual(reloaded.state()["active"]["id"],first["id"])
        async with self.client(draft) as client:
            await reloaded.test(self.payload(draft),client,"admin")
        await reloaded.save(self.payload(draft),"admin")
        self.assertEqual(reloaded.state()["active"]["id"],draft["id"])
        self.assertFalse(reloaded._active_path(first["id"]).exists())

    async def test_api_key_never_echoed(self):
        p={"mode":"api_key","host":"qa.qweatherapi.com","api_key":"test-key"}
        async with self.client() as client:
            await self.wizard.test(p,client,"admin")
        state=await self.wizard.save(p,"admin")
        self.assertTrue(state["has_api_key"])
        self.assertNotIn("test-key",json.dumps(state))
        self.assertFalse(self.config["enable_event_listener"])
        async with self.client() as client:
            await self.wizard.test(dict(p,api_key=""),client,"admin")
        await self.wizard.save(dict(p,api_key=""),"admin")
        self.assertEqual(self.config["qweather_api_key"],"test-key")

    async def test_stale_and_invalid_host(self):
        draft=(await self.wizard.generate(False))["draft"]
        p=self.payload(draft)
        async with self.client(draft) as client:
            await self.wizard.test(p,client,"admin")
            with self.assertRaises(weather.WeatherError):
                await self.wizard.save(dict(p,project="different"),"admin")
            await self.wizard.generate(True)
            with self.assertRaisesRegex(weather.WeatherError,"变更"):
                await self.wizard.test(p,client,"admin")
            fresh=(self.wizard.state()["draft"])
            with self.assertRaises(weather.WeatherError):
                await self.wizard.test(dict(self.payload(fresh),host="https://example.com"),client,"admin")

    async def test_save_failure_does_not_activate(self):
        draft=(await self.wizard.generate(False))["draft"]
        p=self.payload(draft)
        async with self.client(draft) as client:
            await self.wizard.test(p,client,"admin")
        def fail():raise OSError("disk unavailable")
        self.config.save_config=fail
        with self.assertRaisesRegex(weather.WeatherError,"保存失败"):
            await self.wizard.save(p,"admin")
        self.assertIsNone(self.wizard.state()["active"])
        self.assertEqual(self.wizard.state()["draft"]["id"],draft["id"])

    async def test_native_setup_persists_key_and_reuses_draft(self):
        self.assertIsNone(await self.wizard.prepare_native())
        self.config["qweather_api_host"] = "qa.qweatherapi.com"
        draft = (await self.wizard.generate(False))["draft"]
        public = await self.wizard.prepare_native()
        self.assertEqual(public["id"], draft["id"])
        self.assertTrue(public["created"])
        self.assertNotIn("PRIVATE KEY", json.dumps(public))
        self.assertNotIn("PRIVATE KEY", json.dumps(self.config.saved))
        self.assertFalse(self.wizard.draft_file.exists())
        restarted = creds.CredentialWizard(self.config, self.directory)
        again = await restarted.prepare_native()
        self.assertEqual(again["pem"], public["pem"])
        self.assertFalse(again["created"])
        self.assertEqual(restarted._active_path(public["id"]).stat().st_mode & 0o777, 0o600)
        self.config.update(jwt_developer_id="QTEST", jwt_project_id="project", jwt_credential_id="kid")
        async with self.client(public) as client:
            result = await weather.QWeather(restarted.effective_settings(), client).forecast("广州", 12)
        self.assertTrue(result.hours)

    async def test_native_api_mode_and_invalid_key_not_overwritten(self):
        self.config.update(auth_mode="api_key", qweather_api_host="qa.qweatherapi.com")
        self.assertIsNone(await self.wizard.prepare_native())
        self.config.update(auth_mode="jwt", jwt_private_key="invalid")
        with self.assertRaises(weather.WeatherError):
            await self.wizard.prepare_native()
        self.assertFalse(self.directory.exists())

    async def test_native_generated_key_and_failed_persistence(self):
        self.config["qweather_api_host"] = "qa.qweatherapi.com"
        def fail(): raise OSError("disk unavailable")
        self.config.save_config = fail
        with self.assertRaisesRegex(weather.WeatherError, "保存"):
            await self.wizard.prepare_native()
        self.assertIsNone(self.wizard.state()["active"])
        pending = self.wizard.state()["draft"]
        self.config.save_config = lambda: None
        self.assertEqual((await self.wizard.prepare_native())["id"], pending["id"])
