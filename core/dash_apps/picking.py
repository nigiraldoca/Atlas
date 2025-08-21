from django_plotly_dash import DjangoDash
from dash import html, dcc, dash_table
from dash.dependencies import Input, Output, State
import plotly.express as px
import pandas as pd
from datetime import date, timedelta
from core.data.picking_repo import get_filter_options, query_picking

app = DjangoDash("Picking", suppress_callback_exceptions=True)

#____________Opciones iniciales______________#
_opts = get_filter_options()
hoy = date.today()
ini_default = (hoy - timedelta(days=30)).isoformat()
fin_default = hoy.isoformat()

#______________Layout______________#
app.layout = html.Div([
    # Sidebar de filtros (colapsable)
    html.Div([
        html.H4("Filtros"),
        dcc.Dropdown(
            id="cedi-dropdown",
            options=[{"label": o, "value": o} for o in _opts["cedis"]],
            placeholder="Seleccione CEDI"
        ),
        dcc.Dropdown(
            id="tipo-dropdown",
            options=[{"label": o, "value": o} for o in _opts["tipos_udt"]],
            placeholder="Seleccione Tipo UDT+"
        ),
        dcc.DatePickerRange(
            id="date-range",
            start_date=ini_default,
            end_date=fin_default
        ),
    ], id="filters-sidebar", style={
        "position": "fixed",
        "top": "50px",
        "left": "-300px",     # oculto totalmente
        "width": "280px",
        "height": "100%",
        "background": "#fafafa",
        "padding": "0px",
        # 👇 borde solo cuando esté abierto
        "transition": "left .3s, border-right .3s",
        "overflowY": "auto",
        "zIndex": "1500",
    }),

    # Botón flotante para abrir/cerrar filtros (estilo compacto)
    html.Button("⚙️", id="toggle-picking-filters", n_clicks=0,
        style={
            "position": "fixed",
            "top": "10px",        # puedes moverlo a tu gusto
            "left": "5px",         # pegado al borde
            "width": "50px",
            "height": "50px",
            "borderRadius": "50%",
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
        dcc.Graph(id="fig_line"),
        dash_table.DataTable(id="tabla")
    ], id="picking-main", style={
        "padding": "5px",
        "transition": "margin-left .3s",
        "width": "100%",
        "boxSizing": "border-box",
        "overflowX": "hidden"
    })
], id='PrincipalPicking', style={"padding": "0"})

#______________Callback data______________#
@app.callback(
    Output("fig_line", "figure"),
    Output("tabla", "data"),
    Output("tabla", "columns"),
    Input("cedi-dropdown", "value"),
    Input("tipo-dropdown", "value"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date"),
)
def actualizar(cedi, tipo, d_ini, d_fin):
    df = query_picking(cedi=cedi, tipo=tipo, ini=d_ini, fin=d_fin)
    if df.empty:
        fig = px.line(pd.DataFrame(columns=["Fecha","rows"]), x="Fecha", y="rows", title="Registros por día")
        return fig, [], []

    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    df["Fecha"] = df["fecha"].dt.date
    dfd = df.groupby("Fecha", as_index=False).size().rename(columns={"size": "rows"})

    fig = px.line(dfd, x="Fecha", y="rows", title="Registros por día")

    cols = [{"name": c, "id": c} for c in df.columns]
    data = df.to_dict("records")
    return fig, data, cols

#______________Callback toggle sidebar______________#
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
