from django.shortcuts import render

# Create your views here.
def home(request):
    return render(request, "home.html", {"active": "home"})

def picking(request):
    return render(request, "picking.html", {"active": "picking"})