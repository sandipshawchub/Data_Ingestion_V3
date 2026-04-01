from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.routers import scope, upload, schema_meta

app = FastAPI(title="Asset Ingestion API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scope.router, prefix="/scope", tags=["scope"])
app.include_router(upload.router, prefix="/upload", tags=["upload"])
app.include_router(schema_meta.router, prefix="/schema", tags=["schema"])


@app.get("/health")
async def health():
    return {"status": "ok"}
