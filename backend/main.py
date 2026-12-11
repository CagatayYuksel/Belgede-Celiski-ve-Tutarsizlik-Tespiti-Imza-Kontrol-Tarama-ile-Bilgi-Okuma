
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.db import Base, engine
from backend import models
from backend.routers import documents

# Veritabanı tablolarını oluştur
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Belge Çelişki ve Tutarsızlık Tespit Sistemi",
    description="Türkçe belgelerde OCR, imza ve çelişki analizi API'si",
    version="1.0.0"
)

# Arayüzün backend'e erişmesine izin ver
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router bağlantıları
app.include_router(documents.router)


@app.get("/")
def home():
    return {"message": "Belge Analiz Sistemi API çalışıyor!"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }
