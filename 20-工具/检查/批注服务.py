#!/usr/bin/env python3
"""本机批注服务：把 02-项目/ 当网站根目录发出来（总览页里的预览视频能直接播），
页面上的批注 POST 到 /save?p=<项目文件夹名>[&f=选题批注.json]，存成那个项目的 06-成片/批注.json（选题台存 选题批注.json）（每次保存前一版留 批注_上一版.json）。
用法：python3 批注服务.py [端口，默认 8730]   后台跑：nohup python3 批注服务.py > /dev/null 2>&1 &
打开：http://localhost:8730/<状态文件夹>/<项目文件夹>/06-成片/<总览>.html
只听本机 127.0.0.1，不对外。
"""
import http.server, json, os, sys, urllib.parse, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../02-项目"))
sys.path.insert(0, os.path.join(ROOT, "../20-工具/项目")); import 步骤
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8730
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def do_POST(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); p = os.path.basename(q.get("p", [""])[0])
        d = next((os.path.join(x, "06-成片") for x in 步骤.all_projects() if os.path.basename(x) == p), "")   # 项目会在 剪辑中/待发布/已发布 之间搬，按名字找
        if not p or not os.path.isdir(d): self.send_error(400, "项目不存在"); return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body["保存时间"] = time.strftime("%Y-%m-%d %H:%M:%S")
        name = q.get("f", ["批注.json"])[0]
        if name not in ("批注.json", "选题批注.json"): self.send_error(400, "文件名不对"); return
        f = os.path.join(d, name)
        if os.path.exists(f): os.replace(f, os.path.join(d, name.replace(".json", "_上一版.json")))
        json.dump(body, open(f, "w"), ensure_ascii=False, indent=1)
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "时间": body["保存时间"]}).encode())
    def send_head(self):   # 支持 Range（视频拖动进度条要用，Safari 不支持 Range 就放不了视频）
        rng = self.headers.get("Range"); path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path): return super().send_head()
        size = os.path.getsize(path); a, _, b = rng.replace("bytes=", "").partition("-")
        a = int(a) if a else max(0, size - int(b)); b = int(b) if (b and rng.split("=")[1][0] != "-") else size - 1; b = min(b, size - 1)
        f = open(path, "rb"); f.seek(a); self._left = b - a + 1
        self.send_response(206); self.send_header("Content-Type", self.guess_type(path)); self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {a}-{b}/{size}"); self.send_header("Content-Length", str(self._left)); self.end_headers()
        return f
    def copyfile(self, src, dst):
        n = getattr(self, "_left", None)
        if n is None: return super().copyfile(src, dst)
        while n > 0:
            chunk = src.read(min(1 << 20, n))
            if not chunk: break
            try: dst.write(chunk)
            except (BrokenPipeError, ConnectionResetError): break
            n -= len(chunk)
        self._left = None
    def end_headers(self):   # 视频声明可分段读取（进度条能拖）；网页和批注不缓存，改完刷新就是新的
        if self.path.split("?")[0].lower().endswith((".mp4", ".mov", ".m4a")): self.send_header("Accept-Ranges", "bytes")
        else: self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
