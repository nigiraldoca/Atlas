from django.shortcuts import render
from core.data.picking_repo import get_filter_options

# Create your views here.
def home(request):
    return render(request, "home.html", {"active": "home"})

def picking(request):
    opts = get_filter_options()
    ctx = {
        "cedis": opts["cedis"],
        "tipos_udt": opts["tipos_udt"],
    }
    return render(request, "picking.html", ctx)