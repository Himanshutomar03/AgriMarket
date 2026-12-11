import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.app.api.v1.routes import (
    auth as auth_routes,
    buyers as buyer_routes,
    crops as crop_routes,
    farmers as farmer_routes,
    grievances as grievance_routes,
    health as health_routes,
    logistics as logistics_routes,
    lots as lot_routes,
    markets as market_routes,
    notifications as notification_routes,
    payments as payment_routes,
    prices as price_routes,
    quality as quality_routes,
    transactions as transaction_routes,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start the background scheduler on startup and shut it down on exit."""
    from backend.app.core.database import Base, engine
    import backend.app.models  # noqa: F401 - register SQLAlchemy models

    Base.metadata.create_all(bind=engine)

    if os.getenv("TESTING") != "1":
        from backend.app.background_tasks.scheduler import (
            scheduler,
            start_scheduler,
        )
        start_scheduler()
        yield
        scheduler.shutdown(wait=False)
    else:
        yield


app = FastAPI(
    title="AgriMarket Intelligence API",
    version="0.1.0",
    description="AI-powered agricultural market intelligence and buyer linkage platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files & templates ──────────────────────────────────────
_app_dir = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(_app_dir / "static")), name="static")
templates = Jinja2Templates(directory=str(_app_dir / "templates"))

# ── API routes ────────────────────────────────────────────────────
api_prefix = "/api/v1"
app.include_router(health_routes.router, prefix=api_prefix)
app.include_router(auth_routes.router, prefix=api_prefix)
app.include_router(buyer_routes.router, prefix=api_prefix)
app.include_router(crop_routes.router, prefix=api_prefix)
app.include_router(farmer_routes.router, prefix=api_prefix)
app.include_router(grievance_routes.router, prefix=api_prefix)
app.include_router(logistics_routes.router, prefix=api_prefix)
app.include_router(lot_routes.router, prefix=api_prefix)
app.include_router(market_routes.router, prefix=api_prefix)
app.include_router(notification_routes.router, prefix=api_prefix)
app.include_router(payment_routes.router, prefix=api_prefix)
app.include_router(price_routes.router, prefix=api_prefix)
app.include_router(quality_routes.router, prefix=api_prefix)
app.include_router(transaction_routes.router, prefix=api_prefix)


# ── Root redirect ─────────────────────────────────────────────────
@app.get("/")
def root():
    return RedirectResponse(url="/ui/signin")


# ── UI pages ──────────────────────────────────────────────────────
@app.get("/ui/signin")
def signin_page(request: Request):
    return templates.TemplateResponse("signin.html", {"request": request})


@app.get("/ui/signup")
def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})


@app.get("/ui/dashboard")
def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/ui/ingestion")
def ingestion_page(request: Request):
    return templates.TemplateResponse("ingestion.html", {"request": request})
