"""FastAPI entrypoint for ClassroomAI."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import auth as auth_router

logger = logging.getLogger(__name__)


async def _periodic_flush_loop(interval_seconds: int = 30) -> None:
    """In-process scheduler for Metric30s flushing — replaces Celery beat in dev."""
    from app.vision.aggregator import flush_window

    while True:
        try:
            await asyncio.sleep(interval_seconds)
            written = await flush_window(interval_seconds)
            if written:
                logger.info("Periodic flush: wrote %d Metric30s rows", written)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Periodic flush failed: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Attach the running event loop to pipeline_runner so live broadcasts work.
    try:
        from app.vision.pipeline import pipeline_runner
        pipeline_runner.attach_loop(asyncio.get_running_loop())
    except Exception as exc:
        logger.exception("Failed to attach pipeline loop: %s", exc)

    # Startup: late imports avoid loading vision deps when not needed (e.g. tests)
    try:
        from app.camera.stream_manager import stream_manager
        await stream_manager.bootstrap_from_db()
    except Exception as exc:
        logger.exception("stream_manager bootstrap failed: %s", exc)

    flush_task = asyncio.create_task(_periodic_flush_loop(30))

    yield

    flush_task.cancel()
    try:
        await flush_task
    except (asyncio.CancelledError, Exception):
        pass

    try:
        from app.camera.stream_manager import stream_manager
        await stream_manager.shutdown()
    except Exception as exc:
        logger.exception("stream_manager shutdown failed: %s", exc)


app = FastAPI(
    title="ClassroomAI API",
    version="1.0.0",
    description="Système d'analyse comportementale en classe — API REST + WebSocket",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "classroomai-api"}


app.include_router(auth_router.router, prefix="/api/v1")


def _try_include(module_path: str, attr: str = "router", prefix: str = "/api/v1"):
    """Lazy router include — used so Phase 2 routers can be added without breaking Phase 1."""
    try:
        module = __import__(module_path, fromlist=[attr])
        app.include_router(getattr(module, attr), prefix=prefix)
    except Exception as exc:
        logger.exception("Failed to include router %s: %s", module_path, exc)


_try_include("app.routers.cameras")
_try_include("app.routers.students")
_try_include("app.routers.sessions")
_try_include("app.routers.metrics")
_try_include("app.routers.dashboard")
_try_include("app.routers.reports")


# WebSocket routes registered lazily
try:
    from app.websocket.manager import register_websocket_routes
    register_websocket_routes(app)
except Exception as exc:
    logger.exception("Failed to register websocket routes: %s", exc)


try:
    from app.camera.mobile_relay import register_mobile_relay
    register_mobile_relay(app)
except Exception as exc:
    logger.exception("Failed to register mobile relay: %s", exc)
