"""
RAG sisteminin çekirdek fonksiyonları.
Tüm ortak işler burada; diğer dosyalar bunları çağırır.
"""

from pypdf import PdfReader
import chromadb
from chromadb.utils import embedding_functions
import ollama

# --- Ayarlar (tek yerden yönetilir) ---
VERITABANI_YOLU = "veritabani_klasoru"
KOLEKSIYON_ADI = "belge_parcalari"
EMBEDDING_MODELI = "paraphrase-multilingual-MiniLM-L12-v2"
LLM_MODELI = "qwen2.5:3b"


def pdf_oku_sayfali(dosya_yolu):
    """
    PDF'i okur ama her sayfayı ayrı tutar.
    Geri dönüş: [(sayfa_no, sayfa_metni), ...]
    """
    reader = PdfReader(dosya_yolu)
    sayfalar = []
    for sayfa_no, sayfa in enumerate(reader.pages, start=1):
        metin = sayfa.extract_text()
        if metin.strip():  # boş sayfaları atla
            sayfalar.append((sayfa_no, metin))
    return sayfalar


def parcala(metin, parca_boyutu=800, overlap=150):
    """Bir metni üst üste binen parçalara böler."""
    parcalar = []
    baslangic = 0
    while baslangic < len(metin):
        bitis = baslangic + parca_boyutu
        parcalar.append(metin[baslangic:bitis])
        baslangic = bitis - overlap
    return parcalar


def belgeyi_parcala(dosya_yolu, min_uzunluk=120):
    """
    PDF'i sayfa sayfa okur, parçalar.
    Çok kısa (anlamsız/başlık-only) parçaları atar.
    """
    sayfalar = pdf_oku_sayfali(dosya_yolu)
    tum_parcalar = []
    sayfa_numaralari = []
    for sayfa_no, sayfa_metni in sayfalar:
        sayfa_parcalari = parcala(sayfa_metni)
        for parca in sayfa_parcalari:
            if len(parca.strip()) >= min_uzunluk:   # çok kısaları atla
                tum_parcalar.append(parca)
                sayfa_numaralari.append(sayfa_no)
    return tum_parcalar, sayfa_numaralari

def embedding_fonksiyonu():
    """Türkçe'yi anlayan çok dilli embedding fonksiyonunu döndürür."""
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODELI
    )


def veritabanina_baglan():
    """ChromaDB istemcisini başlatır ve döndürür."""
    return chromadb.PersistentClient(path=VERITABANI_YOLU)

# Mesafe eşiği: en yakın parça bundan uzaksa "belgede yok" deriz.
MESAFE_ESIGI = 0.85


def soruyu_cevapla(koleksiyon, soru, n_results=5):
    """
    Bir soruyu alır, veritabanında arar, LLM ile cevap üretir.
    Geri dönüş: sözlük (cevap + kaynaklar).
    """
    sonuc = koleksiyon.query(query_texts=[soru], n_results=n_results)
    parcalar = sonuc["documents"][0]
    metadatalar = sonuc["metadatas"][0]
    mesafeler = sonuc["distances"][0]

    # Kaynak listesini hazırla (her durumda lazım)
    kaynaklar = []
    for parca, meta, mesafe in zip(parcalar, metadatalar, mesafeler):
        kaynaklar.append({
            "sayfa": meta["sayfa"],
            "yakinlik": round(mesafe, 3),
            "onizleme": parca[:80].replace("\n", " ")
        })

    # KATMAN 1: En yakın parça bile çok uzaksa, belgede yok
    if mesafeler[0] > MESAFE_ESIGI:
        return {
            "cevap": "Bu bilgi belgede bulunmuyor.",
            "kaynaklar": kaynaklar,
            "llm_calisti": False
        }

    # KATMAN 2: Sıkı prompt ile cevap üret
    baglam = "\n\n".join(parcalar)
    prompt = f"""Aşağıdaki METİNLERE dayanarak soruyu Türkçe olarak, açıklayıcı ve dolu bir paragrafla cevapla.

KURALLAR:
- Cevabı yalnızca aşağıdaki metinlerdeki bilgilere dayandır, kendi genel bilgini ekleme.
- Metinlerdeki ilgili detayları kullanarak mümkün olduğunca açıklayıcı ol.
- Eğer cevap metinlerde hiç yoksa sadece "Bu bilgi belgede bulunmuyor." yaz.

METİNLER:
{baglam}

SORU: {soru}

CEVAP:"""

    yanit = ollama.chat(
        model=LLM_MODELI,
        messages=[{"role": "user", "content": prompt}]
    )

    return {
        "cevap": yanit["message"]["content"],
        "kaynaklar": kaynaklar,
        "llm_calisti": True
    }

def soruyu_cevapla_stream(koleksiyon, soru, n_results=5):
    """
    soruyu_cevapla'nın streaming versiyonu.
    Cevabı parça parça (token token) üretir.
    Bu bir 'generator' fonksiyondur: yield ile akar.
    """
    sonuc = koleksiyon.query(query_texts=[soru], n_results=n_results)
    parcalar = sonuc["documents"][0]
    mesafeler = sonuc["distances"][0]

    # KATMAN 1: alakasızsa, akıtmaya gerek yok, tek seferde söyle
    if mesafeler[0] > MESAFE_ESIGI:
        yield "Bu bilgi belgede bulunmuyor."
        return

    # KATMAN 2: sıkı prompt
    baglam = "\n\n".join(parcalar)
    prompt = f"""Aşağıdaki METİNLERE dayanarak soruyu Türkçe olarak, açıklayıcı ve dolu bir paragrafla cevapla.

KURALLAR:
- Cevabı yalnızca aşağıdaki metinlerdeki bilgilere dayandır, kendi genel bilgini ekleme.
- Metinlerdeki ilgili detayları kullanarak mümkün olduğunca açıklayıcı ol.
- Eğer cevap metinlerde hiç yoksa sadece "Bu bilgi belgede bulunmuyor." yaz.

METİNLER:
{baglam}

SORU: {soru}

CEVAP:"""

    # stream=True ile Ollama cevabı parça parça verir
    akis = ollama.chat(
        model=LLM_MODELI,
        messages=[{"role": "user", "content": prompt}],
        stream=True
    )

    # Her gelen parçayı dışarı 'yield' et
    for parca in akis:
        yield parca["message"]["content"]

def belgeyi_kaydet(dosya_yolu):
    """
    Bir PDF'i işleyip veritabanına kaydeder.
    Eski koleksiyonu silip yenisini oluşturur.
    Geri dönüş: kaydedilen parça sayısı.
    """
    parcalar, sayfa_numaralari = belgeyi_parcala(dosya_yolu)

    client = veritabanina_baglan()
    try:
        client.delete_collection(KOLEKSIYON_ADI)
    except Exception:
        pass

    koleksiyon = client.create_collection(
        KOLEKSIYON_ADI,
        embedding_function=embedding_fonksiyonu()
    )

    koleksiyon.add(
        documents=parcalar,
        ids=[f"parca_{i}" for i in range(len(parcalar))],
        metadatas=[{"sayfa": s} for s in sayfa_numaralari]
    )

    return len(parcalar)