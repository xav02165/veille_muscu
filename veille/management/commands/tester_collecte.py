from django.core.management.base import BaseCommand
from veille.models import Fiche, Source
from veille.services.collecte import collecter_entrees_source


class Command(BaseCommand):
    help = "Teste la collecte RSS/YouTube et l'anti-doublon sans appel IA."

    def add_arguments(self, parser):
        parser.add_argument("--jours", type=int, default=7, choices=[1, 3, 7, 30])

    def handle(self, *args, **options):
        jours = options["jours"]
        sources = Source.objects.filter(actif=True)
        total_ajoutes = 0
        total_doublons = 0

        for source in sources:
            entrees = collecter_entrees_source(source, jours=jours)
            self.stdout.write(f"[{source.nom}] {len(entrees)} élément(s) dans la fenêtre {jours}j.")

            for item in entrees:
                if Fiche.objects.filter(url_origine=item["url_origine"]).exists():
                    total_doublons += 1
                    continue

                extrait = item["texte_brut"][:1500]
                Fiche.objects.create(
                    source=source,
                    titre=item["titre"][:300],
                    url_origine=item["url_origine"][:500],
                    date_publication=item["date_publication"],
                    resume_structure=extrait,
                    statut_filtre="retenu",
                )
                total_ajoutes += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Terminé : {total_ajoutes} fiche(s) brute(s) créée(s), {total_doublons} doublon(s) ignoré(s)."
            )
        )

        