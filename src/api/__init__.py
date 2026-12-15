from fastapi import FastAPI
from .summarization import router as summarization_router

app = FastAPI(title="VERISUM-AI")
app.include_router(summarization_router, prefix="/api")
