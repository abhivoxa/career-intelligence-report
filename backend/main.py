from fastapi import FastAPI 
from backend.routers.questionnaire_router import router as questionnaire_router
from backend.routers.report_router import router as report_router
from backend.routers.session_router import router as session_router
from backend.routers.payments_router import router as payments_router


from fastapi.middleware.cors import CORSMiddleware



#create FastAPI application instance
app=FastAPI(
    title="Career Intelligence Report API",
    version="0.1.0",
    description="Backend API for the Career Intelligence Report MVP."
)

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(questionnaire_router, prefix="/api")
app.include_router(report_router, prefix="/api")
app.include_router(session_router, prefix="/api")
app.include_router(payments_router, prefix="/api")



@app.get("/health")
def health_check():
    """
    Simple health check end point to confirm that the API is running
    """

    return {"status":"ok"}


#optional : allow python backend/main.py to run the server directly

if __name__=="__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )