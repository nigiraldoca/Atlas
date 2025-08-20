from django_plotly_dash import DjangoDash
from dash import html, dcc, dash_table
from dash.dependencies import Input, Output
import plotly.express as px
import pandas as pd
from datetime import date, timedelta
from urllib.parse import parse_qs

from core.data.picking_repo import get_filter_options, query_picking

app = DjangoDash("Picking", suppress_callback_exceptions=True)

_opts = get_filter_options()
if not _opts["cedis"] and not _opts["tipos_udt"]:
    get_filter_options.cache_clear()
    _opts = get_filter_options()

FECHA_MIN = pd.to_datetime(_opts["fecha_min"]).date() if _opts["fecha_min"] else None
FECHA_MAX = pd.to_datetime(_opts["fecha_max"]).date() if _opts["fecha_max"] else None
hoy = date.today()
ini_default = max(FECHA_MIN or (hoy - timedelta(days=30)), hoy - timedelta(days=30))
fin_default = FECHA_MAX or hoy

app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Graph(id="fig_line", style={"height": "60vh"}),
    html.Br(),
    dash_table.DataTable(
        id="tabla",
        page_size=10,
        style_table={"overflowX": "auto", "height": "30vh", "overflowY": "auto"},
        style_cell={"fontFamily": "system-ui", "fontSize": "14px", "padding": "6px"},
    ),
], style={"height":"100%", "width":"100%"})

def _parse_params(search: str):
    if not search:
        return {}
    qs = parse_qs(search[1:] if search.startswith('?') else search)
    return {k: (v[0] if isinstance(v, list) and v else v) for k, v in qs.items()}

@app.callback(
    Output("fig_line", "figure"),
    Output("tabla", "data"),
    Output("tabla", "columns"),
    Input("url", "search"),
)
def actualizar(search):
    params = _parse_params(search or "")
    cedi = params.get("cedi") or None
    tipo = params.get("tipo") or None
    d_ini = params.get("ini") or ini_default.isoformat()
    d_fin = params.get("fin") or fin_default.isoformat()

    df = query_picking(
        cedi=cedi,
        tipo=tipo,
        ini=d_ini,      # <— renombrar
        fin=d_fin       # <— renombrar
    )

    if df.empty:
        fig = px.line(pd.DataFrame({"Fecha": [], "rows": []}), x="Fecha", y="rows",
                      title="Sin datos para los filtros")
        return fig, [], []

    dfd = df.groupby("Fecha", as_index=False).size().rename(columns={"size": "rows"})
    fig = px.line(dfd, x="Fecha", y="rows", title="Registros por día")
    fig.update_layout(margin=dict(l=10,r=10,t=60,b=10))

    cols = [{"name": c, "id": c} for c in df.columns]
    data = df.to_dict("records")
    return fig, data, cols
