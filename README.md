# Sistema de Gestión del Servicio de Alimentación y Dietética

**Hospital Interzonal de Agudos Especializado en Pediatría "Sor María Ludovica" (La Plata)**

Aplicación web integral para digitalizar y administrar el circuito completo de alimentación hospitalaria: gestión de padrones, carga nominada de pedidos por sector, revisión y autorización de raciones, control de cupos, generación de almuerzos para residentes, reportes consolidados y registro de entregas en tiempo real en **Modo Kiosco**.

---

## Arquitectura General

El repositorio está dividido en dos módulos principales que operan de forma coordinada:

1. **Backend y Panel Privado de Administración (`admin/`)**
   - Desarrollado con **Flask 3**, **SQLAlchemy** y **PostgreSQL**.
   - Expone la **API REST** (`/api/*`) consumida por el portal operativo.
   - Incluye la **aplicación privada con templates Jinja2**, de uso exclusivo para el rol **Administrador**.
2. **Portal Web Operativo (`portal/`)**
   - Single Page Application (SPA) desarrollada con **Vue.js 3**, **Vite**, **Pinia**, **Vue Router** y **Tailwind CSS 4**.
   - Interfaz unificada con control de acceso por rol para **Jefe de Servicio**, **Servicio de Alimentación** y **Sector Comedor** (interfaz táctil en Modo Kiosco).

> El rol **Administrador** opera exclusivamente desde la aplicación privada de Flask (`admin/`) y tiene bloqueado el ingreso al portal Vue.js.

---

## Roles y Funcionalidades

| Rol | Interfaz | Funcionalidades principales |
| --- | --- | --- |
| **Administrador** | App Privada (`admin/`) | Gestión de usuarios y roles, sectores hospitalarios, padrón de personal (alta/edición e importación CSV), tipos de menú, parámetros globales del sistema (horario de corte y modo mantenimiento) y perfil. |
| **Jefe de Servicio** | Portal Web (`/pedidos`, `/mis-pedidos`) | Carga nominada de pedidos diarios, semanales o mensuales respetando el horario de corte; clasificación automática de solicitudes regulares vs. excepciones según cupo; incorporación de residentes; edición, eliminación e historial de pedidos. |
| **Servicio de Alimentación** | Portal Web (`/autorizaciones`, `/alimentacion/*`) | Revisión, autorización granular o rechazo con motivo (con control de concurrencia optimista), generación automática de almuerzos para residentes, administración de cupos por sector/comida, reportes consolidados con gráficos y exportación de planillas CSV. |
| **Sector Comedor** | Portal Web — Modo Kiosco (`/comedor`) | Pantalla táctil para tablets con teclado numérico de búsqueda por DNI, validación de comidas autorizadas y tipo de menú, registro nominal de entregas sin duplicados, resumen diario, indicador de conectividad (`/api/health`) y reinicio automático por inactividad. |

### Reglas operativas destacadas
- **Un pedido por sector y fecha:** agrupa Desayuno, Almuerzo, Merienda y Cena, evitando duplicados en cargas individuales o por rango.
- **Regulares vs. Excepciones:** el backend clasifica automáticamente las solicitudes según el cupo vigente del sector para cada comida.
- **Validación cruzada de residentes:** impide asignar la misma comida en la misma fecha a un residente en más de un sector o duplicarla con almuerzos automáticos.
- **Modo Mantenimiento global:** configurable desde el panel privado; redirige automáticamente el portal operativo a `/mantenimiento` y responde `503` en los endpoints operativos hasta su desactivación.
- **Autenticación dual:** inicio de sesión tradicional (email y contraseña) e integración con **Google Identity Services (OAuth 2.0)** mediante Bearer Tokens.

---

## Stack Tecnológico

### Backend (`admin/`)
- **Lenguaje y gestor:** Python >= 3.13, Poetry
- **Framework Web:** Flask 3.1+, Flask-Session (`cachelib`), Jinja2
- **Base de datos:** PostgreSQL, SQLAlchemy (`flask-sqlalchemy`, `flask-sqlalchemy-lite`), `psycopg` 3
- **Seguridad y Auth:** Bearer Tokens, `bcrypt`, `google-auth` (Google Identity Services)
- **Testing:** `pytest`

### Frontend (`portal/`)
- **Framework:** Vue.js 3.5 (Composition API), Vite 8
- **Estado y Enrutamiento:** Pinia 4, Vue Router 5
- **UI y Visualización:** Tailwind CSS 4, Chart.js 4
- **Calidad de código:** ESLint, Oxlint, Prettier

---

## Estructura del Repositorio

```text
.
├── admin/                          # Backend Flask (API REST + App Privada Jinja2)
│   ├── main.py                     # Punto de entrada de desarrollo
│   ├── pyproject.toml              # Dependencias y configuración de Poetry
│   ├── .env.example                # Plantilla de variables de entorno
│   ├── seed.py                     # Carga inicial de permisos, roles, sectores, usuarios y config
│   ├── src/
│   │   ├── core/
│   │   │   ├── database.py         # Conexión y creación de tablas
│   │   │   ├── models/             # Modelos SQLAlchemy (Pedido, DetallePedido, Cupo, Entrega, etc.)
│   │   │   ├── seeds/              # Módulos de datos semilla
│   │   │   ├── services/           # Lógica de negocio por dominio
│   │   │   └── validators/         # Validaciones de dominio
│   │   └── web/
│   │       ├── __init__.py         # Factory create_app() y registro de blueprints
│   │       ├── config.py           # Configuraciones (development, production, testing)
│   │       ├── api/                # Endpoints REST (/api/*)
│   │       ├── controllers/admin/  # Controladores del panel privado de Administrador
│   │       ├── decorators/         # Decoradores de autenticación y permisos
│   │       ├── handlers/           # Manejo de errores HTTP y filtro de mantenimiento
│   │       └── templates/          # Vistas Jinja2 del panel privado
│   └── tests/                      # Suite de tests de integración con pytest
└── portal/                         # Frontend SPA (Vue.js 3 + Vite)
    ├── package.json                # Dependencias y scripts npm
    ├── vite.config.js              # Configuración de Vite y proxy /api -> Flask
    ├── .env.example                # Plantilla de variables de entorno del portal
    └── src/
        ├── components/             # Componentes compartidos, pedidos y modo kiosco
        ├── composables/            # Lógica reactiva (reloj, inactividad, health check, toasts)
        ├── router/                 # Rutas y guardias de autenticación, roles y mantenimiento
        ├── services/               # Cliente HTTP centralizado (apiClient.js)
        ├── stores/                 # Stores de Pinia (auth, config, authorizations, kiosk, etc.)
        ├── utils/                  # Helpers de fechas, texto y validaciones
        └── views/                  # Vistas por módulo operativo
```

---

## Requisitos Previos

- **Python** `>= 3.13` y **Poetry**
- **Node.js** `^22.18.0 || >=24.12.0` y **npm**
- **PostgreSQL** (recomendado 16+) en ejecución

---

## Instalación y Puesta en Marcha Local

### 1. Clonar el repositorio

```bash
git clone https://github.com/JuanEsc17/SorMariaLudovica.git
cd SorMariaLudovica
```

### 2. Crear la base de datos en PostgreSQL

Creá una base de datos vacía en PostgreSQL (por ejemplo `proyecto_de_software` o `ludovica`) con un usuario con permisos de lectura/escritura.

### 3. Configurar y levantar el Backend (`admin/`)

```bash
cd admin
```

1. Copiá el archivo de variables de entorno y completá los valores de tu base de datos:

   ```bash
   cp .env.example .env
   ```

   Variables principales en `admin/.env`:

   ```env
   DB_USER=postgres
   DB_PASSWORD=tu_password
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=proyecto_de_software

   SECRET_KEY=clave_secreta_segura
   FLASK_APP=src.web

   # Opcional: requerido para login con Google Identity Services
   GOOGLE_CLIENT_ID=
   ```

2. Instalá las dependencias con Poetry:

   ```bash
   poetry install
   ```

3. Cargá los datos iniciales (roles, permisos, sectores, catálogos, usuarios base y parámetros del sistema):

   ```bash
   poetry run python seed.py
   ```

   > Para cargar además datos de demostración (personal extra y comidas autorizadas de prueba), ejecutá:
   > ```bash
   > poetry run python seed.py --demo
   > ```

4. Iniciá el servidor de desarrollo Flask (escucha en `http://127.0.0.1:5000`):

   ```bash
   poetry run python main.py
   ```

### 4. Configurar y levantar el Portal Frontend (`portal/`)

En otra terminal, desde la raíz del repositorio:

```bash
cd portal
```

1. Copiá el archivo de variables de entorno:

   ```bash
   cp .env.example .env
   ```

   Variables principales en `portal/.env`:

   ```env
   # Opcional: mismo Client ID OAuth 2.0 configurado en el backend
   VITE_GOOGLE_CLIENT_ID=

   # En desarrollo, /api utiliza el proxy de vite.config.js hacia http://127.0.0.1:5000
   VITE_API_URL=/api
   ```

2. Instalá las dependencias e iniciá el servidor de desarrollo Vite (escucha en `http://localhost:5173`):

   ```bash
   npm install
   npm run dev
   ```

### Usuarios de prueba creados por `seed.py`

> Solo para entornos de desarrollo local. Modificar o deshabilitar antes de desplegar en producción.

| Rol | Email | Contraseña | Acceso |
| --- | --- | --- | --- |
| Administrador | `admin@hospital.com` | `admin123` | App Privada (`http://127.0.0.1:5000`) |
| Servicio de Alimentación | `alimentacion@hospital.com` | `alim123` | Portal Web (`http://localhost:5173`) |
| Sector Comedor | `comedor@hospital.com` | `comedor123` | Portal Web — Modo Kiosco (`http://localhost:5173`) |
| Jefe de Servicio (Quirófano) | `jefe.quirofano@hospital.com` | `jefe123` | Portal Web (`http://localhost:5173`) |

---

## Resumen de Endpoints de la API REST

Todos los endpoints del portal están prefijados bajo `/api` y aceptan autenticación vía cabecera `Authorization: Bearer <token>` (excepto los marcados como públicos).

| Grupo | Rutas principales | Descripción |
| --- | --- | --- |
| **Sistema** | `GET /api/health/` · `GET /api/configuration/` | Health check de API/BD y parámetros globales (públicos). |
| **Autenticación** | `POST /api/auth/login` · `POST /api/auth/google` · `GET /api/auth/me` · `POST /api/auth/logout` | Login clásico, OAuth2 con Google, sesión actual y cierre de sesión. |
| **Pedidos** | `GET/POST /api/requests` · `GET/PUT/DELETE /api/requests/<id>` | Carga, consulta, edición y baja de pedidos por sector y fecha. |
| **Autorizaciones** | `GET /api/authorizations` · `GET/PUT /api/authorizations/<id>` · `POST /api/authorizations/<id>/reject` · `GET /api/authorization-dates` | Revisión, autorización granular, rechazo con motivo y calendario de fechas con pedidos. |
| **Residentes** | `POST /api/resident-lunches` | Generación automática de almuerzos para personal residente. |
| **Cupos** | `GET/POST /api/quotas` · `GET/PUT/DELETE /api/quotas/<id>` | Administración de cupos de comensales por sector y comida. |
| **Entregas (Kiosco)** | `GET /api/authorized-meals/` · `GET /api/authorized-meals/<person_id>` · `GET/POST /api/deliveries/` · `GET /api/deliveries/<id>` · `GET /api/deliveries/summary` | Consulta de comidas autorizadas (incluye exportación CSV) y registro nominal de entregas. |
| **Reportes** | `GET /api/summaries/requests` · `authorizations` · `deliveries` · `consolidated` | Resúmenes estadísticos y comparativos consolidados. |
| **Catálogos** | `GET /api/sectors/` · `GET /api/sectors/<id>/personnel` · `GET/POST/PUT/DELETE /api/personnel/` · `GET /api/personnel-types` · `GET /api/menu-types` | Consulta y gestión de sectores, personal, tipos de personal y tipos de menú. |

---

## Pruebas y Calidad de Código

### Backend (`admin/`)

```bash
cd admin
poetry run pytest
```

Suites incluidas en `admin/tests/`:
- `test_requests_api.py`
- `test_authorizations_api.py`
- `test_resident_lunches_api.py`
- `test_cupos_api.py`
- `test_personnel_api.py`
- `test_sectors_api.py`
- `test_summaries_api.py`
- `test_configuration_and_maintenance.py`

### Frontend (`portal/`)

```bash
cd portal
npm run lint     # Oxlint + ESLint con corrección automática
npm run format   # Prettier sobre src/
npm run build    # Build de producción en portal/dist/
```

---

## Autores

**Grupo 15** — Proyecto de Software 2026 (Facultad de Informática, UNLP):

- **Daniela Calizaya Villamonte**
- **Gonzalo Battistella**
- **Juan Escudero**
- **Malena Carrasco Dattoli**
- **Marianela Alfonso**

