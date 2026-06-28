from __future__ import annotations

import base64
import ctypes
import json
import os
import uuid
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


APP_DIR_NAME = "CopyBoard"
DATA_FILE_NAME = "data.json"
CRYPTPROTECT_UI_FORBIDDEN = 0x01


class DataProtectionError(RuntimeError):
    pass


class DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.c_void_p),
    ]


crypt32 = ctypes.WinDLL("crypt32", use_last_error=True) if os.name == "nt" else None
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None

if os.name == "nt":
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(DATA_BLOB),
        wintypes.LPCWSTR,
        ctypes.POINTER(DATA_BLOB),
        wintypes.LPVOID,
        wintypes.LPVOID,
        wintypes.DWORD,
        ctypes.POINTER(DATA_BLOB),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(DATA_BLOB),
        wintypes.LPVOID,
        ctypes.POINTER(DATA_BLOB),
        wintypes.LPVOID,
        wintypes.LPVOID,
        wintypes.DWORD,
        ctypes.POINTER(DATA_BLOB),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_data_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_DIR_NAME / DATA_FILE_NAME
    return Path.home() / f".{APP_DIR_NAME.lower()}" / DATA_FILE_NAME


def default_settings() -> dict[str, Any]:
    return {
        "theme": "light",
        "theme_configured": False,
        "monitor_index": 0,
        "edge": "right",
        "y_ratio": 0.5,
        "pinned": False,
        "show_content": True,
        "custom_colors": {},
        "panel_width": 620,
        "panel_height": 780,
        "placement_configured": False,
    }


def _blob_from_bytes(data: bytes) -> tuple[DATA_BLOB, ctypes.Array[Any]]:
    buffer = ctypes.create_string_buffer(data)
    blob = DATA_BLOB(
        len(data),
        ctypes.cast(buffer, ctypes.c_void_p),
    )
    return blob, buffer


def protect_text(text: str) -> str:
    if os.name != "nt":
        raise DataProtectionError("Windows data protection is required.")

    in_blob, _buffer = _blob_from_bytes(text.encode("utf-8"))
    out_blob = DATA_BLOB()

    ok = crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        "CopyBoard",
        None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise DataProtectionError(
            f"Could not encrypt text with Windows DPAPI. Error {ctypes.get_last_error()}."
        )

    try:
        encrypted = ctypes.string_at(out_blob.pbData, out_blob.cbData)
        return base64.b64encode(encrypted).decode("ascii")
    finally:
        kernel32.LocalFree(out_blob.pbData)


def unprotect_text(ciphertext: str) -> str:
    if os.name != "nt":
        raise DataProtectionError("Windows data protection is required.")

    encrypted = base64.b64decode(ciphertext.encode("ascii"))
    in_blob, _buffer = _blob_from_bytes(encrypted)
    out_blob = DATA_BLOB()

    ok = crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise DataProtectionError(
            f"Could not decrypt text with Windows DPAPI. Error {ctypes.get_last_error()}."
        )

    try:
        plain = ctypes.string_at(out_blob.pbData, out_blob.cbData)
        return plain.decode("utf-8")
    finally:
        kernel32.LocalFree(out_blob.pbData)


@dataclass(frozen=True)
class CopyItem:
    id: str
    title: str
    created_at: str
    updated_at: str
    visible: bool


class CopyBoardStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_data_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load()

    def _empty_data(self) -> dict[str, Any]:
        return {
            "version": 1,
            "settings": default_settings(),
            "items": [],
        }

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._empty_data()

        try:
            with self.path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            backup = self.path.with_suffix(".broken.json")
            try:
                os.replace(self.path, backup)
            except OSError:
                pass
            return self._empty_data()

        data.setdefault("version", 1)
        data.setdefault("settings", {})
        for key, value in default_settings().items():
            data["settings"].setdefault(key, value)
        data.setdefault("items", [])
        return data

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=2)
        os.replace(temp, self.path)

    def settings(self) -> dict[str, Any]:
        return dict(self.data["settings"])

    def update_settings(self, **settings: Any) -> None:
        self.data["settings"].update(settings)
        self.save()

    def list_items(self) -> list[CopyItem]:
        return [
            CopyItem(
                id=item["id"],
                title=item.get("title", "未命名"),
                created_at=item.get("created_at", ""),
                updated_at=item.get("updated_at", ""),
                visible=bool(item.get("visible", True)),
            )
            for item in self.data["items"]
        ]

    def get_secret(self, item_id: str) -> str:
        item = self._find_raw(item_id)
        return unprotect_text(item["secret"])

    def add_item(self, title: str, secret: str, visible: bool = True) -> CopyItem:
        timestamp = _now()
        item = {
            "id": str(uuid.uuid4()),
            "title": title.strip() or "未命名",
            "secret": protect_text(secret),
            "visible": visible,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        self.data["items"].insert(0, item)
        self.save()
        return CopyItem(
            id=item["id"],
            title=item["title"],
            created_at=item["created_at"],
            updated_at=item["updated_at"],
            visible=bool(item["visible"]),
        )

    def update_item(self, item_id: str, title: str, secret: str, visible: bool | None = None) -> None:
        item = self._find_raw(item_id)
        item["title"] = title.strip() or "未命名"
        item["secret"] = protect_text(secret)
        if visible is not None:
            item["visible"] = visible
        item["updated_at"] = _now()
        self.save()

    def set_item_visible(self, item_id: str, visible: bool) -> None:
        item = self._find_raw(item_id)
        item["visible"] = visible
        item["updated_at"] = _now()
        self.save()

    def delete_item(self, item_id: str) -> None:
        self.data["items"] = [
            item for item in self.data["items"] if item.get("id") != item_id
        ]
        self.save()

    def _find_raw(self, item_id: str) -> dict[str, Any]:
        for item in self.data["items"]:
            if item.get("id") == item_id:
                return item
        raise KeyError(item_id)
