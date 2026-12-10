
import sqlite3
from pathlib import Path

database_path = Path(__file__).resolve().parents[2] / "visiontext.db"

print("Database location:", database_path)
print("Database exists:", database_path.exists())

connection = sqlite3.connect(database_path)

cursor = connection.cursor()

cursor.execute(
    "SELECT name FROM sqlite_master WHERE type = ?",
    ("table",)
)

tables = cursor.fetchall()

print("Database tables:")
for table in tables:
    print("-", table[0])

connection.close()
