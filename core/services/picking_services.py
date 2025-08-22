import pandas as pd
import numpy as np
from utils.transformations.transform_functions import obtener_promedio_agrupado, obtener_tabla_agrupada
from utils.graphs.plotly_graphs import grafica_barras_horizontal, grafica_lineas_doble



# Obtener los objetivos por mes
def get_objetivos_por_mes(objetivos, nombre_cedi, cedi):

    # Saber si se tiene algún filtro
    if not nombre_cedi and not cedi:
        objetivos = objetivos.loc[objetivos['Cod. Cedi']=='Total'].copy()
    else:
        if nombre_cedi:
            objetivos = objetivos.loc[objetivos['Nombre Cedi'].isin(nombre_cedi)].copy()
        if cedi:
            objetivos = objetivos.loc[objetivos["Cod. Cedi"].isin(cedi)].copy()

    # Convertir los objetivos a enteros
    objetivos_mes_int = objetivos.loc[~(objetivos['Mes'].str.startswith('FY'))].copy()
    objetivos_mes_int['Mes'] = objetivos_mes_int['Mes'].astype(int)

    # Agrupar por mes
    objetivos_por_mes = obtener_promedio_agrupado(
        objetivos_mes_int, 'Objetivo', ['Mes'], ['mean'], ignorar_ceros=True
    )

    return objetivos_por_mes


# Obtener la productividad por mes
def get_productividad_por_mes(df, objetivos_por_mes):

    # Agrupar el dataframe por sus niveles
    productividad_por_mes = obtener_promedio_agrupado(
        df, 'CX', ['Mes', 'Cod. Operador', 'Fecha'], ['mean', 'mean', 'sum'], ignorar_ceros=True,
    )

    # Obtener los objetivos
    productividad_por_mes = pd.merge(productividad_por_mes, objetivos_por_mes, how='left', on='Mes')

    return productividad_por_mes


# Obtener la productividad por cedi
def get_productividad_por_cedi(df):

    # Agrupar por sus niveles
    productividad_por_cedi = obtener_promedio_agrupado(
        df, 'CX', ['Cod. Cedi', 'Cod. Operador', 'Fecha'], ['mean', 'mean', 'sum'], ignorar_ceros=True,
        extra_df=df[['Cod. Cedi', 'Nombre Cedi']].drop_duplicates(), merge_col='Cod. Cedi'
    )[['Cod. Cedi', 'Nombre Cedi', 'CX']]

    return productividad_por_cedi


# Obtener la productividad por hora
def get_productividad_por_hora(df):

    # Obtener el la tabla sumarizada
    summarized_df = obtener_tabla_agrupada(df, ['Cod. Cedi', 'Cod. Operador', 'fecha'], ['CX', 'Dur'])
    summarized_df['Mes'] = summarized_df['fecha'].dt.month
    summarized_df['Hora'] = np.divide(summarized_df['Dur'], 3600)
    summarized_df['CX x Hora'] = np.divide(summarized_df['CX'], summarized_df['Hora'])

    # Obtener la agrupación por mes
    productividad_por_hora_mes = obtener_promedio_agrupado(summarized_df, 'CX x Hora', ['Mes'], ['mean'], ignorar_ceros=True)

    # Obtener la agrupación por cedi
    productividad_por_hora_cedi = obtener_promedio_agrupado(summarized_df, 'CX x Hora', ['Cod. Cedi'], ['mean'], ignorar_ceros=True)

    return productividad_por_hora_mes, productividad_por_hora_cedi