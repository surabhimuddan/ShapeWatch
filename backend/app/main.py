from fastapi import FastAPI

app = FastAPI(title="Drift")


@app.get("/api/health")
def health():
    return {"status": "ok", "application": "Drift"}
