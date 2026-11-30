"""Visual Studio 的启动入口：按 F5 后自动打开星野员工小助手网页。"""

from pathlib import Path
import os
import sys


WORKSPACE = Path(__file__).resolve().parents[2]
APP_DIR = WORKSPACE / "星野员工小助手"
KNOWLEDGE_DIR = WORKSPACE / "员工手册知识库" / "知识条目"
os.environ.setdefault("XINGYE_KNOWLEDGE_DIR", str(KNOWLEDGE_DIR))
sys.path.insert(0, str(APP_DIR))

from server import serve  # noqa: E402


if __name__ == "__main__":
    serve()
