"""
belge.pdf'i işleyip veritabanına kaydeder (terminalden).
"""

import rag

sayi = rag.belgeyi_kaydet("belge.pdf")
print(f"Veritabanına {sayi} parça kaydedildi.")