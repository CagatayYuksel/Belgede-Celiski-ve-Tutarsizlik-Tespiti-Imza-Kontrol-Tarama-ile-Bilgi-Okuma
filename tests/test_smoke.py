import importlib

# Projedeki beş paketin adı
PAKETLER = ["contracts", "vision", "nlp", "backend", "ui"]


def test_packages_importable():
    # Her paketi sırayla içe aktarmayı dene.
    # Paket yoksa Python hata verir ve test başarısız olur.
    for paket in PAKETLER:
        importlib.import_module(paket)
