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
