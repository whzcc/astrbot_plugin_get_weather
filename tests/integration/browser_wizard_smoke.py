import asyncio, json, time, os
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
import httpx, jwt, uvicorn
from playwright.async_api import async_playwright
from astrbot.core import LogBroker, db_helper
from astrbot.core.core_lifecycle import AstrBotCoreLifecycle
from astrbot.dashboard.server import AstrBotDashboard
NAME="astrbot_plugin_get_weather"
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
    server=uvicorn.Server(uvicorn.Config(dash.asgi_app,host="127.0.0.1",port=18765,log_level="warning",access_log=False))
    serve=asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.1)
        async with async_playwright() as playwright:
            browser=await playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            context=await browser.new_context(viewport={"width":1100,"height":850},permissions=["clipboard-read","clipboard-write"])
            # A short-lived test Dashboard token, not any real user account.
            await context.add_init_script("localStorage.setItem('token',"+json.dumps(token)+");")
            page=await context.new_page()
            page.on("pageerror",lambda err:print("PAGE ERROR",type(err).__name__,flush=True))
            await page.goto("http://127.0.0.1:18765/plugin-view/"+NAME+"/setup",wait_until="domcontentloaded")
            frame=page.frame_locator("iframe").first
            await frame.locator("#generate").wait_for(timeout=20000)
            await frame.locator("#generate").click(timeout=15000)
            await frame.locator("#publicKey").wait_for()
            public=await frame.locator("#publicKey").input_value()
            assert "BEGIN PUBLIC KEY" in public and "PRIVATE KEY" not in public
            await frame.locator("#copy").click()
            await frame.locator("#host").fill("qa.qweatherapi.com")
            await frame.locator("#developer").fill("QTEST")
            await frame.locator("#project").fill("project")
            await frame.locator("#credential").fill("kid")
            await frame.locator("#test").click()
            await frame.locator("#status").get_by_text("连接成功",exact=False).wait_for(timeout=15000)
            await page.screenshot(path="/tmp/weather-wizard-dashboard.png",full_page=True)
            await frame.locator("#save").click()
            await frame.locator("#status").get_by_text("配置已保存",exact=False).wait_for(timeout=15000)
            assert plugin.settings["jwt_private_key"]==""
            print("REAL WEBUI JWT generation, copy, test, save passed",flush=True)
            await page.reload(wait_until="domcontentloaded")
            await frame.locator("#publicKey").wait_for(timeout=20000)
            assert await frame.locator("#publicKey").input_value()==public
            await frame.locator('input[value="api_key"]').check()
            await frame.locator("#apiKey").fill("qa-only")
            await frame.locator("#test").click()
            await frame.locator("#status").get_by_text("连接成功",exact=False).wait_for(timeout=15000)
            await frame.locator("#save").click()
            await frame.locator("#status").get_by_text("配置已保存",exact=False).wait_for(timeout=15000)
            assert plugin.settings["auth_mode"]=="api_key"
            print("REAL WEBUI reload, API Key test and save passed",flush=True)
            await page.set_viewport_size({"width":390,"height":844})
            await page.screenshot(path="/tmp/weather-wizard-mobile.png",full_page=True)
            await browser.close()
    finally:
        server.should_exit=True
        await asyncio.wait_for(serve,10)
        await core.stop()
        await db_helper.engine.dispose()
asyncio.run(main())
