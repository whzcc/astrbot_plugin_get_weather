import asyncio, sys, os, uuid
from pathlib import Path
from datetime import datetime,timedelta,timezone
import httpx
from PIL import Image
from astrbot.core import LogBroker, db_helper
from astrbot.core.core_lifecycle import AstrBotCoreLifecycle
from astrbot.core.platform.sources.webchat.webchat_queue_mgr import webchat_queue_mgr as queues

async def main():
    core=AstrBotCoreLifecycle(LogBroker(), db_helper)
    await asyncio.wait_for(core.initialize(),45)
    print('PLUGINS:', [(s.name,s.initialized) for s in core.star_context.get_all_stars()],flush=True)
    stars={s.name:s.star_cls for s in core.star_context.get_all_stars()}
    print("INSTANCES", [(k,type(v).__name__) for k,v in stars.items()],flush=True)
    # Real WebChat adapter, queue & response serialization, not direct plugin callbacks.
    task=asyncio.create_task(core.start())
    await asyncio.sleep(1)
    async def chat(text,session="room-a"):
        mid=uuid.uuid4().hex
        q=queues.get_or_create_back_queue(mid,session)
        await queues.get_or_create_queue(session).put(("qa",session,{"message_id":mid,"message":[{"type":"plain","text":text}]}))
        replies=[]
        try:
            while True:
                item=await asyncio.wait_for(q.get(),12)
                if item["type"]=="end": break
                if item["type"]=="image":
                    p=Path("data/attachments")/item["data"].removeprefix("[IMAGE]")
                    with Image.open(p) as im: im.verify()
                replies.append((item["type"],item["data"]))
        finally:
            queues.remove_back_queue(mid)
        print("CHAT",repr(text),session,replies,flush=True)
        return replies
    try:
        w=stars["astrbot_plugin_wordle_2"]
        wx=stars["astrbot_plugin_get_weather"]
        def expect(reply, text, image=False):
            assert any(text in str(data) for kind,data in reply if kind=="plain"), reply
            if image: assert any(kind=="image" for kind,data in reply), reply
        assert not w.settings.get("enable_event_listener",False)
        assert not wx.settings.get("enable_event_listener",False)
        expect(await chat("/猜单词"), "开始 5 字母")
        expect(await chat("/猜单词 提示"), "提示：")
        expect(await chat("/猜单词 提示","room-b"), "尚未开始")
        expect(await chat("/猜单词"), "已有游戏")
        game=next(iter(w.sessions.values()))[0]
        guess=next(word for word in w.words[5] if word!=game.answer)
        expect(await chat(guess), "剩余 5 次", True)
        expect(await chat(guess), "已经猜过")
        expect(await chat("AB"), "5 个英文字母")
        expect(await chat(game.answer), "恭喜猜中", True)
        expect(await chat("/猜单词 重开 3"), "开始 3 字母")
        before=next(iter(w.sessions.values()))[0]
        expect(await chat("/猜单词 重开 99"), "该长度暂无词库")
        assert next(iter(w.sessions.values()))[0] is before
        expect(await chat("/猜单词 重开"), "开始 3 字母")
        assert next(iter(w.sessions.values()))[0].answer != before.answer
        expect(await chat("/猜单词 重开 4"), "开始 4 字母")
        expect(await chat("/猜单词 结束"), "游戏结束")
        expect(await chat("/猜单词 45"), "开始 45 字母")
        game=next(iter(w.sessions.values()))[0]
        expect(await chat(game.answer), "恭喜猜中", True)
        w.settings["enable_event_listener"]=True
        w.settings["enable_command"]=False
        expect(await chat("猜单词 6"), "开始 6 字母")
        expect(await chat("猜单词结束"), "游戏结束")
        expect(await chat("/抽明信片"), "this is a photo", True)
        expect(await chat("/天气 广州"), "专属 HTTPS API Host")
        await wx.client.aclose()
        requests=[]
        mode={"code":200}
        def weather_fixture(req):
            requests.append(req)
            assert req.headers["X-QW-Api-Key"]=="qa-only"
            if mode["code"]!=200: return httpx.Response(mode["code"])
            if req.url.path=="/geo/v2/city/lookup":
                return httpx.Response(200,json={"code":"200","location":[{"name":"广州","adm1":"广东","country":"中国","lat":"23.12","lon":"113.26"}]})
            assert req.url.path=="/weather/v1/hourly/23.12/113.26"
            count=int(req.url.params["hours"])
            assert req.url.params["localTime"]=="true"
            return httpx.Response(200,json={"metadata":{"attributions":["QA fixture"]},"hours":[{"forecastTime":(datetime(2026,12,26,tzinfo=timezone(timedelta(hours=8)))+timedelta(hours=i)).isoformat(),"temperature":{"value":12+i%9,"unit":"°C"},"condition":{"text":"晴","code":"100"},"precipitation":{"probability":0.1}} for i in range(count)]})
        wx.client=httpx.AsyncClient(transport=httpx.MockTransport(weather_fixture))
        wx.settings.update({"qweather_api_host":"qa.qweatherapi.com","qweather_api_key":"qa-only","auth_mode":"api_key","use_llm":False})
        for count in (12,24,48,72,168):
            expect(await chat(f"/天气 广州 {count}小时"), f"未来 {count} 小时", True)
        mode["code"]=429
        expect(await chat("/天气 广州"),"限额")
        mode["code"]=401
        expect(await chat("/天气 广州"),"认证失败")
        mode["code"]=200
        wx.settings["enable_event_listener"]=True
        wx.settings["enable_command"]=False
        expect(await chat("查询天气广州"),"未来 12 小时",True)
        print("ALL WEBCHAT ASSERTIONS PASSED; QWeather simulated transport only",flush=True)
    finally:
        await core.stop()
        task.cancel()
        await asyncio.gather(task,return_exceptions=True)
        await db_helper.engine.dispose()

asyncio.run(main())
