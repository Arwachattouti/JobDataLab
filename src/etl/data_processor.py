"""
ETL Hellowork – Version améliorée avec validation et normalisation
Extraction multi-domaines (IT et non-IT)
Compatible scraping → ETL → clustering → dashboard
"""

import pandas as pd
import numpy as np
import re
from pathlib import Path
import logging
from datetime import datetime
import json
from typing import Dict, Any, Optional
import hashlib

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HelloworkDataProcessor:

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"
        self.reports_dir = self.data_dir / "reports"

        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        # Domaines métiers (global)
        self.domaines_metiers = {
            "IT / Data": [
                "développeur", "developer", "data", "python", "java",
                "sql", "cloud", "devops", "informatique", "programmeur",
                "ingénieur logiciel", "software", "backend", "frontend"
            ],
            "BTP / Construction": [
                "menuisier", "maçon", "bâtiment", "chantier",
                "charpentier", "électricien", "plombier", "construction"
            ],
            "Agroalimentaire": [
                "boulanger", "pâtissier", "agro", "alimentaire",
                "four", "bio", "production alimentaire", "cuisine"
            ],
            "Transport / Logistique": [
                "chauffeur", "transport", "logistique", "livraison", "entrepôt",
                "conducteur", "supply chain"
            ],
            "Commerce / Vente": [
                "vendeur", "vente", "commercial", "magasin", "client", "retail"
            ],
            "Santé": [
                "infirmier", "soignant", "hôpital", "clinique", "patient",
                "médical", "aide-soignant"
            ],
            "Finance / Comptabilité": [
                "comptable", "finance", "audit", "gestion", "fiscal",
                "banque", "assurance"
            ],
            "RH / Administratif": [
                "ressources humaines", "rh", "recrutement", "administratif",
                "assistant", "secrétaire"
            ]
        }

        # Technologies IT
        self.technologies_it = {
            "Python": ["python", "django", "flask", "fastapi", "pandas"],
            "Java": ["java", "spring", "hibernate"],
            "JavaScript": ["javascript", "node", "react", "angular", "vue"],
            "SQL": ["sql", "mysql", "postgresql", "oracle"],
            "Cloud": ["aws", "azure", "gcp", "cloud"],
            "DevOps": ["docker", "kubernetes", "jenkins", "terraform", "ci/cd"]
        }
        
        # Types de contrat normalisés
        self.contract_types = {
            "CDI": ["cdi", "contrat à durée indéterminée", "permanent"],
            "CDD": ["cdd", "contrat à durée déterminée", "temporaire"],
            "Stage": ["stage", "internship", "stagiaire"],
            "Alternance": ["alternance", "apprentissage", "apprenti"],
            "Freelance": ["freelance", "indépendant", "consultant", "mission"],
            "Interim": ["intérim", "interim", "temporaire"]
        }

    # ======================================================
    # 1. CHARGEMENT AVEC VALIDATION
    # ======================================================
    def load_latest_data(self) -> Optional[pd.DataFrame]:
        """Charge le fichier le plus récent avec validation basique"""
        csv_files = list(self.raw_dir.glob("hellowork_offres_*.csv"))
        if not csv_files:
            logger.warning("⚠️ Aucun fichier trouvé dans le dossier raw")
            return None
        
        csv_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        latest_file = csv_files[0]
        
        try:
            df = pd.read_csv(latest_file, sep=";", encoding="utf-8")
            logger.info(f"📥 Chargement de {latest_file.name} - {len(df)} lignes")
            
            # Validation basique : vérifier qu'il y a des colonnes
            if df.empty or len(df.columns) == 0:
                logger.error("❌ Fichier vide ou sans colonnes")
                return None
                
            return df
        except Exception as e:
            logger.error(f"❌ Erreur de chargement : {e}")
            return None

    # ======================================================
    # 2. SUPPRESSION DES DOUBLONS
    # ======================================================
    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Supprime les doublons basés sur URL + titre + entreprise"""
        df = df.copy()
        initial_count = len(df)
        
        # Créer un identifiant unique basé sur plusieurs champs
        def create_hash(row):
            """Crée un hash unique pour détecter les doublons"""
            key = f"{row.get('url', '')}_{row.get('titre', '')}_{row.get('entreprise', '')}".lower()
            return hashlib.md5(key.encode()).hexdigest()
        
        df['_hash'] = df.apply(create_hash, axis=1)
        df = df.drop_duplicates(subset=['_hash'], keep='first')
        df = df.drop(columns=['_hash'])
        
        removed = initial_count - len(df)
        if removed > 0:
            logger.info(f"🔄 Doublons supprimés : {removed}")
        
        return df

    # ======================================================
    # 3. NETTOYAGE DES NOMS DE COLONNES
    # ======================================================
    def clean_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalise les noms de colonnes de manière cohérente"""
        df = df.copy()
        df.columns = (
            df.columns.str.lower()
            .str.strip()
            .str.replace(" ", "_")
            .str.replace("-", "_")
            .str.replace(r"[^\w_]", "", regex=True)  # Retire caractères spéciaux
        )
        logger.info(f"🔤 Colonnes normalisées : {list(df.columns)}")
        return df

    # ======================================================
    # 4. NETTOYAGE AVANCÉ DU TEXTE
    # ======================================================
    def clean_text_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Nettoie les champs textuels (HTML, espaces, caractères spéciaux)"""
        df = df.copy()
        text_cols = ["titre", "entreprise", "lieu", "description"]
        
        def clean_html(text):
            """Retire les balises HTML et entités"""
            if pd.isna(text):
                return ""
            text = str(text)
            # Retire balises HTML
            text = re.sub(r'<[^>]+>', ' ', text)
            # Décode entités HTML courantes
            text = text.replace('&nbsp;', ' ').replace('&amp;', '&')
            text = text.replace('&lt;', '<').replace('&gt;', '>')
            text = text.replace('&quot;', '"').replace('&#39;', "'")
            return text
        
        for col in text_cols:
            if col in df.columns:
                df[col] = (
                    df[col]
                    .fillna("")
                    .astype(str)
                    .apply(clean_html)  # Nettoie HTML
                    .str.replace(r"\s+", " ", regex=True)  # Normalise espaces
                    .str.replace(r"[^\w\s\-€.,;:()]/", " ", regex=True)  # Retire caractères bizarres
                    .str.strip()
                )
                
                # Séparer description brute et nettoyée
                if col == "description":
                    df["description_brute"] = df[col]  # Conservation de l'original
        
        logger.info("🧹 Texte nettoyé (HTML, espaces, caractères spéciaux)")
        return df

    # ======================================================
    # 5. NORMALISATION DES DATES
    # ======================================================
    def normalize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalise les dates au format YYYY-MM-DD"""
        df = df.copy()
        date_cols = ["date_publication", "date_scraped", "date"]
        
        for col in date_cols:
            if col in df.columns:
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%Y-%m-%d')
                    logger.info(f"📅 Dates normalisées : {col}")
                except Exception as e:
                    logger.warning(f"⚠️ Impossible de normaliser {col} : {e}")
        
        return df

    # ======================================================
    # 6. NORMALISATION DU TYPE DE CONTRAT
    # ======================================================
    def normalize_contract_type(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalise le type de contrat avec valeurs standards"""
        df = df.copy()
        
        # Dictionnaire amélioré pour la détection
        contract_patterns = {
            "CDI": ["cdi", "contrat à durée indéterminée", "full_time", "permanent", "permanente", 
                    "emploi permanent", "contrat permanent", "titularisation", "FULL_TIME"],
            "CDD": ["cdd", "contrat à durée déterminée", "temporary", "contract", "fixed-term",
                    "contrat déterminé", "mission", "remplacement"],
            "Intérim": ["intérim", "interim", "temporary work", "travail temporaire", 
                        "mission intérim", "contrat intérimaire"],
            "Stage": ["stage", "internship", "stagiare", "alternance", "apprentissage", 
                    "apprenticeship", "contrat d'apprentissage"],
            "Freelance": ["freelance", "indépendant", "consultant", "prestation", 
                        "contractor", "portage", "auto-entrepreneur"],
            "Alternance": ["alternance", "apprentissage", "contrat pro", "contrat d'alternance"],
            "Non spécifié": ["non spécifié", "non precise", "à définir", "undefined"]
        }
        
        def detect_contract(text):
            """Détecte et normalise le type de contrat"""
            if pd.isna(text) or not str(text).strip():
                return "Non spécifié"
            
            text = str(text).lower().strip()
            
            # Cas spécifique FULL_TIME (majuscules)
            if text == "full_time":
                return "CDI"
            
            # Chercher dans les patterns
            for contract_type, keywords in contract_patterns.items():
                for kw in keywords:
                    if kw in text:
                        return contract_type
            
            # Détection intelligente par mots-clés
            text_words = text.split()
            
            # Si le texte contient "CDI" ou "CDD" clairement
            if "cdi" in text_words or any(x in text for x in ["contrat indéterminé", "emploi permanent"]):
                return "CDI"
            if "cdd" in text_words or any(x in text for x in ["contrat déterminé", "mission de"]):
                return "CDD"
            
            # Si c'est en anglais
            if text == "full time":
                return "CDI"
            elif text == "part time":
                return "CDD"
            elif text == "temporary":
                return "Intérim"
            elif text == "intern":
                return "Stage"
            
            return "CDI"  # Valeur par défaut
        
        # Applique sur plusieurs colonnes possibles avec priorité
        contract_cols = ["type_contrat_normalise", "contrat_type", "type_contrat", "contrat", "type"]
        
        for col in contract_cols:
            if col in df.columns:
                # Vérifier si la colonne a des données valides
                non_null = df[col].dropna()
                if len(non_null) > 0:
                    logger.info(f"📋 Type de contrat normalisé depuis : {col}")
                    df["type_contrat_normalise"] = df[col].apply(detect_contract)
                    break
        else:
            # Si aucune colonne n'existe, chercher dans le titre/description
            if "titre" in df.columns:
                logger.info("📋 Type de contrat détecté depuis le titre")
                df["type_contrat_normalise"] = df["titre"].apply(detect_contract)
            elif "description" in df.columns:
                logger.info("📋 Type de contrat détecté depuis la description")
                df["type_contrat_normalise"] = df["description"].apply(detect_contract)
            else:
                logger.warning("⚠️ Aucune colonne trouvée pour détecter le type de contrat")
                df["type_contrat_normalise"] = "Non spécifié"
        
        # Statistiques
        contract_stats = df["type_contrat_normalise"].value_counts()
        logger.info(f"📊 Distribution des contrats :")
        for contract, count in contract_stats.items():
            logger.info(f"   • {contract}: {count} offres ({count/len(df)*100:.1f}%)")
        
        return df

    # ======================================================
    # 6.5. NORMALISATION DU MODE DE TRAVAIL
    # ======================================================
    def normalize_work_mode(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalise le mode de travail (télétravail/hybride/sur site)"""
        df = df.copy()
        
        def detect_work_mode(row):
            """Détecte et normalise le mode de travail"""
            # Chercher d'abord dans la colonne dédiée si elle existe
            if "work_mode" in df.columns and pd.notna(row.get("work_mode")):
                mode = str(row["work_mode"]).lower()
                if "télétravail" in mode or "remote" in mode:
                    return "Télétravail"
                elif "hybride" in mode or "hybrid" in mode:
                    return "Hybride"
                elif "sur site" in mode or "présentiel" in mode:
                    return "Sur site"
            
            # Sinon, chercher dans le titre et la description
            text = f"{row.get('titre', '')} {row.get('description', '')} {row.get('lieu', '')}".lower()
            
            # Télétravail (priorité haute)
            if any(kw in text for kw in ["100% télétravail", "full remote", "télétravail complet"]):
                return "Télétravail"
            
            # Hybride (priorité moyenne)
            if any(kw in text for kw in ["hybride", "télétravail partiel", "2 jours télétravail", "flex office"]):
                return "Hybride"
            
            # Télétravail possible (moins strict)
            if any(kw in text for kw in ["télétravail", "remote", "travail à distance"]):
                return "Télétravail possible"
            
            # Sur site par défaut
            if any(kw in text for kw in ["sur site", "présentiel", "au bureau"]):
                return "Sur site"
            
            return "Non spécifié"
        
        df["mode_travail"] = df.apply(detect_work_mode, axis=1)
        logger.info("🏠 Mode de travail normalisé")
        return df
    
    # ======================================================
    # 7. TRAITEMENT DES SALAIRES (amélioré)
    # ======================================================
    def process_salaries(self, df: pd.DataFrame) -> pd.DataFrame:
        """Traite et normalise les informations salariales"""
        df = df.copy()

        for col in ["salaire_min", "salaire_max"]:
            if col not in df.columns:
                df[col] = np.nan

        df["salaire_min"] = pd.to_numeric(df["salaire_min"], errors="coerce")
        df["salaire_max"] = pd.to_numeric(df["salaire_max"], errors="coerce")

        # Calcul salaire moyen
        df["salaire_moyen"] = df[["salaire_min", "salaire_max"]].mean(axis=1)
        
        # Validation : supprimer les valeurs aberrantes (< 500 ou > 200000)
        df.loc[df["salaire_min"] < 500, "salaire_min"] = np.nan
        df.loc[df["salaire_max"] > 200000, "salaire_max"] = np.nan

        def format_range(row):
            """Formate la fourchette salariale de manière lisible"""
            if pd.notna(row["salaire_min"]) and pd.notna(row["salaire_max"]):
                return f"{int(row['salaire_min'])} - {int(row['salaire_max'])}€"
            if pd.notna(row["salaire_min"]):
                return f"À partir de {int(row['salaire_min'])}€"
            return "Non communiqué"

        df["fourchette_salaire"] = df.apply(format_range, axis=1)
        logger.info("💰 Salaires traités et validés")
        return df

    # ======================================================
    # 8. EXTRACTION LOCALISATION (améliorée)
    # ======================================================
    def extract_location_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extrait ville, pays et type de localisation"""
        df = df.copy()

        def detect_remote(text):
            """Détecte si l'offre est en remote/télétravail"""
            if pd.isna(text):
                return "Présentiel"
            text = str(text).lower()
            remote_keywords = ["remote", "télétravail", "teletravail", "distance", "home office"]
            if any(kw in text for kw in remote_keywords):
                return "Remote"
            return "Présentiel"

        def extract_city(text):
            """Extrait la ville depuis le champ lieu"""
            if pd.isna(text):
                return "Non spécifié"
            text = str(text).strip()
            # Prend le premier élément avant une virgule ou un tiret
            city = re.split(r'[,\-]', text)[0].strip()
            return city if city else "Non spécifié"

        if "lieu" in df.columns:
            df["type_localisation"] = df["lieu"].apply(detect_remote)
            df["ville"] = df["lieu"].apply(extract_city)
            df["pays"] = "France"  # Par défaut pour Hellowork
            logger.info("📍 Localisation extraite (ville/pays/type)")
        
        return df

    # ======================================================
    # 9. DOMAINE MÉTIER 
    # ======================================================
    def extract_domaines_metiers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Détecte automatiquement le domaine métier"""
        df = df.copy()

        def detect_domain(row):
            text = (
                f"{row.get('titre','')} "
                f"{row.get('description','')} "
                f"{row.get('entreprise','')}"
            ).lower()

            scores = {}

            for domain, keywords in self.domaines_metiers.items():
                score = 0
                for kw in keywords:
                    if re.search(rf"\b{re.escape(kw)}\b", text):
                        score += 1
                if score > 0:
                    scores[domain] = score

            if not scores:
                return "Autre"

            return max(scores, key=scores.get)

        df["domaine_metier"] = df.apply(detect_domain, axis=1)
        logger.info("🏢 Domaines métiers détectés")
        return df

    # ======================================================
    # 10. TECHNOLOGIES IT (inchangé)
    # ======================================================
    def extract_technologies_it(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extrait les technologies IT pour les offres IT"""
        df = df.copy()

        def detect_tech(row):
            if not row["domaine_metier"].startswith("IT"):
                return []

            text = f"{row['titre']} {row['description']}".lower()
            found = []

            for tech, keywords in self.technologies_it.items():
                if any(re.search(rf"\b{k}\b", text) for k in keywords):
                    found.append(tech)

            return found

        df["technologies"] = df.apply(detect_tech, axis=1)
        df["technologies_str"] = df["technologies"].apply(
            lambda x: ", ".join(x) if x else "Non spécifié"
        )
        logger.info("💻 Technologies IT extraites")
        return df

    # ======================================================
    # 11. COLONNE TEXT_FOR_NLP
    # ======================================================
    def create_nlp_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crée une colonne optimisée pour le NLP (clustering)"""
        df = df.copy()
        
        def build_nlp_text(row):
            """Combine titre + description + compétences en un seul texte"""
            parts = []
            
            if pd.notna(row.get('titre')):
                parts.append(str(row['titre']))
            
            if pd.notna(row.get('description')):
                # Limite la description à 500 premiers caractères pour éviter le bruit
                desc = str(row['description'])[:500]
                parts.append(desc)
            
            if pd.notna(row.get('technologies_str')):
                parts.append(str(row['technologies_str']))
            
            if pd.notna(row.get('domaine_metier')):
                parts.append(str(row['domaine_metier']))
            
            return " ".join(parts).strip()
        
        df["text_for_nlp"] = df.apply(build_nlp_text, axis=1)
        logger.info("🤖 Colonne text_for_nlp créée pour le clustering")
        return df

    # ======================================================
    # 12. MÉTADONNÉES
    # ======================================================
    def add_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ajoute les métadonnées de traitement"""
        df = df.copy()
        df["date_traitement"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info("📊 Métadonnées ajoutées")
        return df

    # ======================================================
    # 13. VALIDATION FINALE
    # ======================================================
    def validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Valide l'intégrité des données avant sauvegarde"""
        df = df.copy()
        
        # Colonnes obligatoires
        required_cols = ["titre", "description", "domaine_metier"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            logger.error(f"❌ Colonnes manquantes : {missing_cols}")
            raise ValueError(f"Colonnes obligatoires manquantes : {missing_cols}")
        
        # Supprimer les lignes sans titre ni description
        initial = len(df)
        df = df[df["titre"].str.len() > 0]
        df = df[df["description"].str.len() > 10]  # Au moins 10 caractères
        removed = initial - len(df)
        
        if removed > 0:
            logger.warning(f"⚠️ {removed} offres invalides supprimées")
        
        logger.info("✅ Validation des données réussie")
        return df

    # ======================================================
    # 14. RAPPORT DE PIPELINE
    # ======================================================
    def generate_report(self, initial_count: int, final_count: int, df: pd.DataFrame):
        """Génère un rapport simple du traitement"""
        report = {
            "date_execution": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "offres_initiales": initial_count,
            "offres_finales": final_count,
            "offres_supprimees": initial_count - final_count,
            "domaines": df["domaine_metier"].value_counts().to_dict(),
            "localisation": df["type_localisation"].value_counts().to_dict(),
            "mode_travail": df["mode_travail"].value_counts().to_dict() 
        }
        
        report_file = self.reports_dir / f"etl_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📋 Rapport généré : {report_file}")
        logger.info(f"📊 Résumé : {initial_count} → {final_count} offres ({initial_count - final_count} supprimées)")

    # ======================================================
    # 15. PIPELINE GLOBAL (amélioré)
    # ======================================================
    def run_pipeline(self) -> Optional[pd.DataFrame]:
        """Exécute le pipeline ETL complet avec logs"""
        logger.info("🚀 Démarrage du pipeline ETL")
        
        # 1. Chargement
        df = self.load_latest_data()
        if df is None or df.empty:
            logger.error("❌ Aucune donnée à traiter")
            return None
        
        initial_count = len(df)
        
        # 2. Transformation
        df = self.clean_column_names(df)
        df = self.remove_duplicates(df)  # Nouveau
        df = self.clean_text_fields(df)
        df = self.normalize_dates(df)  # Nouveau
        df = self.normalize_contract_type(df)  # Nouveau
        df = self.normalize_work_mode(df)  # Nouveau
        df = self.process_salaries(df)
        df = self.extract_location_info(df)
        df = self.extract_domaines_metiers(df)
        df = self.extract_technologies_it(df)
        df = self.create_nlp_text(df)  # Nouveau
        df = self.add_metadata(df)
        df = self.validate_data(df)  # Nouveau

        final_count = len(df)

        # 3. Sauvegarde
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = self.processed_dir / f"offres_traitees_{timestamp}.csv"
        df.to_csv(output, sep=";", index=False, encoding="utf-8")

        # 4. Génération du rapport
        self.generate_report(initial_count, final_count, df)

        logger.info(f"✅ ETL terminé – fichier généré : {output}")
        return df


def main():
    processor = HelloworkDataProcessor()
    processor.run_pipeline()


if __name__ == "__main__":
    main()