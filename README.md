# Mini Sistema de Pedidos

Sistema web multi-comercio para realizar pedidos desde el celular sin registro, gestionar pedidos desde un panel privado por comercio y confirmar pagos mediante una pasarela simulada con firma HMAC-SHA256.

## Tecnologías utilizadas

- Python 3 + Django
- PostgreSQL + psycopg2-binary
- django-environ para variables de entorno
- Pillow para fotos opcionales de productos
- HTML, CSS y JavaScript nativo
- Pruebas automatizadas con el framework de tests de Django

## Requisitos previos

- Python 3.10 o superior
- PostgreSQL instalado y en ejecución en el puerto 5432
- pgAdmin o psql para administrar la base de datos

## Instalación, base de datos y ejecución (Pasos 1 al 7 integrados)

Ejecuta en orden desde la terminal en la raíz del proyecto (Windows):

    # Paso 1: Clonar el repositorio
    git clone <URL-DE-TU-REPOSITORIO>
    cd Mini-sistema-de-pedidos

    # Paso 2: Crear y activar el entorno virtual
    python -m venv venv
    venv\Scripts\activate

    # Paso 3: Instalar dependencias
    pip install -r requirements.txt

    # Paso 4: Crear la base de datos y el usuario en PostgreSQL
    # (Ejecutar en pgAdmin Query Tool o psql conectado a la base postgres;
    #  si pgAdmin da "CREATE DATABASE cannot run inside a transaction block",
    #  ejecutar cada línea por separado o activar Auto-commit)
    CREATE USER django_user WITH PASSWORD 'django_pass_123';
    CREATE DATABASE django_db OWNER django_user;
    GRANT ALL PRIVILEGES ON DATABASE django_db TO django_user;

    # Paso 5: Configurar variables de entorno
    copy .env.example .env

    # Editar el archivo .env recién creado con estos valores:
    # DEBUG=True
    # SECRET_KEY=una_clave_secreta_larga_y_aleatoria
    # ALLOWED_HOSTS=localhost,127.0.0.1
    # DATABASE_URL=postgres://django_user:django_pass_123@127.0.0.1:5432/django_db
    # PAGO_SECRET_KEY=mi_clave_secreta_hmac_123
    # TASA_BS=36.50

    # Paso 6: Aplicar migraciones
    python manage.py migrate

    # Paso 7: Crear los datos de demostración (2 comercios, productos y usuarios)
    python manage.py crear_datos_demo

    # Paso 8: Levantar el servidor
    python manage.py runserver

> El archivo `.env` está en `.gitignore` y no se sube al repositorio.

### Datos creados por `crear_datos_demo`

- Comercio: Pizzería El Sol — URL: `/c/pizzeria-el-sol/` — Usuario: `pizzeria` — Contraseña: `pizzeria123`
- Comercio: Burger House — URL: `/c/burger-house/` — Usuario: `burger` — Contraseña: `burger123`

Abrir en el navegador: `http://127.0.0.1:8000/c/pizzeria-el-sol/`

## Rutas principales

- GET `/c/<slug>/` : Menú público del comercio (cliente, sin registro)
- POST `/c/<slug>/confirmar/` : Confirmar pedido con nombre y teléfono
- GET `/pedido/<numero>/` : Consultar estado del pedido
- GET `/pedido/<numero>/estado.json` : Estado en JSON para actualización sin recargar
- GET/POST `/panel/login/` : Inicio de sesión del comercio
- GET `/panel/` : Lista de pedidos del comercio autenticado
- POST `/panel/pedido/<id>/estado/` : Cambiar estado de un pedido propio
- POST `/api/pagos/notificacion` : Notificación de pago simulada con HMAC-SHA256

Estados de pedido: `Recibido`, `en-preparacion`, `listo`, `entregado`.

## Pasarela de pago simulada

Endpoint: `POST /api/pagos/notificacion`

JSON recibido:

    {
      "pedido": "PED-ABC123",
      "referencia": "REF-001",
      "monto": "10.50"
    }

Validaciones:
- Firma HMAC-SHA256 en encabezado `X-Firma` calculada sobre el cuerpo exacto usando `PAGO_SECRET_KEY`. Firma inválida -> 401.
- Monto distinto al total del pedido -> 400.
- Pago válido -> marca `pagado=True` y guarda `nro_referencia` -> 200.
- Notificación repetida (misma referencia en el mismo pedido) -> 200 sin duplicar ni dar error (idempotencia).
- Referencia usada en otro pedido -> 409.

Ejemplo para calcular la firma:

    python -c "import hmac, hashlib; body=b'{\"pedido\":\"PED-ABC123\",\"referencia\":\"REF-1\",\"monto\":\"10.50\"}'; print(hmac.new(b'mi_clave_secreta_hmac_123', body, hashlib.sha256).hexdigest())"

Ejemplo con curl:

    curl -X POST http://127.0.0.1:8000/api/pagos/notificacion ^
      -H "Content-Type: application/json" ^
      -H "X-Firma: <FIRMA_CALCULADA>" ^
      -d "{\"pedido\":\"PED-ABC123\",\"referencia\":\"REF-1\",\"monto\":\"10.50\"}"

## Pruebas automatizadas

    python manage.py test pedidos

Pruebas incluidas sobre el punto 4:
- Firma válida marca el pedido como pagado.
- Firma inválida es rechazada (401).
- Notificación repetida no duplica ni da error (idempotencia).
- Monto que no coincide es rechazado (400).

## Seguridad y aislamiento por comercio

- Cada comercio tiene un usuario asociado (OneToOneField).
- Los productos y pedidos pertenecen a un comercio mediante ForeignKey.
- El panel filtra siempre por `request.user.comercio`.
- Al cambiar estado se usa `get_object_or_404(Pedido, pk=pk, comercio=comercio)` para impedir acceso a pedidos de otro comercio.
- Las claves y credenciales viven en `.env` fuera de Git.
- La validación de firma usa `hmac.compare_digest`.

## Extras implementados

- Montos mostrados en USD y en bolívares con tasa configurable `TASA_BS`.
- Estado del pedido actualizado sin recargar la página mediante polling cada 3 segundos a `/pedido/<numero>/estado.json`.

## Decisiones tomadas

- Se usó `django-environ` para centralizar configuración en `.env` y soportar `DATABASE_URL`.
- Se usó `psycopg2-binary` por compatibilidad en Windows.
- El número de pedido se genera automáticamente con formato `PED-XXXXXX`.
- `nro_referencia` es único a nivel de base de datos para reforzar la idempotencia.
- No se implementó Docker ni Django REST Framework para priorizar estabilidad, seguridad y pruebas dentro del tiempo asignado.
- En desarrollo `DEBUG=True`; para producción debe cambiarse a `False`, configurar `ALLOWED_HOSTS` reales y servir `media/` con el servidor web.