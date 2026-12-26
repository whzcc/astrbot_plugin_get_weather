import asyncio
import unittest
from pathlib import Path
from io import BytesIO
from PIL import Image
import httpx
from weather import normalize_host, WeatherError, parse_query, parse_forecast, render_forecast, QWeather, auth_headers

ROW = {"forecastTime":"2026-12-25T22:00:00+08:00", "temperature":{"value":12.3,"unit":"°C"}, "condition":{"text":"Clear","code":"100"}, "precipitation":{"probability":0.1}}
class WeatherTest(unittest.IsolatedAsyncioTestCase):
    def test_host(self):
        self.assertEqual(normalize_host("abc.xy.qweatherapi.com"),"https://abc.xy.qweatherapi.com")
        for host in ("https://bad.example", "http://abc.qweatherapi.com", "https://abc.qweatherapi.com@evil.test", "https://abc.qweatherapi.com:bad", "https://abc.qweatherapi.com/path"):
            with self.subTest(host=host), self.assertRaises(WeatherError):
                normalize_host(host)
    def test_query(self):
        self.assertEqual(parse_query("广州 72小时"), ("广州",72))
        self.assertEqual(parse_query("New York"), ("New York",12))
    def test_missing_key(self):
        with self.assertRaises(WeatherError): auth_headers({})
    def test_auth_modes(self):
        self.assertEqual(auth_headers({"auth_mode":"api_key","qweather_api_key":" test "}),{"X-QW-Api-Key":"test"})
        self.assertEqual(auth_headers({"qweather_api_key":"legacy"}),{"X-QW-Api-Key":"legacy"})
        with self.assertRaisesRegex(WeatherError,"认证方式无效"):
            auth_headers({"auth_mode":"typo","qweather_api_key":"key"})
        with self.assertRaisesRegex(WeatherError,"JWT 配置错误"):
            auth_headers({"auth_mode":"jwt","qweather_api_key":"key"})
    def test_jwt(self):
        import jwt
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        key=Ed25519PrivateKey.generate()
        pem=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode()
        config={"auth_mode":"jwt","jwt_credential_id":"test","jwt_developer_id":"developer","jwt_project_id":"project","jwt_private_key":pem}
        token=auth_headers(config)["Authorization"].split()[1]
        self.assertEqual(jwt.get_unverified_header(token)["kid"],"test")
        claims=jwt.decode(token,key.public_key(),algorithms=["EdDSA"])
        self.assertEqual(claims["sub"],"project")
        self.assertEqual(claims["iss"],"developer")
        self.assertEqual(claims["exp"]-claims["iat"],630)
        self.assertEqual(jwt.get_unverified_header(token)["alg"],"EdDSA")
        config["jwt_private_key"]=pem.replace("\n","\\n")
        jwt.decode(auth_headers(config)["Authorization"].split()[1],key.public_key(),algorithms=["EdDSA"])
        from cryptography.hazmat.primitives.asymmetric.ed448 import Ed448PrivateKey
        config["jwt_private_key"]=Ed448PrivateKey.generate().private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode()
        with self.assertRaisesRegex(WeatherError,"JWT 配置错误"):
            auth_headers(config)
    def test_render(self):
        f=parse_forecast("Guangzhou",{"hours":[ROW]},12)
        font=Path("SourceHanSansCN-Regular.otf")
        if not font.exists():
            font=Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
        if not font.exists():
            self.skipTest("font not present")
        self.assertEqual(Image.open(BytesIO(render_forecast(f,font))).format,"JPEG")
    def test_invalid_response(self):
        with self.assertRaises(WeatherError): parse_forecast("A",{"hours":[]},12)
    async def test_api(self):
        seen=[]
        def handle(req):
            seen.append(req)
            self.assertEqual(req.headers["X-QW-Api-Key"],"key")
            if req.url.path=="/geo/v2/city/lookup":
                return httpx.Response(200,json={"code":"200","location":[{"name":"广州","lat":"23.12","lon":"113.26"}]})
            self.assertEqual(req.url.path,"/weather/v1/hourly/23.12/113.26")
            self.assertEqual(req.url.params["hours"],"12")
            return httpx.Response(200,json={"hours":[ROW],"metadata":{"attributions":["source"]}})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            f=await QWeather({"qweather_api_host":"x.qweatherapi.com","qweather_api_key":"key"},client).forecast("广州")
        self.assertEqual(len(seen),2)
        self.assertEqual(f.hours[0].temp,12.3)
        self.assertEqual(f.attribution,("source",))
    async def test_auth_error(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(401))) as client:
            with self.assertRaisesRegex(WeatherError,"认证"):
                await QWeather({"qweather_api_host":"x.qweatherapi.com","qweather_api_key":"secret"},client).forecast("广州")

    def test_optional_columns(self):
        from weather import tool_forecast
        row=dict(ROW,feelsLike={"value":8,"unit":"°C"},humidity=.72,cloudCover=0,
                 wind={"direction":{"compass":"sw"},"speed":{"value":3.2,"unit":"m/s"}},
                 precipitation={"amount":{"value":0,"unit":"mm"},"probability":0},
                 pressure={"value":1000,"unit":"hPa"},visibility={"value":8000,"unit":"m"})
        data={"hours":[row,ROW],"metadata":{"updateTime":"2026-12-25T20:00Z"}}
        result=tool_forecast(parse_forecast("广州",data,12))
        self.assertIn("0%|8|72|SW|3.2|0|1000|8000|0",result)
        self.assertIn("更新时间",result)
        self.assertIn("10%|-|-|-|-|-|-|-|-",result)
        invalid=dict(ROW,wind={"speed":{"value":10,"unit":"km/h"}},humidity=2,cloudCover=float("nan"))
        result=tool_forecast(parse_forecast("广州",{"hours":[invalid]*168},168))
        for label in ("湿度","风速","云量","更新时间"):
            self.assertNotIn(label,result)
        self.assertEqual(result.count("12-25 22:00"),168)

    async def test_status_and_timeout(self):
        for code,msg in [(403,"认证失败"),(402,"限额"),(429,"限额"),(200,"认证失败")]:
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(code,json={"code":"401"}))) as client:
                with self.assertRaisesRegex(WeatherError,msg):
                    await QWeather({"qweather_api_host":"a.qweatherapi.com","qweather_api_key":"test"},client).forecast("广州")
        def timeout(r): raise httpx.ReadTimeout("timeout")
        async with httpx.AsyncClient(transport=httpx.MockTransport(timeout)) as client:
            with self.assertRaisesRegex(WeatherError,"超时"):
                await QWeather({"qweather_api_host":"a.qweatherapi.com","qweather_api_key":"test"},client).forecast("广州")
