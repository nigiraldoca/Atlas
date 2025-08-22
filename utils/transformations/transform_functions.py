import pandas as pd


# Función para obtener una tabla sumarizada
def obtener_tabla_agrupada(df, cols_grouping, cols_results, method='sum'):

    df_grouped = df.groupby(cols_grouping).\
        agg({col: method for col in cols_results}).reset_index()

    return df_grouped


# Función para obtener la agregación de un promedio
def obtener_promedio_agrupado(df, col_result, cols_grouping_sec, agg_method, ignorar_ceros=False, extra_df=None, merge_col=None):

    if ignorar_ceros:
        df = df.loc[df[col_result]!=0].copy()

    df_grouping_dict = {'nivel_0': df}

    for i in range(len(cols_grouping_sec)):
        df_grouping_cols = df_grouping_dict[f'nivel_{i}'].\
            groupby(cols_grouping_sec[:len(cols_grouping_sec)-i]).agg({col_result: agg_method[-(i+1)]})\
                .reset_index()

        df_grouping_dict[f'nivel_{i+1}'] = df_grouping_cols

    if merge_col:
        final_df = pd.merge(df_grouping_dict[f'nivel_{len(cols_grouping_sec)}'], extra_df, how='left', on=merge_col)
    else:
        final_df = df_grouping_dict[f'nivel_{len(cols_grouping_sec)}']
    
    return final_df
