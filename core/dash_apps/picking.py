from django_plotly_dash import DjangoDash
from dash import html, dcc, dash_table
from dash.dependencies import Input, Output, State
import plotly.express as px
import pandas as pd
from datetime import date, timedelta
from core.data.picking_repo import get_filter_options, get_query_picking, get_picking_objectives
from utils.transformations.transform_functions import obtener_promedio_agrupado
from utils.graphs.plotly_graphs import grafica_barras_horizontal, grafica_lineas_doble
from core.services.picking_services import get_objetivos_por_mes, get_productividad_por_mes, get_productividad_por_cedi


app = DjangoDash("Picking", suppress_callback_exceptions=True)



#____________Barra de Filtros______________#
_opts = get_filter_options()
hoy = date.today()
ini_default = (hoy.replace(day=1, month=1)).isoformat()
fin_default = hoy.isoformat()



#______________Layout______________#
app.layout = html.Div([

    # Sidebar de filtros (colapsable)
    html.Div([
        html.H4("Filtros"),

        dcc.Dropdown(
            id="nombre-cedi-dropdown",
            options=[{"label": o, "value": o} for o in _opts["nombre_cedis"]],
            placeholder="Seleccione CEDI",
            multi=True
        ),

        dcc.Dropdown(
            id="cedi-dropdown",
            options=[{"label": o, "value": o} for o in _opts["cedis"]],
            placeholder="Seleccione Código CEDI",
            multi=True
        ),

        dcc.Dropdown(
            id="zona-dropdown",
            options=[{"label": o, "value": o} for o in _opts["zonas"]],
            placeholder="Seleccione Zona",
            multi=True
        ),

        dcc.Dropdown(
            id="tipo-dropdown",
            options=[{"label": o, "value": o} for o in _opts["tipos_udt"]],
            placeholder="Seleccione Tipo UDT+",
            multi=True
        ),

        dcc.DatePickerRange(
            id="date-range",
            start_date=ini_default,
            end_date=fin_default
        ),
    ],
    id="filters-sidebar",
    style={
        "position": "fixed",
        "top": "50px",
        "left": "-300px",     # oculto totalmente
        "width": "280px",
        "height": "100%",
        "background": "#fafafa",
        "padding": "0px",
        "transition": "left .3s, border-right .3s",
        "overflowY": "auto",
        "zIndex": "1500",
    }),

    # Botón flotante para abrir/cerrar filtros (estilo compacto)
    html.Button("⚙️",
        id="toggle-picking-filters",
        n_clicks=0,
        style={
            "position": "fixed",
            "top": "0px",        # puedes moverlo a tu gusto
            "left": "-5px",        # pegado al borde
            "width": "50px",
            "height": "50px",
            "borderRadius": "5%",
            "border": "1px solid #ddd",
            "background": "#fff",
            "cursor": "pointer",
            "zIndex": "2001",
            "lineHeight": "16px",
            "padding": "0",
            "boxShadow": "0 2px 4px rgba(0,0,0,0.2)"
        }
    ),

    # Contenido principal
    html.Div([

        # Gráfica Productividad por Mes
        dcc.Graph(
            id='productividad-por-mes'
        ),

        # Gráfica Productividad por CEDI
        dcc.Graph(
            id='productividad-por-cedi'
        ),

        # Temporales para pruebas
        dash_table.DataTable(id="tabla"),
        dash_table.DataTable(id="tabla2"),

    ],
    id="picking-main",
    style={
        "padding": "5px",
        "transition": "margin-left .3s",
        "width": "100%",
        "boxSizing": "border-box",
        "overflowX": "hidden"
    })
],
id='PrincipalPicking',
style={"padding": "0px"})



#_______________Callbacks________________#

# Callback Toggle Filtros
@app.callback(
    Output("filters-sidebar", "style"),
    Output("picking-main", "style"),
    Input("toggle-picking-filters", "n_clicks"),
    State("filters-sidebar", "style"),
    State("picking-main", "style"),
)
def toggle_sidebar(n, sidebar_style, main_style):
    if n % 2 == 1:  # abierto
        sidebar_style["left"] = "0"
        main_style["marginLeft"] = "280px"
    else:  # cerrado
        sidebar_style["left"] = "-280px"
        main_style["marginLeft"] = "0"

    return sidebar_style, main_style


# Callback Data
@app.callback(
    Output("tabla", "data"),
    Output("tabla", "columns"),
    Output("productividad-por-mes", 'figure'),
    Output("productividad-por-cedi", 'figure'),
    Output("tabla2", "data"),
    Output("tabla2", "columns"),
    Input("nombre-cedi-dropdown", "value"),
    Input("cedi-dropdown", "value"),
    Input("tipo-dropdown", "value"),
    Input("zona-dropdown", "value"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date")
)
def actualizar(nombre_cedi, cedi, tipo, zona, d_ini, d_fin):

    #_____________Obtener los dataframes_______________#

    # Query Productividad Picking
    df = get_query_picking(
        nombre_cedi=nombre_cedi,
        cedi=cedi,
        zona=zona,
        tipo=tipo,
        ini=d_ini,
        fin=d_fin
    )

    # Objetivos de Productividad
    objetivos = get_picking_objectives(df)


    #____________Obtener las tablas temporales______________#

    # Obtener los objetivos por mes
    objetivos_por_mes = get_objetivos_por_mes(objetivos, nombre_cedi, cedi)

    # Obtener el promedio de la productividad por mes
    productividad_por_mes = get_productividad_por_mes(df, objetivos_por_mes)

    # Obtener el promedio de la productividad por CEDI
    productividad_por_cedi = get_productividad_por_cedi(df)


    #_____________Generación de las gráficas______________#

    # Productividad por Mes vs Objetivos
    productividad_por_mes_graph = grafica_lineas_doble(productividad_por_mes, 'Mes', 'CX', 'Objetivo', 'Productividad', 'Objetivo')

    # Productividad por CEDI
    productividad_por_cedi_graph = grafica_barras_horizontal(productividad_por_cedi, 'Nombre Cedi', 'CX', 'Productividad por CEDI')


    #___________Devolución del Dataframe_______________#

    # Data y columnas en el formato que espera dash_table
    data = productividad_por_mes.to_dict("records")
    cols = [{"name": c, "id": c} for c in productividad_por_mes.columns]
    data2 = objetivos.to_dict("records")
    cols2 = [{"name": c, "id": c} for c in objetivos.columns]

    return data, cols, productividad_por_mes_graph, productividad_por_cedi_graph, data2, cols2