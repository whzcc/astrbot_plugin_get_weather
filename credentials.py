"""Server-side credential wizard. Never return private key or API key to the view."""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .weather import QWeather, WeatherError, auth_headers, normalize_host

AUTH_FIELDS = ("auth_mode", "qweather_api_host", "qweather_api_key", "jwt_developer_id",
               "jwt_project_id", "jwt_credential_id", "jwt_private_key", "jwt_managed_key_id")


def _load_key(pem: str) -> Ed25519PrivateKey:
    try:
        key = serialization.load_pem_private_key(pem.replace("\\n", "\n").strip().encode(), None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError("wrong key kind")
        return key
    except (ValueError, TypeError) as exc:
        raise WeatherError("无法读取 Ed25519 私钥。请重新生成或检查原有配置。") from None


def _public(pem: str) -> dict:
    public = _load_key(pem).public_key()
    der = public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return {"id": hashlib.sha256(der).hexdigest(),
            "pem": public.public_bytes(serialization.Encoding.PEM,
               serialization.PublicFormat.SubjectPublicKeyInfo).decode()}


def _write_private(path: Path, pem: str) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".weather-key-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(pem)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


class CredentialWizard:
    def __init__(self, config, directory: Path):
        self.config = config
        self.directory = directory
        self.draft_file = directory / "draft.pem"
        self.lock = asyncio.Lock()
        self._tested = None

    def _active_path(self, key_id: str) -> Path:
        if not re.fullmatch(r"[a-f0-9]{64}", key_id):
            raise WeatherError("密钥标识无效。")
        return self.directory / (key_id + ".pem")

    @staticmethod
    def _read(path: Path) -> str:
        try:
            if path.is_symlink() or path.stat().st_size > 4096:
                raise OSError("invalid key file")
            pem = path.read_text(encoding="utf-8")
            _load_key(pem)
            return pem
        except (OSError, UnicodeError):
            raise WeatherError("服务器密钥文件无法读取，请管理员检查权限、恢复密钥备份或重新创建凭据。") from None

    def effective_settings(self) -> dict:
        snapshot = dict(self.config)
        if snapshot.get("auth_mode") == "jwt" and not snapshot.get("jwt_private_key"):
            key_id = snapshot.get("jwt_managed_key_id")
            if key_id:
                snapshot["jwt_private_key"] = self._read(self._active_path(key_id))
        return snapshot

    def _active_public(self) -> dict | None:
        pem = str(self.config.get("jwt_private_key") or "")
        if pem:
            return {**_public(pem), "source": "manual"}
        key_id = str(self.config.get("jwt_managed_key_id") or "")
        if key_id:
            return {**_public(self._read(self._active_path(key_id))), "source": "managed"}
        return None

    def _draft_public(self) -> dict | None:
        if self.draft_file.exists():
            return _public(self._read(self.draft_file))
        return None

    def state(self) -> dict:
        error = ""
        try:
            active = self._active_public()
        except WeatherError as exc:
            active, error = None, str(exc)
        try:
            draft = self._draft_public()
        except WeatherError as exc:
            draft, error = None, str(exc)
        return {
            "mode": self.config.get("auth_mode", "api_key" if self.config.get("qweather_api_key") else "jwt"),
            "host": self.config.get("qweather_api_host", ""),
            "developer": self.config.get("jwt_developer_id", ""),
            "project": self.config.get("jwt_project_id", ""),
            "credential": self.config.get("jwt_credential_id", ""),
            "has_api_key": bool(self.config.get("qweather_api_key")),
            "active": active, "draft": draft, "warning": error,
        }

    async def generate(self, replace: bool) -> dict:
        async with self.lock:
            state = self.state()
            if state["draft"] and not replace:
                return state
            if (state["active"] or state["warning"]) and not replace:
                raise WeatherError("已有密钥，请先确认生成新密钥。")
            key = Ed25519PrivateKey.generate()
            pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()).decode()
            _write_private(self.draft_file, pem)
            self._tested = None
            return self.state()

    async def prepare_native(self) -> dict | None:
        """Provision once on native config reload, without needing a JWT credential yet."""
        async with self.lock:
            if self.config.get("auth_mode") != "jwt" or not str(self.config.get("qweather_api_host") or "").strip():
                return None
            normalize_host(self.config["qweather_api_host"])
            active = self._active_public()  # Invalid existing keys must never be replaced silently.
            if active:
                return {**active, "created": False}
            if self.draft_file.exists():
                pem = self._read(self.draft_file)
            else:
                key = Ed25519PrivateKey.generate()
                pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                        serialization.NoEncryption()).decode()
                _write_private(self.draft_file, pem)
            public = _public(pem)
            _write_private(self._active_path(public["id"]), pem)
            old = self.config.get("jwt_managed_key_id", "")
            try:
                self.config["jwt_managed_key_id"] = public["id"]
                self.config.save_config()
            except Exception:
                self.config["jwt_managed_key_id"] = old
                raise WeatherError("无法保存密钥标识，请检查插件配置权限。") from None
            self._tested = None
            try:
                self.draft_file.unlink(missing_ok=True)
            except OSError:
                pass
            return {**public, "source": "managed", "created": True}

    @staticmethod
    def _field(payload: dict, name: str, limit=200) -> str:
        value = payload.get(name, "")
        if not isinstance(value, str) or len(value) > limit:
            raise WeatherError("配置字段格式无效。")
        return value.strip()

    def _candidate(self, payload: dict) -> tuple[dict, str]:
        if not isinstance(payload, dict):
            raise WeatherError("配置格式无效。")
        mode = self._field(payload, "mode")
        if mode not in ("jwt", "api_key"):
            raise WeatherError("请选择认证方式。")
        candidate = dict(self.config)
        candidate.update(auth_mode=mode, qweather_api_host=normalize_host(self._field(payload, "host")).removeprefix("https://"))
        source = ""
        if mode == "api_key":
            key = self._field(payload, "api_key", 512)
            if key:
                candidate["qweather_api_key"] = key
            if not candidate.get("qweather_api_key"):
                raise WeatherError("请输入 API Key。")
        else:
            source = self._field(payload, "source")
            selected = self._field(payload, "key_id")
            if source == "draft":
                pem = self._read(self.draft_file)
            elif source == "active":
                pem = str(self.effective_settings().get("jwt_private_key") or "")
                if not pem:
                    # An active key can be reused when switching back from API Key.
                    pem = str(self.config.get("jwt_private_key") or "")
                    if not pem and self.config.get("jwt_managed_key_id"):
                        pem = self._read(self._active_path(self.config["jwt_managed_key_id"]))
            else:
                raise WeatherError("请先生成或选择密钥。")
            if not pem or _public(pem)["id"] != selected:
                raise WeatherError("密钥已变更，请刷新页面后重试。")
            for field, name in (("jwt_developer_id", "developer"), ("jwt_project_id", "project"), ("jwt_credential_id", "credential")):
                value = self._field(payload, name)
                if not value:
                    raise WeatherError("请填写开发者、项目、凭据 ID。")
                candidate[field] = value
            candidate["jwt_private_key"] = pem
            if source == "draft":
                candidate["jwt_managed_key_id"] = selected
        auth_headers(candidate)  # Local validation; no request and no secrets returned.
        return candidate, source

    def _digest(self, candidate: dict, source: str, username: str) -> str:
        value = [username, source, [candidate.get(k, "") for k in AUTH_FIELDS],
                 [self.config.get(k, "") for k in AUTH_FIELDS]]
        return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()

    async def test(self, payload: dict, client, username: str) -> dict:
        async with self.lock:
            self._tested = None
            config, source = self._candidate(payload)
            snapshot = self._digest(config, source, username)
            forecast = await QWeather(config, client).forecast("广州", 12)
            if snapshot != self._digest(config, source, username):
                raise WeatherError("配置在测试期间发生变更，请刷新后重新测试。")
            self._tested = (snapshot, time.monotonic())
            return {"place": forecast.place, "hours": len(forecast.hours)}

    async def save(self, payload: dict, username: str) -> dict:
        async with self.lock:
            candidate, source = self._candidate(payload)
            if (not self._tested or self._tested[0] != self._digest(candidate, source, username)
                    or time.monotonic() - self._tested[1] > 600):
                raise WeatherError("请先测试当前配置，测试结果有效期为 10 分钟。")
            updates = {k: candidate.get(k, "") for k in AUTH_FIELDS}
            if source == "draft":
                _write_private(self._active_path(candidate["jwt_managed_key_id"]), candidate["jwt_private_key"])
                updates["jwt_private_key"] = ""
            elif source == "active" and self.config.get("jwt_managed_key_id") and not self.config.get("jwt_private_key"):
                updates["jwt_private_key"] = ""
            old = {k: self.config.get(k, "") for k in AUTH_FIELDS}
            try:
                self.config.update(updates)
                self.config.save_config()
            except Exception:
                self.config.update(old)
                raise WeatherError("配置保存失败，原配置已恢复。请检查磁盘权限。") from None
            self._tested = None
            if source == "draft":
                try:
                    self.draft_file.unlink(missing_ok=True)
                except OSError:
                    pass
                # Do not leave previous managed private keys behind after a successful rotation.
                previous = old.get("jwt_managed_key_id")
                if previous and previous != candidate["jwt_managed_key_id"]:
                    try:
                        self._active_path(previous).unlink(missing_ok=True)
                    except (OSError, WeatherError):
                        pass
            return self.state()
