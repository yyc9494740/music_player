#!/usr/bin/env python3
"""音乐播放器后端服务（纯 Python 标准库，无第三方依赖）。

职责：
  - GET  /api/tracks   返回上传曲目清单 + 前端所需的上传配置（大小上限/格式白名单）
  - POST /api/upload   接收原始文件字节流（文件名走 X-Filename 头），后端校验后永久保存
  - GET  /uploads/<f>  服务已上传文件（支持 Range，断点续播/拖动进度）
  - 其余路径回退为静态文件服务（仅供本地独立运行；创空间内由 nginx 直接服务静态资源）

生产部署（创空间 Docker）：nginx 监听 7860，/api/ 反代到本服务(127.0.0.1:8765)，
/uploads/ 与静态文件由 nginx 直接服务。本地运行 `python3 server.py` 则单端口承担全部。

持久化：上传文件与清单保存在持久卷 /mnt/workspace/music_uploads（本地无该目录时
回退到脚本旁的 music_uploads/），重新部署/容器重建均不丢失。
"""
import json
import os
import re
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "7860"))
ROOT = Path(__file__).resolve().parent
_WS = Path("/mnt/workspace")
UPLOAD_DIR = (_WS / "music_uploads") if _WS.is_dir() else (ROOT / "music_uploads")

MAX_SIZE = 80 * 1024 * 1024          # 单文件上限 80MB
MAX_TOTAL = 500 * 1024 * 1024        # 云端曲库总量上限 500MB
ALLOWED = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg"}
MANIFEST = UPLOAD_DIR / "manifest.json"
_lock = threading.Lock()

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".gif": "image/gif", ".svg": "image/svg+xml", ".ico": "image/x-icon",
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac",
    ".wav": "audio/wav", ".flac": "audio/flac", ".ogg": "audio/ogg",
    ".mp4": "video/mp4", ".txt": "text/plain; charset=utf-8",
}


class _SizeError(Exception):
    pass


# ---------- 清单 ----------

def load_manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            items = json.load(f)
        return items if isinstance(items, list) else []
    except Exception:
        return []


def save_manifest(items):
    tmp = MANIFEST.with_name(MANIFEST.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    os.replace(tmp, MANIFEST)


# ---------- 后端校验 ----------

def magic_ok(ext, head):
    """文件头(魔数)与扩展名族一致性检查，拒绝伪装/损坏文件。"""
    if len(head) < 12:
        return False
    if ext == ".mp3":
        # ID3v2 标签 或 MPEG 帧同步(11位全1)
        return head[:3] == b"ID3" or (head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)
    if ext in (".m4a", ".aac"):
        # ISO BMFF(ftyp) 或 ADTS 同步头
        return head[4:8] == b"ftyp" or (head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)
    if ext == ".wav":
        return head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    if ext == ".flac":
        return head[:4] == b"fLaC"
    if ext == ".ogg":
        return head[:4] == b"OggS"
    return False


def _decode_text(raw, enc):
    try:
        if enc == 0:
            return raw.decode("latin1")
        if enc == 1:
            return raw.decode("utf-16")
        if enc == 2:
            return raw.decode("utf-16-be")
        return raw.decode("utf-8")
    except Exception:
        return raw.decode("utf-8", "ignore")


def id3_title(path, size):
    """尽力提取歌名：ID3v2 TIT2 → ID3v1 TAG，失败返回 None。"""
    try:
        with open(path, "rb") as f:
            head = f.read(10)
            if head[:3] == b"ID3":
                ver = head[3]
                tag_size = ((head[6] & 0x7F) << 21) | ((head[7] & 0x7F) << 14) | \
                           ((head[8] & 0x7F) << 7) | (head[9] & 0x7F)
                f.seek(10)
                body = f.read(min(tag_size, 1 << 20))
                pos = 0
                while pos + 10 <= len(body):
                    fid = body[pos:pos + 4]
                    if not all(48 <= c <= 57 or 65 <= c <= 90 for c in fid):
                        break
                    if ver >= 4:  # synchrosafe
                        fs = ((body[pos + 4] & 0x7F) << 21) | ((body[pos + 5] & 0x7F) << 14) | \
                             ((body[pos + 6] & 0x7F) << 7) | (body[pos + 7] & 0x7F)
                    else:
                        fs = int.from_bytes(body[pos + 4:pos + 8], "big")
                    if fs <= 0 or pos + 10 + fs > len(body):
                        break
                    data = body[pos + 10:pos + 10 + fs]
                    if fid == b"TIT2" and data:
                        txt = _decode_text(data[1:], data[0]).replace("\x00", "").strip()
                        if txt:
                            return txt[:120]
                    pos += 10 + fs
            if size >= 128:
                f.seek(-128, 2)
                tag = f.read(128)
                if tag[:3] == b"TAG":
                    raw = tag[3:33].replace(b"\x00", b"").strip()
                    for enc in ("utf-8", "gbk"):
                        try:
                            txt = raw.decode(enc).strip()
                            if txt:
                                return txt[:120]
                        except Exception:
                            continue
    except Exception:
        pass
    return None


def name_fallback(filename):
    """文件名兜底歌名：去路径、去音轨号前缀、压缩空白。"""
    stem = os.path.splitext(os.path.basename(filename))[0]
    stem = re.sub(r"^\d{1,3}[\s\-_.]+", "", stem).strip() or stem
    stem = re.sub(r"\s+", " ", stem).strip()
    return stem[:120] or "未命名歌曲"


def handle_upload(handler):
    """校验并保存上传。返回 (http_code, json_payload)。"""
    length = handler.headers.get("Content-Length")
    if not length:
        return 400, {"ok": False, "error": "缺少文件内容"}
    try:
        length = int(length)
    except ValueError:
        return 400, {"ok": False, "error": "Content-Length 非法"}
    if length <= 0:
        return 400, {"ok": False, "error": "空文件"}
    if length > MAX_SIZE:
        return 413, {"ok": False, "error": "文件过大，单首上限 %dMB" % (MAX_SIZE // 1048576)}

    raw_name = unquote(handler.headers.get("X-Filename", "") or "")
    raw_name = raw_name.replace("\\", "/").split("/")[-1]
    raw_name = re.sub(r"[\x00-\x1f]", "", raw_name).strip() or "未命名"
    ext = os.path.splitext(raw_name)[1].lower()
    if ext not in ALLOWED:
        return 415, {"ok": False, "error": "不支持的格式，仅允许：" + " ".join(sorted(ALLOWED))}

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = UPLOAD_DIR / (".tmp_" + secrets.token_hex(8) + ext)
    written = 0
    try:
        with open(tmp_path, "wb") as out:
            remaining = length
            while remaining > 0:
                chunk = handler.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                out.write(chunk)
                written += len(chunk)
                remaining -= len(chunk)
                if written > MAX_SIZE:
                    raise _SizeError()
        if written != length:
            return 400, {"ok": False, "error": "上传不完整，请重试"}

        with open(tmp_path, "rb") as f:
            head = f.read(16)
        if not magic_ok(ext, head):
            return 415, {"ok": False, "error": "文件头与扩展名不符（文件可能损坏或并非音频）"}

        title = id3_title(str(tmp_path), written) or name_fallback(raw_name)

        with _lock:
            items = load_manifest()
            if any(it.get("size") == written and it.get("title") == title for it in items):
                return 409, {"ok": False, "error": "曲库中已存在相同歌曲（《%s》）" % title}
            total = sum(int(it.get("size", 0)) for it in items)
            if total + written > MAX_TOTAL:
                return 400, {"ok": False, "error": "云端曲库空间不足（总量上限 %dMB）" % (MAX_TOTAL // 1048576)}
            fid = secrets.token_hex(8)
            final_name = fid + ext
            os.replace(tmp_path, UPLOAD_DIR / final_name)
            item = {
                "id": fid, "title": title, "size": written, "ext": ext,
                "uploadedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
                "url": "/uploads/" + final_name,
            }
            items.append(item)
            save_manifest(items)
        return 200, {"ok": True, "track": item}
    except _SizeError:
        return 413, {"ok": False, "error": "文件过大"}
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except Exception:
            pass


# ---------- HTTP 处理 ----------

class Handler(BaseHTTPRequestHandler):
    server_version = "MusicPlayer/1.0"
    protocol_version = "HTTP/1.1"

    def _send_json(self, code, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/tracks":
            with _lock:
                items = load_manifest()
            self._send_json(200, {
                "ok": True,
                "config": {"maxSize": MAX_SIZE, "maxTotal": MAX_TOTAL,
                           "allowedExts": sorted(ALLOWED)},
                "tracks": items,
            })
            return
        if path.startswith("/uploads/"):
            self._serve_file(UPLOAD_DIR, unquote(path[len("/uploads/"):]))
            return
        # 静态回退（本地独立运行模式；创空间内 nginx 不会把静态请求转到这里）
        self._serve_file(ROOT, path.lstrip("/"))

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/upload":
            code, payload = handle_upload(self)
            self._send_json(code, payload)
            return
        self._send_json(404, {"ok": False, "error": "not found"})

    def _serve_file(self, base: Path, rel: str):
        if not rel or rel.endswith("/"):
            rel += "index.html"
        base_r = base.resolve()
        target = (base / rel).resolve()
        try:
            target.relative_to(base_r)
        except ValueError:
            self._send_json(403, {"ok": False, "error": "forbidden"})
            return
        if not target.is_file():
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        size = target.stat().st_size
        ctype = MIME.get(target.suffix.lower(), "application/octet-stream")
        rng = self.headers.get("Range")
        start, end, code = 0, size - 1, 200
        if rng and rng.startswith("bytes="):
            m = re.match(r"^(\d*)-(\d*)$", rng[6:].split(",")[0].strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    n = int(m.group(2))
                    start, end = max(0, size - n), size - 1
                if start >= size or end >= size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                code = 206
        length = max(0, end - start + 1)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if code == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(target, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, fmt, *args):
        sys.stderr.write("[music] %s %s\n" % (self.address_string(), fmt % args))


def main():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    print("[music] backend on %s:%d | uploads -> %s" % (HOST, PORT, UPLOAD_DIR), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()