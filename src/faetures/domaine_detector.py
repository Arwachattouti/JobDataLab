import re

DOMAIN_KEYWORDS = {
    "IT": [
        "développeur", "developer", "python", "java", "javascript", "sql",
        "backend", "frontend", "fullstack", "devops", "cloud", "api",
        "data", "machine learning", "ai", "cyber", "sécurité", "kubernetes"
    ],
    "BTP / Construction": [
        "maçon", "menuisier", "électricien", "plombier", "chantier",
        "bâtiment", "btp", "gros œuvre", "second œuvre", "charpentier"
    ],
    "Industrie": [
        "production", "usine", "maintenance", "industrie", "automatisme",
        "technicien", "opérateur", "qualité", "lean", "process"
    ],
    "Finance / Comptabilité": [
        "finance", "comptable", "comptabilité", "audit", "contrôle de gestion",
        "trésorerie", "banque", "fiscal", "paie"
    ],
    "Marketing / Communication": [
        "marketing", "communication", "seo", "sem", "content",
        "réseaux sociaux", "community manager", "branding"
    ],
    "RH": [
        "ressources humaines", "rh", "recrutement", "talent",
        "paie", "formation", "sourcing"
    ],
    "Santé": [
        "infirmier", "médecin", "santé", "soignant", "pharmacie",
        "hôpital", "clinique"
    ],
    "Logistique": [
        "logistique", "supply chain", "entrepôt", "transport",
        "magasinier", "cariste"
    ]
}


def detect_domain(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        return "Autre"

    text = text.lower()

    scores = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", text):
                score += 1
        if score > 0:
            scores[domain] = score

    if not scores:
        return "Autre"

    # Domaine avec le plus de mots-clés détectés
    return max(scores, key=scores.get)
