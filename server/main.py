"""uvicorn 启动入口。

本地：python -m server.main               （默认 5000 端口，开启热重载请直接用 uvicorn 命令）
云上：uvicorn server.main:app --host 0.0.0.0 --port 8002 --workers 2
作者：李其蔓 2024214355
"""
import os

import uvicorn

from server.app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
