import asyncio
import importlib
import sys
import types
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from astrbot.core.star.star_handler import star_handlers_registry
from astrbot.core.star.filter.command import CommandFilter, GreedyStr

name = "maintenance_plugin"
pkg = types.ModuleType(name)
pkg.__path__ = [str(Path(__file__).resolve().parents[1])]
sys.modules[name] = pkg
m = importlib.import_module(name + ".main")

class Event:
    def __init__(self, text, wake=False, session="test:GroupMessage:1"):
        self.text = text
        self.is_at_or_wake_command = wake
        self.unified_msg_origin = session
        self.extra = {}
        self.stopped = False
        self.send = AsyncMock()
    def get_message_str(self): return self.text
    def get_extra(self, key): return self.extra.get(key)
    def set_extra(self, key, value): self.extra[key] = value
    def stop_event(self): self.stopped = True
    def plain_result(self, text): return text
    def chain_result(self, chain): return chain

async def collect(gen):
    return [x async for x in gen]

class FrameworkTest(IsolatedAsyncioTestCase):
    async def test_triggers(self):
        plugin = m.Weather(None, {})
        self.addAsyncCleanup(plugin.terminate)
        self.assertFalse(m.ListenerEnabled().filter(Event("天气 广州"), {}))
        self.assertTrue(m.CommandEnabled().filter(Event("天气 广州", True), {}))
        plugin.settings["enable_event_listener"] = True
        self.assertTrue(m.ListenerEnabled().filter(Event("天气 广州"), {}))
        self.assertFalse(m.ListenerEnabled().filter(Event("天气 广州", True), {}))
        self.assertFalse(m.ListenerEnabled().filter(Event("你好"), {}))
        event = Event("天气", True)
        self.assertIn("用法", (await collect(plugin.weather_command(event, "")))[0])
        self.assertTrue(event.stopped)
        self.assertEqual(await collect(plugin.weather_command(event, "")), [])
        plugin.settings["enable_command"] = False
        self.assertFalse(m.CommandEnabled().filter(event, {}))
        plugin.settings["enable_llm_tool"] = False
        self.assertIn("关闭", await plugin.weather_tool(Event("天气"), "广州"))

    async def test_tool_success_and_same_event_dedup(self):
        import httpx
        plugin = m.Weather(None, {"qweather_api_host":"qa.qweatherapi.com","qweather_api_key":"qa-only"})
        await plugin.client.aclose()
        calls=[]
        def fixture(req):
            calls.append(req)
            if req.url.path.startswith("/geo/"):
                return httpx.Response(200,json={"location":[{"name":"广州","lat":"23.12","lon":"113.26"}]})
            return httpx.Response(200,json={"hours":[{"forecastTime":"2026-12-26T10:00+08:00","temperature":{"value":20,"unit":"°C"},"condition":{"text":"晴"},"precipitation":{"probability":0.1}}]})
        plugin.client=httpx.AsyncClient(transport=httpx.MockTransport(fixture))
        self.addAsyncCleanup(plugin.terminate)
        event=Event("广州天气")
        result, duplicate = await asyncio.gather(plugin.weather_tool(event,"广州",12), plugin.weather_tool(event,"广州",12))
        self.assertEqual(result, duplicate)
        self.assertIn("20.0°C",result)
        self.assertEqual(result,await plugin.weather_tool(event,"广州",12))
        self.assertEqual(len(calls),2)
        self.assertEqual(event.send.await_count,1)
        self.assertIn("参数无效",await plugin.weather_tool(event,"广州",True))

    async def test_failure_grounding(self):
        plugin=m.Weather(None,{})
        self.addAsyncCleanup(plugin.terminate)
        event=Event("天气")
        result=await plugin.weather_tool(event,"广州")
        for term in ("API Host","单独注明","无有效预报"):
            self.assertIn(term,result)
        event.send.assert_not_awaited()
