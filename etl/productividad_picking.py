#_________Importar Librerías_________#

import duckdb

# os
import os

# dotenv
from dotenv import load_dotenv
load_dotenv()

# sys
import sys
sys.path.append(os.path.join((os.path.dirname(os.getcwd())), '_BotsHelpers', 'BO_Helpers'))

# pandas
import pandas as pd

# date
from datetime import date


# Obtener los módulos adicionales
from bo_functions import BO_Reports_Finder #type:ignore



#_________Constantes________#

# Paths base
BASE = os.path.join(os.getcwd(), '_data')
BRONZE = os.path.join(BASE, 'bronze')
SILVER = os.path.join(BASE, 'silver', 'productividad_picking_letdown')
GOLD_DB = os.path.join(BASE, 'gold', 'cedis.duckdb')

# Credenciales desde entorno (mejor práctica)
USER = os.getenv("BO_USER")
PWD  = os.getenv("BO_PASSWORD")
AUTH = os.getenv("BO_AUTH")



#____________Generar la extracción del reporte desde BO___________#

# Usar BO_Reports_Finder para descargar el reporte
raw_csv = os.path.join(os.getcwd(), '_data', 'bronze', 'productividad_picking_letdown.csv')
bo = BO_Reports_Finder(user=USER, password=PWD, auth_method=AUTH)
csv_file = bo.descargar_csv_bo(document_id="264906411", file_path=raw_csv, convertir_a_gz=True)
bo.logout()

# Normalizar los tipos de datos
csv_file.rename(columns={
    'Date': 'Fecha',
    'Cant. Ejecutada (CX)': 'CX',
    'Dur. Ejecución (segs.)': 'Dur',
    'Cant. Contenedores': 'Contenedores',
    'Nro. Lineas': 'Lineas',
    'Nro. Acciones': 'Acciones',
    'Nro. Suspendidas': 'Suspendidas'
}, inplace=True)
numeric_columns = ['CX', 'Dur', 'Contenedores', 'Lineas', 'Acciones', 'Suspendidas']
for column in numeric_columns:
    csv_file[column] = pd.to_numeric(csv_file[column], errors='coerce')
str_columns = ['Cod. Cedi', 'Cod. Operador']
for column in str_columns:
    csv_file[column] = csv_file[column].astype(str)
csv_file['Fecha'] = pd.to_datetime(csv_file['Fecha'], format="%d-%m-%Y")

# Exportar a parquet
part_dir = os.path.join(SILVER, f'year={date.today().year}')
os.makedirs(part_dir, exist_ok=True)
silver_parquet = os.path.join(part_dir, 'part-000.parquet')
csv_file.to_parquet(silver_parquet, index=False)

# Servir al dashboard: DuckDB lee Parquet (gold)
con = duckdb.connect(GOLD_DB)
con.execute(f"""
CREATE OR REPLACE VIEW productividad_pl AS
SELECT * FROM read_parquet('{SILVER}/**/*.parquet');
""")
con.close()



#____________________Obtener la capa gold enriqueciendo los datos___________________#

# Leer catálogo de CEDIs (lookup desde Excel)
cedis_file = os.path.join(BASE, "lookups", "Centros de Distribución.xlsx")
cedis_df = pd.read_excel(cedis_file, dtype={"Cod. Cedi": str, "Cuentas": str})

# Conectar a DuckDB (Gold DB)
con = duckdb.connect(GOLD_DB)

# Registrar el DataFrame de catálogos como tabla temporal
con.register("cedis_df", cedis_df)

# Crear vista enriquecida en Gold
con.execute(f"""
CREATE OR REPLACE TABLE productividad_gold AS
SELECT
    s.*,
    c."Nombre Cedi",
    c."ZONA" AS Zona,
    c."Operación"
FROM read_parquet('{SILVER}/**/*.parquet') s
LEFT JOIN cedis_df c
ON s."Cod. Cedi" = c."Cod. Cedi";
""")

print(con.execute("PRAGMA table_info(productividad_gold)").fetchdf())

con.close()
