"""CERULEON Agent Core · local single-user studio."""
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe, compare_digest
import argparse
import json
import sqlite3
import sys
import webbrowser
from urllib.request import urlopen

from common import check, exact, loads, tag
from engine import VERSION, partition, public, transition
from history_lab import git_index

BASE = Path(__file__).resolve().parent
HOME = Path.home()/".ceruleon-agent-core"
ASSETS = {"/": ("index.html", "text/html"), "/studio.js": ("studio.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/demo.json": ("demo.json", "application/json")}
LIMIT = 2_000_000


class Store:
    def __init__(self, home):
        home.mkdir(parents=True, exist_ok=True)
        self.db = home/"studies.sqlite3"
        with closing(sqlite3.connect(self.db)) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS studies(id TEXT PRIMARY KEY, rev INTEGER, body TEXT);
            CREATE TABLE IF NOT EXISTS snapshots(id TEXT, rev INTEGER, body TEXT, PRIMARY KEY(id,rev));
            CREATE TABLE IF NOT EXISTS history(type TEXT, ref TEXT, reserved INTEGER, PRIMARY KEY(type,ref));
            """)

    def read(self, key=None):
        with closing(sqlite3.connect(self.db)) as db:
            if key is None:
                return [dict(id=i,name=n,kind=k,rev=r) for i,n,k,r in db.execute(
                    "SELECT id,json_extract(body,'$.name'),json_extract(body,'$.kind'),rev FROM studies ORDER BY rowid DESC")]
            row = db.execute("SELECT body FROM studies WHERE id=?", (tag(key),)).fetchone()
            check(row, "未找到该研究")
            return public(loads(row[0]))

    def write(self, request):
        exact(request, "id rev action data", "请求")
        key, rev, action, payload = (request[k] for k in ("id","rev","action","data"))
        check(type(rev) is int, "缺少版本号")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            old = None
            if action == "start":
                check(key is None and rev == 0, "请创建新研究")
            else:
                row = db.execute("SELECT rev,body FROM studies WHERE id=?", (tag(key),)).fetchone()
                check(row and row[0] == rev, "记录已变化，请刷新后再操作")
                old = loads(row[1])
            s = transition(old, action, payload)
            if action == "start" and s["kind"] == "field":
                for (t, ref), hidden in set(partition(s)):
                    row = db.execute("SELECT reserved FROM history WHERE type=? AND ref=?", (t,ref)).fetchone()
                    check(not row or (not hidden and not row[0]), "留出题与历史材料重叠，请换五个未使用的决定")
                    db.execute("INSERT OR IGNORE INTO history VALUES(?,?,?)", (t,ref,hidden))
            values = (s["id"], s["rev"], json.dumps(s, ensure_ascii=False, allow_nan=False))
            db.execute("INSERT INTO snapshots VALUES(?,?,?)", values)
            db.execute("""INSERT INTO studies VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET
                          rev=excluded.rev,body=excluded.body""", values)
            return public(s)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, body, code=200, mime="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=True, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def dispatch(self):
        self.connection.settimeout(10)
        origin = self.server.origin
        if self.headers.get("Host") != origin[7:] or self.headers.get("Origin", origin) != origin:
            return self.answer({"error":"仅限本机同源"},403)
        try:
            if self.command == "GET":
                if self.path in ASSETS:
                    name, mime = ASSETS[self.path]
                    raw = (BASE/name).read_bytes()
                    if name == "index.html":
                        raw = raw.replace(b"__NONCE__", self.server.secret.encode())
                    return self.answer(raw, mime=mime)
                if self.path == "/health":
                    return self.answer(dict(app="ceruleon-agent-core",version=VERSION))
            if not compare_digest(self.headers.get("X-Core","").encode(), self.server.secret.encode()):
                return self.answer({"error":"页面已失效，请刷新"},403)
            if self.command == "GET":
                if self.path == "/studies":
                    return self.answer(self.server.store.read())
                if self.path.startswith("/studies/"):
                    return self.answer(self.server.store.read(self.path[9:]))
            if self.command == "POST" and self.path == "/action":
                size = int(self.headers.get("Content-Length",0))
                check(0 < size <= LIMIT and self.headers.get_content_type()=="application/json","请输入 2 MB 以内的 JSON")
                return self.answer(self.server.store.write(loads(self.rfile.read(size).decode())))
            self.answer({"error":"页面不存在"},404)
        except ValueError as err:
            self.answer({"error":str(err)},400)
        except (KeyError,TypeError,OverflowError,RecursionError):
            self.answer({"error":"输入格式有误，请核对字段、日期与数值"},400)
        except (ConnectionError, TimeoutError):
            pass
        except (sqlite3.Error, OSError):
            self.answer({"error":"本地读写失败，请检查磁盘空间或稍后重试"},503)

    do_GET = do_POST = dispatch


def create(home=HOME, port=17401):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.origin = f"http://127.0.0.1:{server.server_port}"
    server.secret = token_urlsafe(32)
    server.store = Store(home)
    return server


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=17401)
    p.add_argument("--home", type=Path, default=HOME)
    p.add_argument("--open", action="store_true")
    p.add_argument("--git-index", type=Path, help="只读最近 100 个 Git 提交题名，输出待核实线索")
    args = p.parse_args()
    if args.git_index:
        print(json.dumps(git_index(args.git_index), ensure_ascii=False, indent=2))
        sys.exit(0)
    url = f"http://127.0.0.1:{args.port}"
    if args.open:
        try:
            with urlopen(url+"/health", timeout=1) as r:
                if loads(r.read(1024)).get("app") == "ceruleon-agent-core":
                    webbrowser.open(url)
                    sys.exit(0)
        except (OSError, ValueError, AttributeError):
            pass
    with create(args.home, args.port) as server:
        print("CERULEON Agent Core", VERSION, server.origin, flush=True)
        if args.open:
            webbrowser.open(server.origin)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
