import pandas as pd
import plotly.express as px


# Gráfica de barras horizontal
def grafica_barras_horizontal(df, col_index, col_valor, titulo):
    
    # Agrupar por CEDI y calcular promedio
    df_grouped = df.groupby(col_index, as_index=False)[col_valor].mean()
    
    # Ordenar descendente
    df_grouped = df_grouped.sort_values(col_valor, ascending=False)

    # Crear gráfica con Plotly
    fig = px.bar(
        df_grouped,
        x=col_valor,
        y=col_index,
        orientation="h",
        title=titulo
    )

    # Poner mayor valor arriba
    fig.update_layout(yaxis=dict(autorange="reversed"))

    return fig


# Gráfico de líneas doble
def grafica_lineas_doble(df, col_x, col_y1, col_y2, nombre_y1="Serie 1", nombre_y2="Serie 2", titulo=""):
    
    # Reorganizar datos a formato largo (tidy)
    df_melted = df.melt(
        id_vars=[col_x],
        value_vars=[col_y1, col_y2],
        var_name="Serie",
        value_name="Valor"
    )

    # Renombrar las series para que tengan nombres bonitos
    nombre_map = {col_y1: nombre_y1, col_y2: nombre_y2}
    df_melted["Serie"] = df_melted["Serie"].map(nombre_map)

    # Crear gráfica
    fig = px.line(
        df_melted,
        x=col_x,
        y="Valor",
        color="Serie",
        title=titulo,
        markers=True  # puntos sobre la línea
    )

    return fig