   
from django.urls import path
from . import views

app_name = "veille"

urlpatterns = [
    path("", views.tableau_de_bord, name="tableau_de_bord"),
    path("lancer_veille/", views.lancer_veille, name="lancer_veille"),
    path("fiche/<int:pk>/resumer/", views.resumer_fiche, name="resumer_fiche"),
]



