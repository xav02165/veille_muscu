from django.db import models


class Source(models.Model):
    """Représente un flux RSS (PubMed, blog) ou une chaîne YouTube à surveiller."""

    TYPE_CHOICES = [
        ("rss_pubmed", "Flux RSS PubMed / NCBI"),
        ("rss_blog", "Flux RSS Blog"),
        ("youtube_rss", "Flux RSS Chaîne YouTube"),
    ]

    nom = models.CharField(max_length=150, help_text="Ex: PubMed Hypertrophie")
    type_source = models.CharField(max_length=20, choices=TYPE_CHOICES)
    url_flux = models.URLField(
        unique=True,
        help_text="URL exacte du flux RSS (XML).",
    )
    actif = models.BooleanField(
        default=True,
        help_text="Décocher pour mettre la source en pause sans la supprimer.",
    )
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "Source"
        verbose_name_plural = "Sources"

    def __str__(self):
        etat = "Active" if self.actif else "En pause"
        return f"{self.nom} ({self.get_type_source_display()} - {etat})"


class Fiche(models.Model):
    """Stocke la fiche résumée générée à partir d'un article ou d'une vidéo."""

    STATUT_CHOICES = [
        ("retenu", "Retenu (entraînement)"),
        ("ignore", "Ignoré (hors sujet / diététique)"),
    ]

    source = models.ForeignKey(
        Source,
        on_delete=models.CASCADE,
        related_name="fiches",
    )
    titre = models.CharField(max_length=300)
    # Verrou anti-doublons : impossible d'enregistrer deux fois la même URL
    url_origine = models.URLField(unique=True, max_length=500)
    date_publication = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date de publication de l'article ou de la vidéo d'origine.",
    )
    # Date du jour de création de la fiche dans ton appli
    date_creation = models.DateTimeField(auto_now_add=True)
    resume_structure = models.TextField(
        blank=True,
        help_text="Fiche détaillée (objectif, protocole, résultats, application).",
    )
    statut_filtre = models.CharField(
        max_length=10,
        choices=STATUT_CHOICES,
        default="retenu",
    )

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "Fiche"
        verbose_name_plural = "Fiches"

    def __str__(self):
        return f"{self.titre} ({self.date_creation:%d/%m/%Y})"