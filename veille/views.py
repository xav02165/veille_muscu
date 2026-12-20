from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def tableau_de_bord(request):
    return render(request, "veille/tableau_de_bord.html")