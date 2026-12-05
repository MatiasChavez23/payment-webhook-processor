import sqlite3


conexion = sqlite3.connect("pagos.db")
cursor = conexion.cursor()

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

conexion.commit()
print("Base de datos y tablas creadas correctamente.")

cursor.execute(
    """
    INSERT OR IGNORE INTO billeteras (id, comercio, saldo)
    VALUES (?, ?, ?)
    """,
    (1, "Tienda Norte", 0),
)
conexion.commit()


def procesar_webhook(event_id, comercio_id, monto):
    if monto <= 0:
        print("Error: el monto debe ser mayor a 0.")
        return

    try:
        cursor.execute(
            """
            INSERT INTO eventos_pago (event_id, comercio_id, monto, estado)
            VALUES (?, ?, ?, ?)
            """,
            (event_id, comercio_id, monto, "aprobado"),
        )
        cursor.execute(
            "UPDATE billeteras SET saldo = saldo + ? WHERE id = ?",
            (monto, comercio_id),
        )
        if cursor.rowcount == 0:
            conexion.rollback()
            print(f"Error: el comercio_id {comercio_id} no existe.")
            return
        conexion.commit()
        print(f"Pago aprobado: {event_id}")
    except sqlite3.IntegrityError:
        print(f"Alerta: el event_id {event_id} ya fue procesado; duplicado ignorado.")


procesar_webhook("evt_001", 1, 15000)
procesar_webhook("evt_001", 1, 15000)
procesar_webhook("evt_002", 1, 5000)
procesar_webhook("evt_003", 99, 10000)
procesar_webhook("evt_004", 1, -500)

cursor.execute("SELECT saldo FROM billeteras WHERE id = ?", (1,))
saldo_final = cursor.fetchone()[0]
print(f"Saldo final de Tienda Norte: {saldo_final}")

conexion.close()
