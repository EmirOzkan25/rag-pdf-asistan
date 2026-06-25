"""
Streamlit arayüzü - PDF yükle, soru sor, akan cevap + kaynaklar.
"""

import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="PDF Soru-Cevap Asistanı", page_icon="📄")
st.title("📄 PDF Soru-Cevap Asistanı")
st.caption("PDF yükle, belge hakkında soru sor, yapay zeka belgeye dayanarak cevaplasın.")

# --- PDF YÜKLEME ---
st.subheader("1. Belge Yükle")
yuklenen = st.file_uploader("Bir PDF seçin", type="pdf")

if yuklenen is not None:
    if st.button("Bu PDF'i yükle ve işle"):
        with st.spinner("PDF işleniyor..."):
            cevap = requests.post(
                f"{API_URL}/yukle",
                files={"dosya": (yuklenen.name, yuklenen.getvalue(), "application/pdf")}
            )
        st.success(cevap.json()["mesaj"])

# --- SORU SORMA ---
st.subheader("2. Soru Sor")
soru = st.text_input("Sorunuz:", placeholder="Örn: Canny algoritması nedir?")

if st.button("Sor"):
    if not soru.strip():
        st.warning("Lütfen bir soru yazın.")
    else:
        st.subheader("Cevap")
        cevap_alani = st.empty()
        tam_cevap = ""
        with requests.post(
            f"{API_URL}/sor-stream",
            json={"soru": soru},
            stream=True
        ) as akis:
            for parca in akis.iter_content(chunk_size=None, decode_unicode=True):
                if parca:
                    tam_cevap += parca
                    cevap_alani.markdown(tam_cevap)

        kaynak_cevap = requests.post(f"{API_URL}/sor", json={"soru": soru})
        kaynaklar = kaynak_cevap.json()["kaynaklar"]
        st.subheader("Kaynaklar")
        for i, k in enumerate(kaynaklar, start=1):
            st.markdown(
                f"**{i}. Sayfa {k['sayfa']}** (yakınlık: {k['yakinlik']})  \n"
                f"_{k['onizleme']}..._"
            )