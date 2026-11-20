# Nuevos Endpoints de la API

Documentación breve de los endpoints agregados a la API REST.

---

## `GET /api/health`

Comprueba la disponibilidad de la API y la conectividad con la base de datos (utilizado por el modo kiosco de comedor).

- **Autenticación:** Público (no requiere token). Exento del modo mantenimiento.
- **Parámetros:** Ninguno.

### Respuestas

**`200 OK`** — API y base de datos operativas:
```json
{
  "status": "ok",
  "database": "connected"
}
```

**`503 Service Unavailable`** — Sin conexión con la base de datos:
```json
{
  "status": "error",
  "database": "disconnected",
  "description": "No se pudo conectar a la base de datos"
}
```

---

## `GET /api/summaries/consolidated`

Devuelve en una sola consulta el resumen consolidado de comidas **pedidas**, **autorizadas**, **no autorizadas/pendientes**, **entregadas** y **no retiradas**, en formato JSON o CSV.

- **Autenticación:** Bearer Token con permiso `summary_authorization` (rol **Servicio de Alimentación**; la exportación CSV también exige ese rol).

### Query Params (opcionales)

| Parámetro | Valores / Formato | Default |
|---|---|---|
| `fecha_desde` | `YYYY-MM-DD` *(obligatorio si `formato=csv`)* | Hoy |
| `fecha_hasta` | `YYYY-MM-DD` *(obligatorio si `formato=csv`; máx. 366 días)* | `fecha_desde` |
| `sector_id` | Entero positivo | — |
| `tipo_comida` | `desayuno`, `almuerzo`, `merienda`, `cena` | — |
| `tipo_menu_id` | Entero positivo | — |
| `condicion` | `regular`, `excepcion`, `todas` | `todas` |
| `estado` | `confirmado`, `autorizado`, `rechazado` | — |
| `agrupar_por` | `dia`, `semana`, `mes`, `sector`, `comida`, `menu`, `condicion` | `dia` |
| `formato` | `json`, `csv` | `json` |

### Respuestas

**`200 OK` (`formato=json`)**:
```json
{
  "filtros": {
    "fecha_desde": "2026-11-20",
    "fecha_hasta": "2026-11-20",
    "agrupar_por": "dia"
  },
  "total_pedidas": 10,
  "total_autorizadas": 8,
  "diferencia_autorizacion": 2,
  "total_entregadas": 6,
  "diferencia_entrega": 2,
  "grupos": [
    {
      "grupo": "2026-11-20",
      "pedidas": 10,
      "autorizadas": 8,
      "no_autorizadas": 2,
      "entregadas": 6,
      "no_retiradas": 2
    }
  ],
  "totales_por_condicion": {
    "regular": { "pedidas": 7, "autorizadas": 7, "entregadas": 5 },
    "excepcion": { "pedidas": 2, "autorizadas": 1, "entregadas": 1 },
    "residentes": { "pedidas": 1, "autorizadas": 0, "entregadas": 0 },
    "total": { "pedidas": 10, "autorizadas": 8, "entregadas": 6 }
  }
}
```
> Nota: `grupo` es un `string` para `dia`, `semana`, `mes`, `comida` y `condicion`, o un objeto `{"id", "nombre"}` para `sector` y `menu`.

**`200 OK` (`formato=csv`)**: Descarga `resumen_consolidado_<fecha_desde>_<fecha_hasta>.csv` (`text/csv; charset=utf-8`) con columnas `Grupo, Pedidas, Autorizadas, No Autorizadas / Pend., Entregadas, No Retiradas` y filas finales de totales por condición y general.

**Errores:** `400` (filtros o formato inválidos), `401` (no autenticado / token inválido), `403` (sin permiso), `503` (modo mantenimiento activo).
