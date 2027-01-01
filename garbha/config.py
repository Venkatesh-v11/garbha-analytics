"""Central settings: paths, features, and valid ranges."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
POWERBI_DIR = OUTPUTS / "powerbi"
DB_PATH = DATA_PROCESSED / "garbha.db"
SQL_VIEWS = ROOT / "sql" / "views.sql"
DEFAULT_INPUT = DATA_RAW / "cycles_synthetic.csv"

RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
TARGET = "successful"
FEATURES = ["age", "amh", "embryos_transferred", "embryo_grade", "endometrium_mm"]
RAW_COLUMNS = FEATURES + [TARGET]

VALID_RANGES = {
    "age": (18, 55),
    "amh": (0.0, 20.0),
    "embryos_transferred": (0, 5),
    "embryo_grade": (1, 5),
    "endometrium_mm": (3.0, 25.0),
}