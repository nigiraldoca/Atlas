import os
import duckdb
from functools import lru_cache
import pandas as pd

# Cargar variables de entorno
from dotenv import load_dotenv
load_dotenv()

# Ruta a GOLD DB (DuckDB)
GOLD_DB = os.getenv("GOLD_DB")

def _conn():
    return duckdb.connect(GOLD_DB, read_only=True)
import duckdb
con = _conn()
print(GOLD_DB)
print(con.execute("SHOW TABLES;").fetchdf())
print(con.execute("SHOW VIEWS;").fetchdf())
#_________________ Utils ________________________________#
def _none_if_blank(x):
    if x is None:
        return None
    if isinstance(x, str) and x.strip() == "":
        return None
    return x

#_________________ Filtros disponibles (desde GOLD) ______#
@lru_cache(maxsize=32)
def get_filter_options() -> dict:
    con = _conn()
    cols = con.execute("PRAGMA table_info('productividad_gold');").fetchdf()
    print(cols)
    sql = """
        SELECT
            array_agg(DISTINCT "Cod. Cedi" ORDER BY "Cod. Cedi")     AS cedis,
            array_agg(DISTINCT "Cod. Cedi+" ORDER BY "Cod. Cedi+")   AS cedis_plus,
            array_agg(DISTINCT "Tipo UDT+" ORDER BY "Tipo UDT+")     AS tipos_udt,
            array_agg(DISTINCT "Zona" ORDER BY "Zona")               AS zonas,
            array_agg(DISTINCT "Operación" ORDER BY "Operación")     AS operaciones,
            MIN(Fecha) AS fecha_min,
            MAX(Fecha) AS fecha_max
        FROM productividad_gold
    """
    row = con.execute(sql).fetchone()
    return {
        "cedis": row[0] or [],
        "cedis_plus": row[1] or [],
        "tipos_udt": row[2] or [],
        "zonas": row[3] or [],
        "operaciones": row[4] or [],
        "fecha_min": row[5].isoformat() if row[5] else None,
        "fecha_max": row[6].isoformat() if row[6] else None,
    }

#_________________ Consulta principal ___________________#
def query_picking(con=None, cedi=None, cedi_plus=None, tipo=None, zona=None, operacion=None, ini=None, fin=None):
    con = con or _conn()

    where = ["1=1"]
    params = []

    if cedi:
        where.append('"Cod. Cedi" = ?')
        params.append(str(cedi))
    if cedi_plus:
        where.append('"Cod. Cedi+" = ?')
        params.append(cedi_plus)
    if tipo:
        where.append('"Tipo UDT+" = ?')
        params.append(tipo)
    if zona:
        where.append('"Zona" = ?')
        params.append(zona)
    if operacion:
        where.append('"Operación" = ?')
        params.append(operacion)
    if ini and fin:
        where.append("Fecha BETWEEN ? AND ?")
        params.extend([ini, fin])
    elif ini:
        where.append("Fecha >= ?")
        params.append(ini)
    elif fin:
        where.append("Fecha <= ?")
        params.append(fin)

    sql = f"""
        SELECT *
        FROM productividad_gold
        WHERE {' AND '.join(where)}
    """
    return con.execute(sql, params).df()
