"""
RAG sistemini web servisi olarak sunar.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import shutil
import rag

kaynaklar = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Veritabanına bağlanılıyor, model yükleniyor...")
    client = rag.veritabanina_baglan()
    try:
        kaynaklar["koleksiyon"] = client.get_collection(
            rag.KOLEKSIYON_ADI,
            embedding_function=rag.embedding_fonksiyonu()
        )
    except Exception:
        kaynaklar["koleksiyon"] = None  # henüz belge yoksa
    print("Hazır! API soru almaya hazır.")
    yield
    kaynaklar.clear()


app = FastAPI(title="PDF Soru-Cevap Asistanı", lifespan=lifespan)


class SoruModeli(BaseModel):
    soru: str


@app.get("/")
def ana_sayfa():
    return {"mesaj": "RAG asistanı çalışıyor. /docs adresinden test edebilirsin."}


@app.post("/yukle")
def yukle(dosya: UploadFile = File(...)):
    # Gelen PDF'i geçici olarak diske yaz
    gecici_yol = "yuklenen.pdf"
    with open(gecici_yol, "wb") as f:
        shutil.copyfileobj(dosya.file, f)

    # İşle ve kaydet
    sayi = rag.belgeyi_kaydet(gecici_yol)

    # Yeni koleksiyona bağlan (artık güncel belge bu)
    client = rag.veritabanina_baglan()
    kaynaklar["koleksiyon"] = client.get_collection(
        rag.KOLEKSIYON_ADI,
        embedding_function=rag.embedding_fonksiyonu()
    )

    return {"mesaj": f"'{dosya.filename}' yüklendi, {sayi} parçaya bölündü."}


@app.post("/sor")
def sor(istek: SoruModeli):
    return rag.soruyu_cevapla(kaynaklar["koleksiyon"], istek.soru)


@app.post("/sor-stream")
def sor_stream(istek: SoruModeli):
    def akis_uret():
        for parca in rag.soruyu_cevapla_stream(kaynaklar["koleksiyon"], istek.soru):
            yield parca
    return StreamingResponse(akis_uret(), media_type="text/plain")