import pandas as pd



# Función para obtener la agregación de un promedio
def obtener_promedio_agrupado_fecha(df, cols_grouping_sec, col_result, agg_method='mean'):

    df_grouping_dict = {}

    for i in range(len(cols_grouping_sec)):
        if i == len(cols_grouping_sec) - 1:
            agg_method_df = agg_method
        else:
            agg_method_df = 'sum'
        df_grouping_cols = df.groupby([cols_grouping_sec[:len(cols_grouping_sec)-i]]).agg({col_result: agg_method_df})

        df_grouping_dict[f'nivel_{i}'] = df_grouping_cols
    
    return df_grouping_dict[f'nivel_{len(cols_grouping_sec)-1}']