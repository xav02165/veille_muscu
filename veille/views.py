from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import Fiche, Source
from .services.collecte import executer_collecte
from .services.resume import resumer_et_filtrer

def tableau_de_bord(request):
    statut = request.GET.get("statut", "retenu").strip()
    source_id = request.GET.get("source", "").strip()
    recherche = request.GET.get("q", "").strip()

    fiches = Fiche.objects.select_related("source").order_by("-date_publication")

    # Filtre par statut (par défaut on masque les fiches ignorées)
    if statut in ("retenu", "ignore", "brut"):
        fiches = fiches.filter(statut_filtre=statut)

    # Filtre par source
    if source_id.isdigit():
        fiches = fiches.filter(source_id=int(source_id))

    # Recherche texte sur le titre ou le résumé
    if recherche:
        fiches = fiches.filter(
            Q(titre__icontains=recherche) | Q(resume_structure__icontains=recherche)
        )

    sources = Source.objects.all().order_by("nom")

    context = {
        "fiches": fiches,
        "sources": sources,
        "statut_actif": statut,
        "source_active": source_id,
        "recherche": recherche,
        "nb_retenues": Fiche.objects.filter(statut_filtre="retenu").count(),
        "nb_ignorees": Fiche.objects.filter(statut_filtre="ignore").count(),
    }
    return render(request, "veille/tableau_de_bord.html", context)

@require_POST
def lancer_veille(request):
    jours_raw = request.POST.get("jours", "7")
    jours = int(jours_raw) if jours_raw in ("1", "3", "7", "30") else 7

    stats_collecte = executer_collecte(jours=jours, limite=10)

    # Ne résume que les fiches brutes (évite de re-consommer du quota Gemini en boucle)
    fiches_brutes = list(Fiche.objects.filter(statut_filtre="brut").order_by("-date_publication")[:10])
    retenues = 0
    ignorees = 0

    for fiche in fiches_brutes:
        resultat = resumer_et_filtrer(fiche.titre, fiche.resume_structure)
        fiche.statut_filtre = resultat["statut_filtre"]
        fiche.resume_structure = resultat["resume_structure"]
        fiche.save(update_fields=["statut_filtre", "resume_structure"])
        if fiche.statut_filtre == "retenu":
            retenues += 1
        elif fiche.statut_filtre == "ignore":
            ignorees += 1

    messages.success(
        request,
        (
            f"Collecte ({jours}j) : {stats_collecte['crees']} nouvelle(s), "
            f"{stats_collecte['doublons']} doublon(s). "
            f"IA : {len(fiches_brutes)} traitée(s) ({retenues} retenue(s), {ignorees} ignorée(s))."
        ),
    )
    


@require_POST
def resumer_fiche(request, pk):
    fiche = get_object_or_404(Fiche, pk=pk)

    resultat = resumer_et_filtrer(fiche.titre, fiche.resume_structure)
    fiche.statut_filtre = resultat["statut_filtre"]
    fiche.resume_structure = resultat["resume_structure"]
    fiche.save(update_fields=["statut_filtre", "resume_structure"])

    messages.success(
        request,
        f"Fiche mise à jour ({fiche.statut_filtre}) : {fiche.titre}",
    )
    return redirect("veille:tableau_de_bord")    