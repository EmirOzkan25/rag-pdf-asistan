# 📄 PDF Soru-Cevap Asistanı (RAG)

Yüklenen bir PDF belgesi hakkında, **belgeye dayalı** ve **kaynak gösteren** cevaplar üreten, tamamen yerel çalışan bir RAG (Retrieval-Augmented Generation) uygulaması.

Kullanıcı bir PDF yükler, belge hakkında soru sorar; sistem en alakalı bölümleri bulur ve yerel bir dil modeli ile cevap üretir. Cevap, belgenin hangi sayfalarından geldiğini de gösterir.

## ✨ Özellikler

- **PDF yükleme:** Kullanıcı kendi belgesini yükleyip o belgeyle konuşabilir.
- **Kaynak gösterme (citation):** Her cevabın altında hangi sayfalardan geldiği + yakınlık skoru.
- **Dürüst "bilmiyorum":** Belgede alakalı içerik yoksa uydurmak yerine "Bu bilgi belgede bulunmuyor" der.
- **Akan cevap (streaming):** Cevap kelime kelime, gerçek zamanlı akar.
- **Türkçe desteği:** Çok dilli embedding modeli ile Türkçe belgelerde de yüksek başarı.
- **Tamamen yerel:** API anahtarı veya internet gerektirmez; tüm modeller kendi makinede çalışır.

## 🏗️ Mimari

Katmanlı yapı: arayüz → API → çekirdek.

- `arayuz.py` — Streamlit arayüzü (PDF yükle, soru sor)
- `api.py` — FastAPI servisi (PDF işleme + soru-cevap endpoint'leri)
- `rag.py` — RAG çekirdeği (PDF okuma, parçalama, embedding, vektör arama, cevap üretme)

## 🛠️ Kullanılan Teknolojiler

- **FastAPI** — API katmanı (streaming response dahil)
- **Streamlit** — kullanıcı arayüzü
- **ChromaDB** — vektör veritabanı
- **sentence-transformers** (`paraphrase-multilingual-MiniLM-L12-v2`) — embedding
- **Ollama** (`qwen2.5:3b`) — yerel dil modeli
- **pypdf** — PDF metin çıkarma

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.12
- [Ollama](https://ollama.com) kurulu olmalı

### Adımlar

```bash
# 1. Sanal ortam
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 2. Kütüphaneler
pip install -r requirements.txt

# 3. Dil modelini indir
ollama pull qwen2.5:3b

# 4. Bir PDF'i 'belge.pdf' olarak klasöre koy ve veritabanını kur
python veritabani_kur.py
```

### Çalıştırma (iki ayrı terminal)

```bash
# Terminal 1 — API
uvicorn api:app --reload

# Terminal 2 — Arayüz
python -m streamlit run arayuz.py
```

Arayüz: `http://localhost:8501`

## 📸 Ekran Görüntüleri

![Arayüz](docs/arayuz.png)
![Cevap ve kaynaklar](docs/cevap.png)

## ⚙️ Nasıl Çalışır?

1. **Yükleme:** PDF okunur → sayfa sayfa parçalara bölünür → her parça embedding ile vektöre çevrilip ChromaDB'ye kaydedilir.
2. **Soru:** Soru vektöre çevrilir → en yakın parçalar bulunur → mesafe eşiği kontrol edilir → uygunsa dil modeline "bu metinlere dayanarak cevapla" talimatıyla gönderilir.
3. **Cevap:** Belgeye dayalı cevap üretilir, kaynak sayfalar gösterilir.

## ⚠️ Sınırlamalar

- Düz anlatım metinli belgelerde (ders notu, makale) yüksek başarı gösterir.
- Soru bankası, şıklı test veya yoğun görsel içeren PDF'lerde retrieval kalitesi düşebilir, çünkü bu tür belgelerde parçalar anlam bütünlüğü taşımaz.
- Yerel ve küçük bir model kullanıldığı için cevap üretimi, bulut tabanlı büyük modellere göre daha yavaştır.

## 🔮 Gelecek Planları

- PDF özetleme özelliği
- Belge bilgisi soruları (sayfa sayısı vb.)
- React tabanlı alternatif arayüz