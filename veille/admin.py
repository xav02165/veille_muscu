from django.contrib import admin
from .models import Fiche, Source


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("nom", "type_source", "actif", "date_ajout")
    list_filter = ("type_source", "actif")
    search_fields = ("nom", "url_flux")


@admin.register(Fiche)
class FicheAdmin(admin.ModelAdmin):
    list_display = ("titre", "source", "statut_filtre", "date_publication", "date_creation")
    list_filter = ("statut_filtre", "source", "date_creation")
    search_fields = ("titre", "resume_structure", "url_origine")
    readonly_fields = ("date_creation",)