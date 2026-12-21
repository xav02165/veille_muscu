from django.core.management.base import BaseCommand
from veille.models import Fiche
from veille.services.resume import resumer_et_filtrer


class Command(BaseCommand):
    help = "Teste le filtrage et le résumé IA sur un petit lot de fiches existantes."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=3)

    def handle(self, *args, **options):
        limite = options["limite"]
        fiches = Fiche.objects.order_by("-date_creation")[:limite]

        for fiche in fiches:
            resultat = resumer_et_filtrer(fiche.titre, fiche.resume_structure)
            fiche.statut_filtre = resultat["statut_filtre"]
            fiche.resume_structure = resultat["resume_structure"]
            fiche.save(update_fields=["statut_filtre", "resume_structure"])
            self.stdout.write(f"[{fiche.statut_filtre}] {fiche.titre}")