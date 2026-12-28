# OverlayChat (network.py) — encryption, URL utilities, and Supabase Realtime WebSocket client.
# Copyright (C) 2026 serezanet2
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import os
import json
import uuid
import hashlib
import hmac
import base64
import threading
import asyncio
import re
from collections import deque
from urllib.parse import urlparse

import websockets
from PyQt6.QtCore import pyqtSignal, QObject

GLOBAL_TOPIC = "realtime:OverlayChat_global_v1"
URL_RE = re.compile(r'(https?://[^\s<>"\']+|www\.[^\s<>"\']+)', re.IGNORECASE)


def normalize_url(url: str) -> str:
    if not url:
        return ""
    u = url.strip().strip('"\' ')
    if not re.match(r"^https?://", u, re.IGNORECASE):
        u = "https://" + u
    m = re.match(r"^(https?://[^/]+?\.co)(?=/|$)", u, re.IGNORECASE)
    if m:
        return m.group(1)
    m2 = re.match(r"^(https?://[^/]+)(/.*)?$", u, re.IGNORECASE)
    if m2:
        return m2.group(1)
    return u


def key_from_credentials(url: str, key: str) -> bytes:
    return hashlib.sha256(("OverlayChat::" + normalize_url(url) + "::" + key).encode()).digest()


def _keystream(key, nonce, length):
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(out[:length])


def encrypt_payload(obj, key):
    raw = json.dumps(obj, ensure_ascii=False).encode()
    nonce = os.urandom(12)
    ks = _keystream(key, nonce, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, ks))
    mac = hmac.new(key, nonce + ct, hashlib.sha256).digest()
    return base64.b64encode(nonce + ct + mac).decode()


def decrypt_payload(b64, key):
    try:
        blob = base64.b64decode(b64)
        nonce, ct, mac = blob[:12], blob[12:-32], blob[-32:]
        exp = hmac.new(key, nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(mac, exp):
            return None
        ks = _keystream(key, nonce, len(ct))
        return json.loads(bytes(a ^ b for a, b in zip(ct, ks)).decode())
    except Exception:
        return None


def shorten_url_display(full_url: str) -> str:
    u = full_url.strip()
    if not re.match(r"^https?://", u, re.IGNORECASE):
        u = "https://" + u
    try:
        host = urlparse(u).netloc
        if host.startswith("www."):
            host = host[4:]
        return host or full_url
    except Exception:
        return full_url


def linkify_text(text: str) -> str:
    import html
    parts = []
    last = 0
    for m in URL_RE.finditer(text):
        parts.append(html.escape(text[last:m.start()]))
        full = m.group(0)
        href = full if re.match(r"^https?://", full, re.IGNORECASE) else ("https://" + full)
        disp = shorten_url_display(href)
        parts.append(
            f'<a href="{html.escape(href, quote=True)}" '
            f'style="color:#4cc2ff;text-decoration:none;">{html.escape(disp)}</a>'
        )
        last = m.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts)


class Bridge(QObject):
    msg = pyqtSignal(str, str, str, str)
    slash = pyqtSignal()
    conn_failed = pyqtSignal()


class SupabaseWSClient:
    def __init__(self, url: str, key: str, display: str, bridge: Bridge):
        self.url = normalize_url(url)
        self.key = key
        self.display = display
        self.keyb = key_from_credentials(self.url, self.key)
        self.bridge = bridge

        self._ws_gen = 0
        self.out_q = deque()
        self.q_lock = threading.Lock()
        self.ws_ready = threading.Event()
        self.ws_stop = threading.Event()
        self.ws_loop = None
        self.ws_thread = None
        self.ws = None
        self._ws_queue = None

    def update_credentials(self, url: str, key: str, display: str) -> bool:
        new_url = normalize_url(url)
        creds_changed = (new_url != self.url) or (key != self.key)
        self.url = new_url
        self.key = key
        self.display = display
        self.keyb = key_from_credentials(self.url, self.key)
        return creds_changed

    def send_message(self, mid: str, user: str, text: str, color: str):
        payload = encrypt_payload(
            {"id": mid, "user": user, "text": text, "color": color},
            self.keyb
        )
        with self.q_lock:
            if len(self.out_q) >= 1000:
                self.out_q.popleft()
            self.out_q.append(payload)
        self.flush_out()

    def _ws_url(self):
        url = normalize_url(self.url)
        if not url or not self.key:
            return None
        host = url.replace("https://", "").replace("http://", "").strip("/")
        return f"wss://{host}/realtime/v1/websocket?apikey={self.key}&vsn=1.0.0"

    def start(self):
        self._ws_gen += 1
        gen = self._ws_gen
        self.ws_ready.clear()
        self.ws_stop.clear()
        self.ws_thread = threading.Thread(target=self._ws_loop_thread, args=(gen,), daemon=True)
        self.ws_thread.start()

    def _ws_loop_thread(self, gen):
        loop = None
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            if self._ws_gen == gen:
                self.ws_loop = loop
            loop.run_until_complete(self._ws_main(gen))
        except Exception as e:
            print("WS LOOP ERR:", repr(e))
        finally:
            try:
                if loop:
                    loop.close()
            except Exception:
                pass

    async def _ws_main(self, gen):
        q = asyncio.Queue(maxsize=500)
        if self._ws_gen == gen:
            self._ws_queue = q
        fail_count = 0
        notified_fail = False
        while not self.ws_stop.is_set() and self._ws_gen == gen:
            url = self._ws_url()
            if not url:
                await asyncio.sleep(1.0)
                continue
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=10) as ws:
                    if self._ws_gen != gen:
                        break
                    self.ws = ws
                    topic = GLOBAL_TOPIC
                    ref = 1
                    await ws.send(json.dumps({
                        "topic": topic, "event": "phx_join",
                        "payload": {"config": {"broadcast": {"ack": False, "self": False}}},
                        "ref": str(ref)
                    }))
                    ref += 1
                    if self._ws_gen == gen:
                        self.ws_ready.set()
                    fail_count = 0
                    notified_fail = False
                    print("[WS ONLINE]", topic)

                    async def heartbeat():
                        nonlocal ref
                        try:
                            while self._ws_gen == gen and not self.ws_stop.is_set():
                                await asyncio.sleep(25)
                                await ws.send(json.dumps({
                                    "topic": "phoenix", "event": "heartbeat",
                                    "payload": {}, "ref": str(ref)
                                }))
                                ref += 1
                        except asyncio.CancelledError:
                            pass

                    async def sender():
                        nonlocal ref
                        try:
                            while self._ws_gen == gen and not self.ws_stop.is_set():
                                enc = await q.get()
                                await ws.send(json.dumps({
                                    "topic": topic, "event": "broadcast",
                                    "payload": {"type": "broadcast", "event": "msg",
                                                "payload": {"content": enc}},
                                    "ref": str(ref)
                                }))
                                ref += 1
                                q.task_done()
                                await asyncio.sleep(0.03)
                        except asyncio.CancelledError:
                            pass

                    async def receiver():
                        try:
                            async for raw in ws:
                                if self._ws_gen != gen or self.ws_stop.is_set():
                                    break
                                m = json.loads(raw)
                                ev = m.get("event")
                                if ev == "phx_reply":
                                    p = m.get("payload", {})
                                    if p.get("status") == "error":
                                        print("[WS JOIN ERROR]", p)
                                elif ev == "broadcast":
                                    c = m.get("payload", {}).get("payload", {}).get("content", "")
                                    d = decrypt_payload(c, self.keyb)
                                    if d and d.get("user") != self.display:
                                        self.bridge.msg.emit(
                                            d.get("id", uuid.uuid4().hex),
                                            d.get("user", "?"),
                                            d.get("text", ""),
                                            d.get("color", "#01A2FF")
                                        )
                        except asyncio.CancelledError:
                            pass

                    tasks = [asyncio.create_task(x()) for x in (heartbeat, sender, receiver)]
                    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
                    for t in pending:
                        t.cancel()
                    for t in pending:
                        try:
                            await t
                        except Exception:
                            pass
            except Exception as e:
                if not self.ws_stop.is_set() and self._ws_gen == gen:
                    print("[WS RECONNECT]", repr(e))
                    fail_count += 1
                    if fail_count > 2 and not notified_fail:
                        notified_fail = True
                        self.bridge.conn_failed.emit()
                if self._ws_gen == gen:
                    self.ws_ready.clear()
                if not self.ws_stop.is_set() and self._ws_gen == gen:
                    await asyncio.sleep(1.5)
            finally:
                if self._ws_gen == gen:
                    self.ws = None

    def restart(self):
        self.stop()
        self._ws_queue = None
        self.ws = None
        self.start()

    def stop(self):
        self.ws_stop.set()
        self.ws_ready.clear()
        ws = self.ws
        loop = self.ws_loop
        if ws is not None and loop is not None and loop.is_running():
            try:
                async def _close():
                    try:
                        await ws.close()
                    except Exception:
                        pass
                asyncio.run_coroutine_threadsafe(_close(), loop)
            except Exception:
                pass

    def flush_out(self):
        if not self.out_q or not self.ws_ready.is_set():
            return
        loop = self.ws_loop
        if not loop or not loop.is_running():
            return
        q = self._ws_queue
        if q is None:
            return
        while True:
            with self.q_lock:
                if not self.out_q:
                    break
                payload = self.out_q.popleft()
            try:
                fut = asyncio.run_coroutine_threadsafe(q.put(payload), loop)
                fut.add_done_callback(lambda f, p=payload: self._on_put_failed(f, p))
            except Exception:
                with self.q_lock:
                    self.out_q.appendleft(payload)
                break

    def _on_put_failed(self, fut, payload):
        try:
            if fut.exception() is not None:
                with self.q_lock:
                    self.out_q.appendleft(payload)
        except Exception:
            pass
