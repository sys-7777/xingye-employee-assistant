"""星野员工小助手的本地 Web 服务。"""

from __future__ import annotations

import json
import os
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rag import KnowledgeBase


APP_DIR = Path(__file__).resolve().parent
# 公开仓库不包含企业内部知识；通过环境变量或本地 knowledge/entries 提供资料。
KNOWLEDGE_DIR = Path(os.environ.get("XINGYE_KNOWLEDGE_DIR", APP_DIR / "knowledge" / "entries"))
kb = KnowledgeBase(KNOWLEDGE_DIR)


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/ask":
            self.ask()
        elif self.path == "/api/reload":
            self.respond({"chunks": kb.reload()})
        else:
            self.send_error(HTTPStatus.NOT_FOUND, "未知接口")

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/status":
            self.respond({"ready": bool(kb.chunks), "chunks": len(kb.chunks)})
            return
        super().do_GET()

    def ask(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            question = str(payload.get("question", "")).strip()
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.respond({"error": "请求格式无效。"}, HTTPStatus.BAD_REQUEST)
            return
        if not question:
            self.respond({"error": "请输入问题。"}, HTTPStatus.BAD_REQUEST)
            return
        self.respond(kb.answer(question))

    def respond(self, payload: dict[str, object], status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    print(f"已加载 {len(kb.chunks)} 个知识片段。")
    url = f"http://{host}:{port}"
    print(f"星野员工小助手已启动：{url}")
    if open_browser:
        webbrowser.open_new_tab(url)
    ThreadingHTTPServer((host, port), AppHandler).serve_forever()


if __name__ == "__main__":
    serve()
