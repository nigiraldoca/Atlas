import pandas as pd
from utils.transformations.transform_functions import obtener_promedio_agrupado
from utils.graphs.plotly_graphs import grafica_barras_horizontal, grafica_lineas_doble



# Obtener los objetivos por mes
def get_objetivos_por_mes(objetivos, nombre_cedi, cedi):

    if not nombre_cedi and not cedi:
        objetivos = objetivos.loc[objetivos['Cod. Cedi']=='Total'].copy()
    else:
        if nombre_cedi:
            objetivos = objetivos.loc[objetivos['Nombre Cedi'].isin(nombre_cedi)].copy()
        if cedi:
            objetivos = objetivos.loc[objetivos["Cod. Cedi"].isin(cedi)].copy()
    objetivos_mes_int = objetivos.loc[~(objetivos['Mes'].str.startswith('FY'))].copy()
    objetivos_mes_int['Mes'] = objetivos_mes_int['Mes'].astype(int)
    objetivos_por_mes = obtener_promedio_agrupado(
        objetivos_mes_int, 'Objetivo', ['Mes'], ['mean'], ignorar_ceros=True
    )

    return objetivos_por_mes


# Obtener la productividad por mes
def get_productividad_por_mes(df, objetivos_por_mes):

    productividad_por_mes = obtener_promedio_agrupado(
        df, 'CX', ['Mes', 'Cod. Operador', 'Fecha'], ['mean', 'mean', 'sum'], ignorar_ceros=True,
    )
    productividad_por_mes = pd.merge(productividad_por_mes, objetivos_por_mes, how='left', on='Mes')

    return productividad_por_mes


# Obtener la productividad por cedi
def get_productividad_por_cedi(df):

    productividad_por_cedi = obtener_promedio_agrupado(
        df, 'CX', ['Cod. Cedi', 'Cod. Operador', 'Fecha'], ['mean', 'mean', 'sum'], ignorar_ceros=True,
        extra_df=df[['Cod. Cedi', 'Nombre Cedi']].drop_duplicates(), merge_col='Cod. Cedi'
    )[['Cod. Cedi', 'Nombre Cedi', 'CX']]

    return productividad_por_cedi