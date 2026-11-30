from fastapi import FastAPI

from app.routes import reservations

app = FastAPI(title="Ticketing Platform", version="0.1.0")
app.include_router(reservations.router)


# Health check endpoint
@app.get("/health")
def health_check():
    return {"status": "ok"}
