from fastapi import FastAPI

app = FastAPI(title="AI Usage Gateway")


@app.get("/health")
def health():
    return {"status": "ok"}
