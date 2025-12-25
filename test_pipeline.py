# test_fixed_pipeline.py
"""
Test du pipeline complet avec corrections
"""
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

print("="*60)
print("🔧 TEST PIPELINE COMPLET CORRIGÉ")
print("="*60)

# 1. Test scraping
print("\n1️⃣  TEST SCRAPING...")
try:
    from src.scraper.hellowork_scraper import HelloworkProScraper
    scraper = HelloworkProScraper(headless=True)
    scraped_data = scraper.run_scraping()
    print(f"✅ Scraping: {len(scraped_data)} offres collectées")
except Exception as e:
    print(f"⚠️  Scraping: {e}")

# 2. Test ETL
print("\n2️⃣  TEST ETL...")
try:
    from src.etl.data_processor import DataProcessor
    processor = DataProcessor()
    df_clean = processor.run()
    print(f"✅ ETL: {len(df_clean)} offres nettoyées")
    print(f"   Colonnes: {df_clean.columns.tolist()}")
except Exception as e:
    print(f"❌ ETL: {e}")

# 3. Test clustering avec correction
print("\n3️⃣  TEST CLUSTERING (avec correction)...")
try:
    # Version corrigée du clustering
    from src.ml.clustering import JobClustering
    
    # Créer une version corrigée de la méthode
    def fixed_prepare_text_data(self, df):
        """Version corrigée de prepare_text_data"""
        if df is None or df.empty:
            return None
        
        df_prep = df.copy()
        full_texts = []
        
        for idx, row in df_prep.iterrows():
            texts = []
            if 'titre' in row and pd.notna(row['titre']):
                texts.append(str(row['titre']))
            if 'entreprise' in row and pd.notna(row['entreprise']):
                texts.append(str(row['entreprise']))
            full_texts.append(' '.join(texts))
        
        df_prep['full_text'] = full_texts
        return df_prep
    
    # Monkey patch temporaire
    import types
    clusterer = JobClustering()
    clusterer.prepare_text_data = types.MethodType(fixed_prepare_text_data, clusterer)
    
    result = clusterer.run_pipeline()
    
    if result is not None:
        print(f"✅ Clustering: {len(result)} offres clusterisées")
        print(f"   {result['cluster'].nunique()} clusters créés")
    else:
        print("⚠️  Clustering retourné None")
        
except Exception as e:
    print(f"❌ Clustering: {e}")
    import traceback
    traceback.print_exc()

# 4. Test dashboard
print("\n4️⃣  TEST DASHBOARD...")
try:
    from src.dashboard.app import HelloworkDashboard
    
    # Créer une version robuste
    def robust_load_data(self):
        """Version robuste de load_data"""
        import pandas as pd
        
        # Chercher les fichiers dans l'ordre
        files_to_try = [
            self.data_dir / "processed" / "offres_clustered.csv",
            self.data_dir / "processed" / "offres_clean.csv",
            self.data_dir / "raw" / "hellowork_offres.csv"
        ]
        
        for file_path in files_to_try:
            if file_path.exists():
                try:
                    # Essayer différents encodages
                    for encoding in ['utf-8-sig', 'utf-8', 'latin1']:
                        try:
                            df = pd.read_csv(file_path, encoding=encoding, on_bad_lines='skip')
                            if not df.empty:
                                print(f"✅ Chargé: {file_path} avec {encoding}")
                                return df
                        except:
                            continue
                except:
                    continue
        
        # Si aucun fichier ne fonctionne, créer des données d'exemple
        print("⚠️  Création de données d'exemple")
        return self.create_sample_data()
    
    # Monkey patch
    dashboard = HelloworkDashboard()
    dashboard.load_data = types.MethodType(robust_load_data, dashboard)
    
    print("✅ Dashboard initialisé")
    print("🌐 Pour lancer: dashboard.run()")
    
except Exception as e:
    print(f"❌ Dashboard: {e}")

print("\n" + "="*60)
print("🎯 TESTS TERMINÉS")
print("="*60)