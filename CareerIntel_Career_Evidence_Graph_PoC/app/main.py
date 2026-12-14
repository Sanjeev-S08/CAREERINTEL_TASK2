from fastapi import FastAPI
from app.api.claims import router as claims_router

app = FastAPI(
    title="CareerIntel Career Evidence Graph API",
    description="API for managing career claims and evidence.",
    version="2.0.0"
)


@app.get("/")
def root():
    return {
        "message": "CareerIntel API is running",
        "version": "2.0.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(claims_router)