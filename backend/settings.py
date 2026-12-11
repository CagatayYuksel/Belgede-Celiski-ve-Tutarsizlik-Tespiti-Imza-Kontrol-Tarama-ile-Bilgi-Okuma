
from pathlib import Path

# Projenin ana dizini
BASE_DIR = Path(__file__).resolve().parent.parent

# Veritabanı dosyasının konumu
DATABASE_DIR = BASE_DIR / "data"
DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{DATABASE_DIR / 'app.db'}"

# Yüklenen belgelerin saklanacağı klasör
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Maksimum dosya boyutu: 20 MB
MAX_FILE_SIZE = 20 * 1024 * 1024
