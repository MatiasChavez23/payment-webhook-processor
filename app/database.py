import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parent.parent / "pagos.db"


def get_connection() -> sqlite3.Connection:
    conexion = sqlite3.connect(DATABASE_PATH, timeout=10.0)
    conexion.execute("PRAGMA synchronous=NORMAL;")
    return conexion


def init_db() -> None:
    conexion = get_connection()
    try:
        cursor = conexion.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS billeteras (
                id INTEGER PRIMARY KEY,
                comercio TEXT NOT NULL,
                saldo INTEGER DEFAULT 0
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS eventos_pago (
                id INTEGER PRIMARY KEY,
                event_id TEXT UNIQUE NOT NULL,
                comercio_id INTEGER NOT NULL,
                monto INTEGER NOT NULL,
                estado TEXT DEFAULT 'pendiente',
                creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute("SELECT COUNT(*) FROM billeteras")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                """
                INSERT INTO billeteras (id, comercio, saldo)
                VALUES (?, ?, ?)
                """,
                (1, "Tienda Norte", 0),
            )
        conexion.commit()
    finally:
        conexion.close()
