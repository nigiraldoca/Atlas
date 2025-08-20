from __future__ import annotations
import os
import duckdb
import pandas as pd
from functools import lru_cache


# Importar la ruta de la data silver
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass



#_________________Importar los datos de Parquet_________________________#

# Directorio base de SILVER y subcarpeta específica
SILVER_DIR_GEN = os.getenv("SILVER_DIR") 
SILVER_DIR = os.path.join(SILVER_DIR_GEN or "", "productividad_picking_letdown")

# Picking_repo: rutas y glob
def _silver_glob() -> str:
    if not SILVER_DIR:
        return ""
    if not os.path.isdir(SILVER_DIR):
        return ""
    # Normaliza a forward slashes para DuckDB
    path = SILVER_DIR.replace("\\", "/")
    return f"{path}/**/*.parquet"

# Función para hacer un DEBUG del contenido del silver repo
def _check_silver_diagnostics() -> dict:
    """Para debug rápido desde consola o vista /health."""
    path = _silver_glob()
    if not path:
        return {
            "ok": False,
            "reason": "SILVER_DIR vacío o carpeta no existe",
            "SILVER_DIR": SILVER_DIR_GEN,
            "SILVER_DIR_RESUELTO": SILVER_DIR,
        }
    # Conteo de archivos (barato)
    import glob
    files = glob.glob(path.replace("/**/", "/**/"), recursive=True)
    return {
        "ok": len(files) > 0,
        "reason": None if files else "No se encontraron .parquet",
        "SILVER_DIR": SILVER_DIR,
        "files_count": len(files),
        "sample": files[:5],
    }

# Generar la conexión al duckdb
def _conn():
    # DB en memoria; DuckDB leerá directamente los Parquet
    return duckdb.connect()



#_______________Generar la consulta de SQL________________#

# Obtener una lista de los filtros que se van a realizar
@lru_cache(maxsize=32)
def get_filter_options() -> dict:
    globp = _silver_glob()
    if not globp:
        return {"cedis": [], "tipos_udt": [], "fecha_min": None, "fecha_max": None}

    con = _conn()
    sql = f"""
        WITH base AS (
            SELECT
                CAST("Fecha" AS DATE) AS fecha,
                "Cod. Cedi" AS cedi,
                "Tipo UDT+" AS tipo_udt
            FROM read_parquet('{globp}')
        )
        SELECT
            (SELECT array_agg(DISTINCT cedi ORDER BY cedi) FROM base) AS cedis,
            (SELECT array_agg(DISTINCT tipo_udt ORDER BY tipo_udt) FROM base) AS tipos_udt,
            (SELECT MIN(fecha) FROM base) AS fecha_min,
            (SELECT MAX(fecha) FROM base) AS fecha_max
    """
    row = con.execute(sql).fetchone()
    fecha_min = row[2].isoformat() if row[2] else None
    fecha_max = row[3].isoformat() if row[3] else None
    return {
        "cedis": row[0] or [],
        "tipos_udt": row[1] or [],
        "fecha_min": fecha_min,
        "fecha_max": fecha_max,
    }

# helper para normalizar strings vacíos
def _none_if_blank(x):
    if x is None:
        return None
    if isinstance(x, str) and x.strip() == "":
        return None
    return x

# Generar la consulta principal
def query_picking(con=None, cedi=None, tipo=None, ini=None, fin=None):
    con = _conn()
    cedi = _none_if_blank(cedi)
    tipo = _none_if_blank(tipo)
    ini  = _none_if_blank(ini)
    fin  = _none_if_blank(fin)

    where = ["1=1"]
    params = []

    if cedi:
        where.append("cod_cedi = ?")
        params.append(cedi)

    if tipo:
        where.append("tipo_udt = ?")
        params.append(tipo)

    # fechas (asumiendo columna 'fecha' es DATE/TIMESTAMP compatible con las cadenas ISO)
    if ini and fin:
        where.append("fecha BETWEEN ? AND ?")
        params.extend([ini, fin])
    elif ini:
        where.append("fecha >= ?")
        params.append(ini)
    elif fin:
        where.append("fecha <= ?")
        params.append(fin)

    sql = f"""
        SELECT
            fecha,
            cod_cedi,
            tipo_udt,
            -- (tus demás columnas/agregaciones)
            metricas
        FROM picking_silver -- o tu origen (tabla/vista/read_parquet)
        WHERE {' AND '.join(where)}
    """

    return con.execute(sql, params).df()