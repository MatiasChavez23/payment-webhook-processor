# Payment Webhook Processor

Procesador de webhooks de pago desarrollado en Python y SQLite. Mantiene el saldo de cada comercio y protege el procesamiento frente a los reintentos que pueden ocurrir cuando hay problemas de red.

## Problema que resuelve

Si un proveedor de pagos no recibe la confirmación de un webhook, puede volver a enviarlo. Sin controles, un mismo pago podría acreditarse más de una vez. Este proyecto identifica cada evento mediante un `event_id` único y evita que los reintentos dupliquen el saldo.

## Arquitectura

La aplicación está organizada por responsabilidad:

- `app/main.py`: crea la aplicación FastAPI y expone el endpoint `POST /webhooks/pagos`.
- `app/schemas.py`: valida el cuerpo de entrada y define la respuesta.
- `app/security.py`: comprueba la firma HMAC-SHA256 del cuerpo raw.
- `app/service.py`: procesa cada pago en una transacción SQLite, con idempotencia y rollback.
- `app/database.py`: abre conexiones, configura SQLite y crea las tablas e información inicial.

El procesador utiliza dos tablas:

- **`billeteras`**: almacena el identificador del comercio, su nombre y el saldo actual.
- **`eventos_pago`**: registra cada evento procesado, con su `event_id`, comercio, monto, estado y fecha de creación (`creado_en`).

La base de datos SQLite `pagos.db` y las tablas se crean al ejecutar el programa si todavía no existen. El ejemplo inicializa la billetera del comercio `1` («Tienda Norte»).

## Idempotencia y consistencia

La columna `event_id` de `eventos_pago` tiene una restricción `UNIQUE`. Si llega de nuevo un evento ya registrado, SQLite genera un `sqlite3.IntegrityError`; el procesador lo captura y lo ignora, evitando acreditar el mismo pago otra vez.

El registro del evento y la actualización del saldo se realizan dentro de la misma transacción. Si el comercio no existe, el procesador ejecuta `rollback()` para deshacer el registro del evento y no altera ningún saldo. Solo confirma la operación con `commit()` cuando ambos pasos se completan correctamente. También rechaza montos menores o iguales a cero.

## API FastAPI

La aplicación expone `POST /webhooks/pagos`. Cada solicitud debe incluir `event_id`, `comercio_id` y `monto` en JSON, además del encabezado `X-Webhook-Signature`. La firma es el HMAC-SHA256 hexadecimal del cuerpo HTTP exacto. Los pagos aprobados y los duplicados responden HTTP 200; un comercio inexistente responde HTTP 404 y una firma ausente o inválida responde HTTP 401.

La base de datos SQLite `pagos.db` se crea en la raíz del proyecto al iniciar el servidor. Si `billeteras` está vacía, se inicializa el comercio de prueba `1` («Tienda Norte»).

## Requisitos y ejecución

Se requiere Python 3. Instala las dependencias incluidas en `requirements.txt` y levanta el servidor desde la raíz del proyecto:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

La documentación interactiva de la API queda disponible en `http://127.0.0.1:8000/docs`.

## Variables de entorno

`WEBHOOK_SECRET` define la clave usada para validar las firmas HMAC. Si no está definida, se utiliza `secreto_super_seguro_123`, destinada únicamente a pruebas locales. En producción, configura una clave fuerte mediante el entorno y no reutilices el valor de desarrollo.

SQLite usa un timeout de 10 segundos para esperar bloqueos, WAL para permitir mejor concurrencia entre lecturas y escrituras, y `synchronous=NORMAL` para las conexiones.

## Generar una firma de prueba

Calcula la firma sobre los mismos bytes JSON que enviarás en el cuerpo. Este ejemplo genera la firma para una solicitud válida:

```python
import hashlib
import hmac

secreto = b"secreto_super_seguro_123"
cuerpo = b'{"event_id":"evt_003","comercio_id":1,"monto":10000}'
firma = hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()
print(firma)
```

Envía el cuerpo sin modificar junto con la firma impresa:

```bash
curl -X POST http://127.0.0.1:8000/webhooks/pagos \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Signature: <firma_generada>" \
  --data-binary '{"event_id":"evt_003","comercio_id":1,"monto":10000}'
```

La clave incluida es únicamente para pruebas locales; en producción debe configurarse como un secreto externo y protegido.

## Pruebas automatizadas

Ejecuta la suite desde la raíz del proyecto:

```bash
pytest -v
```

Cada prueba crea su propia base temporal, sin modificar `pagos.db`. La suite comprueba firmas, validación de montos, saldo, idempotencia, rollback y reintentos concurrentes.
