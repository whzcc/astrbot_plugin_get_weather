import asyncio, json, time
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
import httpx, jwt
from astrbot.core import LogBroker, db_helper
from astrbot.core.core_lifecycle import AstrBotCoreLifecycle
from astrbot.dashboard.server import AstrBotDashboard

NAME="astrbot_plugin_get_weather"
BASE=f"/api/v1/plugins/extensions/{NAME}/auth/"
async def main():
    core=AstrBotCoreLifecycle(LogBroker(),db_helper)
    await asyncio.wait_for(core.initialize(),45)
    plugin=next(s.star_cls for s in core.star_context.get_all_stars() if s.name==NAME)
    await plugin.client.aclose()
    def fixture(req):
        assert req.headers.get("Authorization") or req.headers.get("X-QW-Api-Key")
        if req.url.path.startswith("/geo/"):
            return httpx.Response(200,json={"location":[{"name":"广州","lat":"23.12","lon":"113.26"}]})
        return httpx.Response(200,json={"hours":[{"forecastTime":"2026-12-26T10:00+08:00","temperature":{"value":20,"unit":"°C"},"condition":{"text":"晴"}}]})
    plugin.client=httpx.AsyncClient(transport=httpx.MockTransport(fixture))
    dash=AstrBotDashboard(core,db_helper,asyncio.Event())
    token=jwt.encode({"username":"qa-admin","exp":int(time.time())+1800},dash._jwt_secret,algorithm="HS256")
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=dash.asgi_app),base_url="http://test") as c:
            for method,path in [("GET","state"),("POST","generate"),("POST","save")]:
                res=await c.request(method,BASE+path,json={} if method=="POST" else None)
                assert res.status_code==401,(path,res.status_code)
            print("UNAUTHENTICATED REQUESTS REJECTED",flush=True)
            c.headers["Authorization"]="Bearer "+token
            res=await c.get(f"/api/v1/plugins/{NAME}/views/setup")
            assert res.status_code==200,res.status_code
            view=res.json()["data"]
            assert view["target"]=="plugin_page" and view["name"]=="setup"
            asset=await c.get(view["content_path"])
            assert asset.status_code==200 and "天气服务配置" in asset.text and "AstrBotPluginView" in asset.text
            assert asset.text.index("bridge-sdk.js") < asset.text.index("let bridge;")
            print("PLUGIN PAGE DISCOVERY, SDK ORDER AND CONTENT PASSED",flush=True)
            def safe(res):
                if res.status_code!=200:raise AssertionError((res.status_code,res.text[:400]))
                data=res.json()
                assert "PRIVATE KEY" not in res.text
                assert "qa-only" not in res.text
                return data
            s=safe(await c.get(BASE+"state"))
            assert not s["active"] and not s["draft"],"Run only in a fresh isolated runtime"
            update="/api/v1/plugins/config"
            res=await c.put(update,json={"plugin_id":NAME,"config":{"auth_mode":"jwt","qweather_api_host":"qa.qweatherapi.com"}})
            assert res.status_code==200,(res.status_code,res.text[:200])
            plugin=next(s.star_cls for s in core.star_context.get_all_stars() if s.name==NAME)
            state=safe(await c.get(BASE+"state"))
            assert state["active"]["source"]=="managed"
            original=state["active"]["id"]
            assert not state["credential"] and not plugin.settings["jwt_private_key"]
            res=await c.put(update,json={"plugin_id":NAME,"config":{"jwt_developer_id":"QTEST","jwt_project_id":"project","jwt_credential_id":"kid"}})
            assert res.status_code==200,(res.status_code,res.text[:200])
            plugin=next(s.star_cls for s in core.star_context.get_all_stars() if s.name==NAME)
            state=safe(await c.get(BASE+"state"))
            assert state["active"]["id"]==original and state["credential"]=="kid"
            await plugin.client.aclose()
            plugin.client=httpx.AsyncClient(transport=httpx.MockTransport(fixture))
            assert (await plugin.wizard.test({"mode":"jwt","host":"qa.qweatherapi.com","developer":"QTEST","project":"project","credential":"kid","source":"active","key_id":original},plugin.client,"qa-admin"))["hours"]==1
            print("NATIVE JWT FIRST SETUP, ID SAVE, AND KEY REUSE PASSED",flush=True)
            s=safe(await c.post(BASE+"generate",json={"replace":True}))
            p={"mode":"jwt","host":"qa.qweatherapi.com","developer":"QTEST","project":"project","credential":"kid","source":"draft","key_id":s["draft"]["id"]}
            assert (await c.post(BASE+"save",json=p)).status_code==400
            result=safe(await c.post(BASE+"test",json=p))
            assert result["hours"]==1
            s=safe(await c.post(BASE+"save",json=p))
            assert s["active"]["id"]==p["key_id"] and not s["draft"]
            assert plugin.settings["jwt_private_key"]=="" and "PRIVATE KEY" in plugin.wizard.effective_settings()["jwt_private_key"]
            print("JWT GENERATED, VERIFIED, SAVED",flush=True)
            p={"mode":"api_key","host":"qa.qweatherapi.com","api_key":"qa-only"}
            safe(await c.post(BASE+"test",json=p))
            s=safe(await c.post(BASE+"save",json=p))
            assert s["has_api_key"] and s["mode"]=="api_key"
            print("API KEY VALIDATED, SAVED, NOT RETURNED",flush=True)
            # Real native configuration route merges fields and reloads plugin.
            update = "/api/v1/plugins/config"
            config = {"auth_mode":"jwt", "qweather_api_host":"qa.qweatherapi.com"}
            # Reuse the previously verified key rather than silently rotate it.
            res = await c.put(update,json={"plugin_id":NAME,"config":config})
            assert res.status_code == 200, (res.status_code,res.text[:200])
            fresh = next(s.star_cls for s in core.star_context.get_all_stars() if s.name==NAME)
            assert fresh is not plugin
            assert fresh.wizard.state()["active"]["id"] == s["active"]["id"]
            assert "PRIVATE KEY" in fresh.wizard.effective_settings()["jwt_private_key"]
            print("NATIVE CONFIG SAVE AND RELOAD PRESERVED MANAGED KEY",flush=True)
            print("DASHBOARD API SMOKE PASSED",flush=True)
    finally:
        await core.stop()
        await db_helper.engine.dispose()
asyncio.run(main())
