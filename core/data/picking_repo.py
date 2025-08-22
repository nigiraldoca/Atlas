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

# Ruta a la carpeta de la data
lookups_data_folder = os.path.join(os.getcwd(), '_data', 'lookups')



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
    sql = """
        SELECT
            array_agg(DISTINCT "Cod. Cedi" ORDER BY "Cod. Cedi")     AS cedis,
            array_agg(DISTINCT "Nombre Cedi" ORDER BY "Nombre Cedi")   AS nombre_cedis,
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
        "nombre_cedis": row[1] or [],
        "tipos_udt": row[2] or [],
        "zonas": row[3] or [],
        "operaciones": row[4] or [],
        "fecha_min": row[5].isoformat() if row[5] else None,
        "fecha_max": row[6].isoformat() if row[6] else None,
    }



#_________________ Consulta principal ___________________#
def _build_filter(col, value, params):
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        if not value:   # 👈 lista vacía, no agregamos filtro
            return None
        placeholders = ", ".join(["?"] * len(value))
        params.extend(value)
        return f'{col} IN ({placeholders})'
    else:
        params.append(value)
        return f'{col} = ?'

def query_picking(nombre_cedi=None, cedi=None, tipo=None, zona=None, operacion=None, ini=None, fin=None):
    con = _conn()
    where = ["1=1"]
    params = []

    filtros = [
        _build_filter('"Cod. Cedi"', cedi, params),
        _build_filter('"Nombre Cedi"', nombre_cedi, params),
        _build_filter('"Tipo UDT+"', tipo, params),
        _build_filter('"Zona"', zona, params),
        _build_filter('"Operación"', operacion, params),
    ]
    where.extend([f for f in filtros if f])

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


def get_query_picking(nombre_cedi=None, cedi=None, tipo=None, zona=None, operacion=None, ini=None, fin=None):

    # Query Productividad Picking
    df = query_picking(
        nombre_cedi=nombre_cedi,
        cedi=cedi,
        zona=zona,
        tipo=tipo,
        ini=ini,
        fin=fin
    )

    # Establecer la fecha correctamente
    df["fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    df["Fecha"] = df["fecha"].dt.date

    # Obtener el mes
    df['Mes'] = df["fecha"].dt.month

    return df


#____________Obtener los objetivos_______________#
def get_picking_objectives(df_full):
    picking_objectives = pd.read_excel(os.path.join(lookups_data_folder, 'Objetivos Productividad Picking.xlsx'), dtype={
        'Cod. Cedi': str,
        'Mes': str,
        'Objetivo': float
    })
    picking_objectives = pd.merge(picking_objectives, df_full[['Cod. Cedi', 'Nombre Cedi']].drop_duplicates(), how='left', on='Cod. Cedi')

    return picking_objectives