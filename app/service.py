import sqlite3

from app.database import get_connection


class ComercioNoExisteError(Exception):
    pass


def procesar_pago(event_id: str, comercio_id: int, monto: float) -> str:
    conexion = get_connection()
    try:
        cursor = conexion.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO eventos_pago (event_id, comercio_id, monto, estado)
                VALUES (?, ?, ?, ?)
                """,
                (event_id, comercio_id, monto, "aprobado"),
            )
        except sqlite3.IntegrityError:
            conexion.rollback()
            return "duplicado_ignorado"

        cursor.execute(
            "UPDATE billeteras SET saldo = saldo + ? WHERE id = ?",
            (monto, comercio_id),
        )
        if cursor.rowcount == 0:
            conexion.rollback()
            raise ComercioNoExisteError(
                f"El comercio_id {comercio_id} no existe"
            )

        conexion.commit()
        return "aprobado"
    finally:
        conexion.close()
