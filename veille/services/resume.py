import json
import os
import urllib.error
import urllib.request
import time

SYSTEM_PROMPT = """Tu es un analyste technique spécialisé en musculation (hypertrophie, force, perte de gras par l'entraînement).
Règles strictes :
- Garde UNIQUEMENT les contenus centrés sur l'entraînement, la biomécanique, la programmation ou la récupération musculaire.
- Si le contenu porte principalement sur la diététique, les recettes, les compléments ou la nutrition sans angle entraînement concret, classe-le en "ignore".
- Réponds UNIQUEMENT en JSON valide avec les clés :
  {"statut_filtre": "retenu" | "ignore", "resume_structure": "..."}
- Dans "resume_structure", utilise ce format court :
  Objectif : ...
  Points clés : ...
  Application : ...
  Limites / nuances : ...
"""


def resumer_et_filtrer(titre: str, texte_brut: str) -> dict:
    """
    Appelle l'API Gemini (si GEMINI_API_KEY est définie) pour filtrer et résumer.
    Retourne un repli explicite si aucune clé n'est configurée ou en cas d'erreur réseau.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    extrait = (texte_brut or "").strip()[:6000]

    if not api_key:
        return {
            "statut_filtre": "retenu",
            "resume_structure": (
                "Objectif : Résumé IA non exécuté (GEMINI_API_KEY absente).\n"
                f"Points clés : {extrait[:600]}\n"
                "Application : À vérifier manuellement.\n"
                "Limites / nuances : Mode repli local."
            ),
        }

    url = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-3.5-flash-lite:generateContent?key={api_key}"
)
    
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {
                "parts": [
                    {
                        "text": f"Titre : {titre}\n\nContenu :\n{extrait}",
                    }
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json"},
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        texte_reponse = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(texte_reponse)
        statut = parsed.get("statut_filtre", "retenu")
        if statut not in ("retenu", "ignore"):
            statut = "retenu"
        resume = parsed.get("resume_structure", "").strip() or extrait[:1000]
        return {"statut_filtre": statut, "resume_structure": resume}

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        return {
            "statut_filtre": "retenu",
            "resume_structure": (
                f"Objectif : Erreur HTTP {exc.code}.\n"
                f"Points clés : {detail[:800]}\n"
                "Application : Vérifier payload / modèle / clé.\n"
                "Limites / nuances : Repli diagnostic."
            ),
        }
    
def appeler_gemini_avec_retry(payload_bytes: bytes, url: str, timeout: int = 30, tentatives: int = 3):
    dernier_exc = None
    for essai in range(tentatives):
        try:
            req = urllib.request.Request(
                url,
                data=payload_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            dernier_exc = exc
            if exc.code in (429, 503) and essai < tentatives - 1:
                time.sleep(2 ** (essai + 1))  # 2s, 4s
                continue
            raise
    raise dernier_exc