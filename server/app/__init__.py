"""FastAPI 应用工厂。

- `/api/*`：JSON 接口（auth / items / claims / stats）
- 其余路径：交给 Vue 打包产物 web/dist；未命中静态文件时回退 index.html，
  由前端路由（Vue Router）接管；未构建时返回 503 提示
作者：李其蔓 2024214355（班级号 13002403）
"""
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import Settings
from .db import Base, build_engine, build_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings.database_url)
    session_factory = build_session_factory(engine)
    Base.metadata.create_all(engine)

    app = FastAPI(
        title=settings.title,
        version=settings.version,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.SessionLocal = session_factory

    from .routers import auth, claims, items, stats

    app.include_router(auth.router, prefix="/api")
    app.include_router(items.router, prefix="/api")
    app.include_router(claims.router, prefix="/api")
    app.include_router(stats.router, prefix="/api")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request: Request, exc: StarletteHTTPException):
        return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail), "details": []})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in err.get("loc", []) if p != "body"), "message": err.get("msg", "")}
            for err in exc.errors()
        ]
        return JSONResponse(status_code=400, content={"error": "请求参数不合法", "details": details})

    dist = Path(settings.frontend_dist)
    index_file = dist / "index.html"

    if index_file.is_file():
        assets = dist / "assets"
        if assets.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="接口不存在")
            candidate = (dist / full_path).resolve()
            if full_path and candidate.is_file() and str(candidate).startswith(str(dist.resolve())):
                return FileResponse(str(candidate))
            return FileResponse(str(index_file))
    else:

        @app.get("/{full_path:path}", include_in_schema=False)
        async def frontend_missing(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="接口不存在")
            return JSONResponse(
                status_code=503,
                content={"error": "前端尚未构建", "hint": "请先在 web 目录执行 npm install 与 npm run build"},
            )

    return app
