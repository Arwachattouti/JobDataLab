"""
Module de clustering professionnel multi-domaines
Version SBERT + HDBSCAN – PFE ready
Compatible ETL multi-domaines (IT & non-IT)
"""

from pathlib import Path
from typing import Optional, List, Tuple
from datetime import datetime
import logging

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
import hdbscan
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score

# ---------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =====================================================================
# CLUSTERING
# =====================================================================
class HelloworkJobClustering:

    def __init__(self, random_state: int = 42, data_dir: str = "data"):
        self.random_state = random_state
        self.data_dir = Path(data_dir)
        self.scaler = StandardScaler()

        # Initialisation du modèle Sentence-BERT
        # Modèle léger et performant pour le français/anglais
        logger.info("🤖 Chargement du modèle Sentence-BERT...")
        self.sbert_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("✅ Modèle SBERT chargé")

    # -----------------------------------------------------------------
    # LOAD DATA
    # -----------------------------------------------------------------
    def load_processed_data(self) -> Optional[pd.DataFrame]:
        files = sorted(
            self.data_dir.glob("processed/offres_traitees*.csv"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        if not files:
            logger.error("❌ Aucun fichier ETL trouvé")
            return None

        df = pd.read_csv(files[0], sep=";", encoding="utf-8", low_memory=False)
        logger.info(f"📥 Données chargées : {len(df)} offres")
        return df

    # -----------------------------------------------------------------
    # FONCTION D'ENCODAGE SENTENCE-BERT
    # -----------------------------------------------------------------
    def encode_texts_sbert(self, texts: List[str]) -> np.ndarray:
        """
        Encode une liste de textes en embeddings avec Sentence-BERT.
        
        Args:
            texts: Liste de textes à encoder
            
        Returns:
            Matrice numpy d'embeddings normalisés (pour distance cosine)
        """
        logger.info(f"Encodage de {len(texts)} textes avec SBERT...")
        
        # Encodage par batch pour optimisation mémoire
        embeddings = self.sbert_model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True  # Normalisation pour distance cosine
        )
        
        logger.info(f"✅ Embeddings générés: shape={embeddings.shape}")
        return embeddings

    # -----------------------------------------------------------------
    # PIPELINE GLOBAL
    # -----------------------------------------------------------------
    def run_pipeline(self) -> Optional[pd.DataFrame]:
        logger.info("🚀 DÉMARRAGE CLUSTERING MULTI-DOMAINES (SBERT + HDBSCAN)")

        df = self.load_processed_data()
        if df is None or df.empty:
            return None

        # Sécurisation colonnes texte
        for col in ["titre", "description", "full_text", "domaine_metier"]:
            if col not in df.columns:
                df[col] = ""
            df[col] = df[col].fillna("").astype(str)

        # Sécurisation colonnes numériques
        df["salaire_moyen"] = pd.to_numeric(
            df.get("salaire_moyen"), errors="coerce"
        )

        df["annees_experience_min"] = pd.to_numeric(
            df.get("annees_experience_min"), errors="coerce"
        )

        frames = []

        for domaine in df["domaine_metier"].fillna("Autre").unique():
            df_dom = df[df["domaine_metier"] == domaine].copy()

            if len(df_dom) < 10:  # HDBSCAN nécessite plus de points
                df_dom["cluster"] = -1  # Points bruités
                df_dom["cluster_probability"] = 0.0
                frames.append(df_dom)
                continue

            logger.info(f"🔍 Clustering domaine : {domaine} ({len(df_dom)})")
            df_dom = self._cluster_one_domain(df_dom)
            frames.append(df_dom)

        df_final = pd.concat(frames, ignore_index=True)
        self._save_results(df_final)
        self._print_cluster_stats(df_final)

        logger.info("✅ CLUSTERING TERMINÉ")
        return df_final

    # -----------------------------------------------------------------
    # CLUSTERING PAR DOMAINE
    # -----------------------------------------------------------------
    def _cluster_one_domain(self, df: pd.DataFrame) -> pd.DataFrame:

        # Préparation des textes (priorité au full_text, sinon titre)
        texts = np.where(
            df["full_text"].str.strip() != "",
            df["full_text"],
            df["titre"]
        ).astype(str).tolist()

        # Encodage avec SBERT 
        X_text = self.encode_texts_sbert(texts)

        # Features numériques (optionnelles)
        X_num = self._numeric_features(df)

        # Combinaison features textuelles + numériques
        if X_num is not None:
            X = np.hstack([X_text, X_num])
            # Scaling uniquement pour les features combinées
            X = self.scaler.fit_transform(X)
        else:
            # Les embeddings SBERT sont déjà normalisés
            X = X_text

        # Clustering avec HDBSCAN 
        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=5,        # Taille minimale d'un cluster (ajustable)
            min_samples=3,              # Points nécessaires pour former un "core point"
            metric='euclidean',         # Euclidean sur embeddings normalisés = cosine
            cluster_selection_method='eom',  # Excess of Mass (stable)
            prediction_data=True        # Permet de prédire de nouveaux points
        )

        labels = clusterer.fit_predict(X)
        df["cluster"] = labels
        
        # Ajout des probabilités d'appartenance (spécifique HDBSCAN)
        df["cluster_probability"] = clusterer.probabilities_

        # Métriques (uniquement si au moins 2 clusters formés)
        unique_labels = set(labels)
        if len(unique_labels) > 1 and -1 not in unique_labels or len(unique_labels) > 2:
            # Filtrer les points bruités pour les métriques
            mask = labels != -1
            if mask.sum() > 1:
                sil = silhouette_score(X[mask], labels[mask])
                db = davies_bouldin_score(X[mask], labels[mask])
                n_clusters = len(set(labels[mask]))
                n_noise = (labels == -1).sum()
                
                logger.info(
                    f"📊 {n_clusters} clusters | "
                    f"{n_noise} points bruités | "
                    f"silhouette={sil:.3f} | DB={db:.3f}"
                )
            else:
                logger.warning("⚠️ Pas assez de points pour calculer les métriques")
        else:
            logger.warning("⚠️ Clustering non effectué (tous les points bruités ou 1 cluster)")

        return df

    # -----------------------------------------------------------------
    # FEATURES NUMÉRIQUES 
    # -----------------------------------------------------------------
    def _numeric_features(self, df: pd.DataFrame) -> Optional[np.ndarray]:
        features = []

        if df["salaire_moyen"].notna().sum() > 0:
            sal = df["salaire_moyen"].fillna(df["salaire_moyen"].median())
            sal = (sal - sal.min()) / (sal.max() - sal.min() + 1e-6)
            features.append(sal.values.reshape(-1, 1))

        if df["annees_experience_min"].notna().sum() > 0:
            exp = df["annees_experience_min"].fillna(0)
            exp = exp / (exp.max() + 1e-6)
            features.append(exp.values.reshape(-1, 1))

        if "mode_travail" in df.columns:
            work_mode_map = {
                "Télétravail": 1.0,
                "Télétravail possible": 0.75,
                "Hybride": 0.5,
                "Sur site": 0.0,
                "Non spécifié": 0.25
            }
            work_mode = df["mode_travail"].map(work_mode_map).fillna(0.25)
            features.append(work_mode.values.reshape(-1, 1))

        if features:
            return np.hstack(features)

        return None

    # -----------------------------------------------------------------
    # STATISTIQUES DES CLUSTERS
    # -----------------------------------------------------------------
    def _print_cluster_stats(self, df: pd.DataFrame):
        """Affiche des statistiques sur les clusters formés"""
        logger.info("\n" + "="*60)
        logger.info("📊 STATISTIQUES GLOBALES DES CLUSTERS")
        logger.info("="*60)
        
        for domaine in df["domaine_metier"].unique():
            df_dom = df[df["domaine_metier"] == domaine]
            clusters = df_dom["cluster"].value_counts().sort_index()
            n_noise = (df_dom["cluster"] == -1).sum()
            n_clustered = len(df_dom) - n_noise
            
            logger.info(f"\n🏷️  Domaine: {domaine}")
            logger.info(f"   Total offres: {len(df_dom)}")
            logger.info(f"   Offres clusterisées: {n_clustered}")
            logger.info(f"   Points bruités: {n_noise} ({n_noise/len(df_dom)*100:.1f}%)")
            logger.info(f"   Nombre de clusters: {len(clusters[clusters.index != -1])}")

    # -----------------------------------------------------------------
    # SAVE
    # -----------------------------------------------------------------
    def _save_results(self, df: pd.DataFrame):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # CSV des résultats
        out = self.data_dir / "processed" / f"offres_clustered_hdbscan_{ts}.csv"
        df.to_csv(out, sep=";", index=False, encoding="utf-8")
        
        # Métadonnées du clustering
        metadata = {
            "date": ts,
            "model": "SBERT (all-MiniLM-L6-v2) + HDBSCAN",
            "total_offers": int(len(df)),  
            "n_clusters": int(len(df[df["cluster"] != -1]["cluster"].unique())), 
            "n_noise": int((df["cluster"] == -1).sum()), 
            "domains": df["domaine_metier"].unique().tolist()
        }
        
        import json
        meta_file = self.data_dir / "processed" / f"clustering_metadata_{ts}.json"
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        logger.info(f"💾 Résultat sauvegardé : {out}")
        logger.info(f"📋 Métadonnées : {meta_file}")

# =====================================================================
# MAIN
# =====================================================================
def main():
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    clusterer = HelloworkJobClustering(random_state=42)
    clusterer.run_pipeline()


if __name__ == "__main__":
    main()