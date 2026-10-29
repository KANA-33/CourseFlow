from fastapi import FastAPI
from app.api.health import router as health_router

app = FastAPI(title="CourseFlow API", version="0.1.0")
app.include_router(health_router)

# Canvas routes (Zipeng) and authenticated AI routes (Chenqian) come next.
