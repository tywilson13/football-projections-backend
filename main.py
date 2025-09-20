from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import projections, betting, schedule, predictions
import uvicorn

app = FastAPI(title="Football Projections API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projections.router, prefix="/api")
app.include_router(betting.router, prefix="/api")
app.include_router(schedule.router, prefix="/api")
app.include_router(predictions.router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Football Projections API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)