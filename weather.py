"""QWeather v1 client and deterministic forecast rendering."""
from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from PIL import Image, ImageDraw, ImageFont


class WeatherError(Exception):
    """An actionable, credential-free error."""


def normalize_host(value: str) -> str:
    try:
        url = urlsplit(value.strip() if "://" in value else "https://" + value.strip())
        host, port = url.hostname or "", url.port
    except ValueError:
        raise WeatherError("无效的 API Host。") from None
    if (url.scheme != "https" or not host.endswith(".qweatherapi.com")
        or url.username or url.password or port or url.path not in ("", "/")
        or url.query or url.fragment):
        raise WeatherError("请填写和风天气控制台分配的专属 HTTPS API Host（*.qweatherapi.com）。")
    return "https://" + host


def auth_headers(config: dict) -> dict:
    # Legacy dictionaries without auth_mode and with an existing key remain usable.
    mode = config.get("auth_mode")
    if mode is None:
        mode = "api_key" if config.get("qweather_api_key") else "jwt"
    if mode not in ("jwt", "api_key"):
        raise WeatherError("认证方式无效，请在插件配置中选择 jwt 或 api_key。")
    if mode == "jwt":
        try:
            import jwt
            now = int(time.time())
            credential = str(config["jwt_credential_id"]).strip()
            developer = str(config["jwt_developer_id"]).strip()
            project = str(config["jwt_project_id"]).strip()
            key = str(config["jwt_private_key"]).replace("\\n", "\n").strip()
            if not all((credential, developer, project, key)):
                raise ValueError("missing JWT configuration")
            from cryptography.hazmat.primitives.serialization import load_pem_private_key
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            private_key = load_pem_private_key(key.encode("utf-8"), password=None)
            if not isinstance(private_key, Ed25519PrivateKey):
                raise ValueError("expected Ed25519 private key")
            token = jwt.encode({"iss": developer, "sub": project, "iat": now - 30,
                                "exp": now + 600}, private_key, algorithm="EdDSA",
                               headers={"kid": credential})
            return {"Authorization": "Bearer " + token}
        except Exception:
            raise WeatherError("JWT 配置错误，请检查凭据 ID、开发者 ID、项目 ID 与 Ed25519 私钥。") from None
    key = str(config.get("qweather_api_key", "")).strip()
    if not key:
        raise WeatherError("请先配置和风天气 API Key 或 JWT。")
    return {"X-QW-Api-Key": key}


@dataclass(frozen=True)
class Hour:
    clock: str
    temp: float
    condition: str
    code: str
    rain: float | None


@dataclass(frozen=True)
class Forecast:
    place: str
    hours: tuple[Hour, ...]
    attribution: tuple[str, ...]


def parse_query(value: str) -> tuple[str, int]:
    text = value.strip()
    match = re.search(r"(?:\s+|^)(12|24|48|72|168)\s*(?:小时|h)?$", text, re.I)
    if match and text[:match.start()].strip():
        return text[:match.start()].strip(), int(match.group(1))
    return text, 12


def parse_forecast(place: str, data: dict, count: int) -> Forecast:
    try:
        hours = []
        for row in data["hours"][:count]:
            dt = datetime.fromisoformat(row["forecastTime"].replace("Z", "+00:00"))
            temp = float(row["temperature"]["value"])
            if not math.isfinite(temp) or row["temperature"]["unit"] != "°C":
                raise ValueError("temperature")
            condition = row.get("condition") or {}
            rain = (row.get("precipitation") or {}).get("probability")
            rain = float(rain) if rain is not None else None
            if rain is not None and not 0 <= rain <= 1:
                rain = None
            hours.append(Hour(dt.strftime("%m-%d %H:%M"), temp,
                              str(condition.get("text") or "未知"), str(condition.get("code") or ""), rain))
        if not hours:
            raise ValueError("empty")
        attr = data.get("metadata", {}).get("attributions", [])
        return Forecast(place, tuple(hours), tuple(str(a) for a in attr if isinstance(a, str)))
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        raise WeatherError("和风天气返回了无法识别的预报数据。") from None


class QWeather:
    def __init__(self, config: dict, client: httpx.AsyncClient):
        self.config, self.client = config, client

    async def _get(self, path: str, params: dict) -> dict:
        host = normalize_host(str(self.config.get("qweather_api_host", "")))
        headers = auth_headers(self.config)
        try:
            response = await self.client.get(host + path, params=params, headers=headers)
            if response.status_code in (401, 403):
                raise WeatherError("和风天气认证失败，请检查 API Host、凭据及项目权限。")
            if response.status_code == 429:
                raise WeatherError("和风天气请求达到限额，请稍后重试。")
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("invalid response")
            if str(data.get("code", "200")) != "200":
                raise WeatherError("和风天气未返回有效结果，请检查地名或服务权限。")
            return data
        except httpx.TimeoutException:
            raise WeatherError("和风天气请求超时，请稍后重试。") from None
        except (httpx.HTTPError, ValueError):
            raise WeatherError("和风天气服务暂时不可用或返回无效数据。") from None

    async def forecast(self, city: str, count: int = 12) -> Forecast:
        if not city.strip() or len(city) > 120 or count not in (12, 24, 48, 72, 168):
            raise WeatherError("请输入有效地名，预报时长支持 12、24、48、72、168 小时。")
        data = await self._get("/geo/v2/city/lookup", {"location": city, "number": 1, "lang": "zh"})
        try:
            location = data["location"][0]
            lat, lon = float(location["lat"]), float(location["lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("coordinates")
        except (KeyError, TypeError, IndexError, ValueError):
            raise WeatherError("没有找到该地点，请尝试更明确的城市或区县名称。") from None
        place = " ".join(dict.fromkeys(str(location[k]) for k in ("country", "adm1", "adm2", "name") if location.get(k))).strip()
        result = await self._get(f"/weather/v1/hourly/{lat:.2f}/{lon:.2f}",
                                 {"hours": count, "localTime": "true", "lang": "zh"})
        return parse_forecast(place or city, result, count)


def render_forecast(forecast: Forecast, font_path: Path) -> bytes:
    # No shared files or global plotting state. Keep longer forecasts readable by sampling.
    rows = forecast.hours
    stride = max(1, math.ceil(len(rows) / 24))
    shown = list(rows[::stride])
    if shown[-1] is not rows[-1]:
        shown.append(rows[-1])
    width, height = max(900, len(shown) * 82 + 112), 520
    image = Image.new("RGB", (width, height), "#f4f7fa")
    draw = ImageDraw.Draw(image)
    def font(size):
        for candidate in (font_path, Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")):
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                continue
        raise WeatherError("缺少中文字体，已切换到文字预报。")
    title, body, small = font(34), font(19), font(15)
    draw.text((36, 26), f"{forecast.place} · {len(rows)} 小时天气", font=title, fill="#19364b")
    low, high = min(r.temp for r in rows), max(r.temp for r in rows)
    span = max(4, high - low + 2)
    bottom, top = 350, 115
    points = []
    for i, row in enumerate(shown):
        x = 64 + i * (width - 128) / max(1, len(shown) - 1)
        y = bottom - (row.temp - low + 1) / span * (bottom - top)
        points.append((x, y))
        draw.line((x, top, x, bottom + 15), fill="#dae3eb", width=1)
        date, _, clock = row.clock.partition(" ")
        draw.text((x, 370), date, font=small, fill="#344e63", anchor="mt")
        draw.text((x, 387), clock, font=small, fill="#344e63", anchor="mt")
        draw.text((x, 410), row.condition[:5], font=small, fill="#344e63", anchor="mt")
        if row.rain is not None:
            draw.text((x, 435), f"{row.rain:.0%}", font=small, fill="#447da6", anchor="mt")
    if len(points) > 1:
        draw.line(points, fill="#e47e35", width=5)
    for (x, y), row in zip(points, shown):
        draw.ellipse((x-5, y-5, x+5, y+5), fill="#e47e35")
        draw.text((x, y-10), f"{row.temp:.1f}°", font=body, fill="#19364b", anchor="mb")
    draw.text((36, 470), "数据：和风天气 · 当地时间 · 降水概率" + (" · 抽样展示" if stride > 1 else ""), font=small, fill="#506778")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=93)
    return buf.getvalue()
