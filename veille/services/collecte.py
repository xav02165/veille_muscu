from datetime import datetime, timedelta, timezone
import re
from urllib.parse import parse_qs, urlparse

import feedparser
from youtube_transcript_api import YouTubeTranscriptApi


def _extraire_video_id(url: str) -> str | None:
    """Extrait l'identifiant d'une vidéo YouTube depuis son URL."""
    parsed = urlparse(url)
    if "youtube.com" in parsed.netloc:
        qs = parse_qs(parsed.query)
        if "v" in qs:
            return qs["v"][0]
        match = re.search(r"/(?:shorts|embed)/([^/?]+)", parsed.path)
        if match:
            return match.group(1)
    if "youtu.be" in parsed.netloc:
        return parsed.path.lstrip("/") or None
    return None


def _parser_date_entree(entry) -> datetime | None:
    """Convertit la date d'un flux RSS en datetime UTC."""
    struct_time = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if not struct_time:
        return None
    return datetime(*struct_time[:6], tzinfo=timezone.utc)


def recuperer_transcription_youtube(url: str) -> str:
    """Récupère les sous-titres d'une vidéo YouTube (FR puis EN en repli)."""
    video_id = _extraire_video_id(url)
    if not video_id:
        return ""
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id, languages=["fr", "en"])
        morceaux = [segment.text.strip() for segment in transcript if segment.text.strip()]
        return " ".join(morceaux)
    except Exception:
        return ""


def collecter_entrees_source(source, jours: int = 7) -> list[dict]:
    """
    Lit le flux RSS d'une Source, filtre selon la fenêtre temporelle
    et prépare les éléments bruts (sans appel LLM).
    """
    limite_date = datetime.now(timezone.utc) - timedelta(days=jours)
    flux = feedparser.parse(source.url_flux)
    resultats = []

    for entry in flux.entries:
        url_origine = getattr(entry, "link", "").strip()
        titre = getattr(entry, "title", "").strip() or "Sans titre"
        if not url_origine:
            continue

        date_pub = _parser_date_entree(entry)
        if date_pub and date_pub < limite_date:
            continue

        resume_flux = getattr(entry, "summary", "").strip()
        texte_brut = resume_flux

        if source.type_source == "youtube_rss":
            transcription = recuperer_transcription_youtube(url_origine)
            if transcription:
                texte_brut = transcription
            elif resume_flux:
                texte_brut = f"[Transcription indisponible - description]\n{resume_flux}"

        resultats.append(
            {
                "source": source,
                "titre": titre,
                "url_origine": url_origine,
                "date_publication": date_pub,
                "texte_brut": texte_brut,
            }
        )

    return resultats
