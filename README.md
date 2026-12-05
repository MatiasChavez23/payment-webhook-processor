# Payment Webhook Processor

Procesador de webhooks de pago desarrollado en Python y SQLite. Mantiene el saldo de cada comercio y protege el procesamiento frente a los reintentos que pueden ocurrir cuando hay problemas de red.

## Problema que resuelve

Si un proveedor de pagos no recibe la confirmación de un webhook, puede volver a enviarlo. Sin controles, un mismo pago podría acreditarse más de una vez. Este proyecto identifica cada evento mediante un `event_id` único y evita que los reintentos dupliquen el saldo.

## Arquitectura

El procesador utiliza dos tablas:

- **`billeteras`**: almacena el identificador del comercio, su nombre y el saldo actual.
- **`eventos_pago`**: registra cada evento procesado, con su `event_id`, comercio, monto, estado y fecha de creación (`creado_en`).

La base de datos SQLite `pagos.db` y las tablas se crean al ejecutar el programa si todavía no existen. El ejemplo inicializa la billetera del comercio `1` («Tienda Norte»).

## Idempotencia y consistencia

La columna `event_id` de `eventos_pago` tiene una restricción `UNIQUE`. Si llega de nuevo un evento ya registrado, SQLite genera un `sqlite3.IntegrityError`; el procesador lo captura y lo ignora, evitando acreditar el mismo pago otra vez.

El registro del evento y la actualización del saldo se realizan dentro de la misma transacción. Si el comercio no existe, el procesador ejecuta `rollback()` para deshacer el registro del evento y no altera ningún saldo. Solo confirma la operación con `commit()` cuando ambos pasos se completan correctamente. También rechaza montos menores o iguales a cero.

## Requisitos

- Python 3
- SQLite, incluido en la biblioteca estándar de Python

## Ejecución

Desde la raíz del proyecto, ejecuta:

```bash
python main.py
```

El programa procesa ejemplos de pagos, muestra el resultado de cada operación y el saldo final de la billetera. La base de datos local `pagos.db` se crea en el directorio desde el que se ejecuta y está excluida del control de versiones mediante `.gitignore`.
