from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
import feedparser
from django.utils import timezone as dj_timezone
from veille.models import Fiche, Source

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    YouTubeTranscriptApi = None


def extraire_video_id(url: str) -> str | None:
    if not url:
        return None
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        vid = parsed.path.strip("/")
        return vid or None
    if "youtube.com" in host:
        if parsed.path.startswith("/shorts/"):
            return parsed.path.split("/shorts/")[1].split("/")[0] or None
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
    return None


def recuperer_transcription_youtube(video_id: str) -> str:
    if not video_id or YouTubeTranscriptApi is None:
        return ""
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id, languages=["fr", "en"])
        morceaux = [item.text.strip() for item in transcript if getattr(item, "text", "").strip()]
        return " ".join(morceaux)
    except Exception:
        return ""


def convertir_date_entree(entry) -> datetime:
    struct = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if struct:
        return datetime(*struct[:6], tzinfo=timezone.utc)
    return dj_timezone.now()


def executer_collecte(jours: int = 7, limite: int = 0) -> dict:
    """Collecte les sources actives et retourne un résumé chiffré."""
    seuil = dj_timezone.now() - timedelta(days=jours)
    sources = Source.objects.filter(actif=True)

    stats = {"sources": sources.count(), "crees": 0, "doublons": 0}
    if not sources.exists():
        return stats

    for source in sources:
        flux = feedparser.parse(source.url_flux)
        entries = list(getattr(flux, "entries", []))
        entries_fenetre = [e for e in entries if convertir_date_entree(e) >= seuil]
        if limite > 0:
            entries_fenetre = entries_fenetre[:limite]

        for entry in entries_fenetre:
            url_origine = (getattr(entry, "link", "") or "").strip()
            if not url_origine:
                continue

            if Fiche.objects.filter(url_origine=url_origine).exists():
                stats["doublons"] += 1
                continue

            titre = (getattr(entry, "title", "") or "Sans titre").strip()
            date_pub = convertir_date_entree(entry)
            description = (getattr(entry, "summary", "") or "").strip()

            video_id = extraire_video_id(url_origine)
            texte_brut = recuperer_transcription_youtube(video_id) or description

            Fiche.objects.create(
                source=source,
                titre=titre,
                url_origine=url_origine,
                date_publication=date_pub,
                resume_structure=texte_brut[:15000],
                statut_filtre="brut",
            )
            stats["crees"] += 1
            return stats

def collecter_entrees_source(source: Source, jours: int = 7, limite: int = 0) -> list[dict]:
    """Retourne les entrées récentes d'une source sans créer de Fiche."""
    seuil = dj_timezone.now() - timedelta(days=jours)
    flux = feedparser.parse(source.url_flux)
    entries = list(getattr(flux, "entries", []))
    entries_fenetre = [e for e in entries if convertir_date_entree(e) >= seuil]
    if limite > 0:
        entries_fenetre = entries_fenetre[:limite]

    resultats = []
    for entry in entries_fenetre:
        url_origine = (getattr(entry, "link", "") or "").strip()
        if not url_origine:
            continue

        titre = (getattr(entry, "title", "") or "Sans titre").strip()
        date_pub = convertir_date_entree(entry)
        description = (getattr(entry, "summary", "") or "").strip()

        video_id = extraire_video_id(url_origine)
        texte_brut = recuperer_transcription_youtube(video_id) or description

        resultats.append(
            {
                "titre": titre,
                "url_origine": url_origine,
                "date_publication": date_pub,
                "texte_brut": texte_brut,
            }
        )

    return resultats
    