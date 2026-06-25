"""
Terminalden soru sorar - cevap akarak (streaming) gelir.
"""

import rag

# --- Veritabanına bağlan ---
client = rag.veritabanina_baglan()
koleksiyon = client.get_collection(
    rag.KOLEKSIYON_ADI,
    embedding_function=rag.embedding_fonksiyonu()
)

# --- Soru ---
soru = "Canny algoritması nedir?"
print(f"SORU: {soru}\n")
print("--- CEVAP ---")

# --- Cevabı parça parça al ve anında yazdır ---
for parca in rag.soruyu_cevapla_stream(koleksiyon, soru):
    print(parca, end="", flush=True)

print()