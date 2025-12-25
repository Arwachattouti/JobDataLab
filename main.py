"""
Point d'entrée principal du projet Hellowork BI
Pipeline complet : Scraping → ETL → Clustering → Dashboard
"""
import sys
import os
import time
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(stream=sys.stdout)  # Utiliser stdout avec UTF-8
    ]
)
# Créer les répertoires AVANT la configuration du logging
def setup_directories():
    """Crée tous les répertoires nécessaires avant de commencer"""
    directories = [
        Path("data/raw"),
        Path("data/processed"), 
        Path("data/models"),
        Path("data/reports"),
        Path("data/reports/visualizations"),
        Path("logs"),
        Path("config")
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"📁 Répertoire créé/vérifié: {directory}")

# Créer les répertoires immédiatement
setup_directories()

# Configuration du logging MAINTENANT que les répertoires existent
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/pipeline.log'),
        logging.StreamHandler(sys.stdout)
    ],
        encoding='utf-8' 
)
logger = logging.getLogger(__name__)

class HelloworkPipeline:
    """Gestionnaire du pipeline complet Hellowork"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.data_dir = Path("data")
        self.logs_dir = Path("logs")
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Vérifier que les répertoires existent
        self.verify_directories()
        
        # Statistiques d'exécution
        self.execution_stats: Dict = {
            'start_time': None,
            'end_time': None,
            'duration': None,
            'steps_completed': 0,
            'steps_failed': 0,
            'total_offers': 0,
            'details': {}
        }
    
    def verify_directories(self):
        """Vérifie que tous les répertoires nécessaires existent"""
        required_dirs = [
            self.data_dir,
            self.data_dir / "raw",
            self.data_dir / "processed", 
            self.data_dir / "models",
            self.data_dir / "reports",
            self.data_dir / "reports/visualizations",
            self.logs_dir,
            self.config_dir
        ]
        
        missing_dirs = []
        for directory in required_dirs:
            if not directory.exists():
                missing_dirs.append(str(directory))
                directory.mkdir(parents=True, exist_ok=True)
                logger.info(f"📁 Répertoire créé: {directory}")
        
        if missing_dirs:
            logger.warning(f"⚠️  Répertoires créés: {', '.join(missing_dirs)}")
    
    def load_config(self):
        from src.scraper.config import ScraperConfig
        return ScraperConfig.from_json(
            self.config_dir / "scraper_config.json"
        )

    
    def check_module_dependencies(self, module_name: str) -> bool:
        """Vérifie si un module peut être importé"""
        try:
            if module_name == "scraper":
                import selenium
                import webdriver_manager
                return True
            elif module_name == "dashboard":
                import dash
                import plotly
                return True
            elif module_name == "ml":
                import sklearn
                import numpy
                return True
            elif module_name == "etl":
                import pandas
                return True
        except ImportError as e:
            logger.error(f"❌ Module manquant pour {module_name}: {e}")
            return False
        return True
    
    def run_scraping(self, scraper_config) -> Tuple[bool, int]:
        from src.scraper.hellowork_scraper import HelloworkProScraper

        logger.info(
            f"🔍 Recherche: {scraper_config.keywords} à {scraper_config.locations}"
        )

        scraper = HelloworkProScraper(scraper_config)
        df = scraper.run()

        if df is not None and not df.empty:
            n = len(df)
            self.execution_stats['total_offers'] = n
            self.save_step_metadata("scraping", {
                "offers_collected": n,
                "timestamp": self.timestamp
            })
            return True, n
        else:
            logger.warning("⚠️ Scraping terminé mais aucune offre trouvée")
            return False, 0


    
    def create_example_data(self) -> Tuple[bool, int]:
        """Crée des données d'exemple en cas d'échec du scraping"""
        try:
            import pandas as pd
            import numpy as np
            
            logger.info("🎨 Création de données d'exemple...")
            
            np.random.seed(42)
            n_offers = 50
            
            # Données réalistes
            data = {
                'titre': [f'Développeur Java Spring Boot {i+1}' for i in range(n_offers)],
                'entreprise': np.random.choice(['Capgemini', 'Accenture', 'Sopra Steria', 'Atos', 'IBM'], n_offers),
                'lieu': np.random.choice(['Paris', 'Lyon', 'Marseille', 'Toulouse', 'Remote'], n_offers),
                'description': ['Poste de développement Java avec Spring Boot'] * n_offers,
                'salaire': np.random.normal(50000, 10000, n_offers).clip(35000, 70000),
                'contrat_type': np.random.choice(['CDI', 'CDD'], n_offers, p=[0.8, 0.2]),
                'competences': ['Java, Spring, SQL'] * n_offers,
                'date_scraping': pd.Timestamp.now().strftime('%Y-%m-%d')
            }
            
            df = pd.DataFrame(data)
            
            # Sauvegarder les données
            output_file = self.data_dir / "raw" / f"hellowork_offres_example_{self.timestamp}.csv"
            df.to_csv(output_file, index=False, encoding='utf-8', sep=';')
            logger.info(f"✅ Données d'exemple créées: {output_file}")
            
            self.execution_stats['total_offers'] = n_offers
            return True, n_offers
            
        except Exception as e:
            logger.error(f"❌ Échec création données exemple: {e}")
            return False, 0
    
    def run_etl(self) -> Tuple[bool, Optional[int]]:
        """Exécute le pipeline ETL"""
        logger.info("🔄 DÉMARRAGE DU PIPELINE ETL")
        
        # Vérifier les dépendances
        if not self.check_module_dependencies("etl"):
            logger.error("❌ Dépendances manquantes pour l'ETL")
            return False, 0
        
        try:
            # Essayer d'importer le processeur ETL
            try:
                from src.etl.data_processor import HelloworkDataProcessor
            except ImportError as e:
                logger.error(f"❌ Impossible d'importer l'ETL: {e}")
                return False, 0
            
            # Exécuter l'ETL
            processor = HelloworkDataProcessor()
            df_processed = processor.run_pipeline()
            
            if df_processed is not None and not df_processed.empty:
                num_offers = len(df_processed)
                logger.info(f"✅ ETL réussi: {num_offers} offres traitées")
                
                # Sauvegarder les métadonnées
                self.save_step_metadata("etl", {
                    "offers_processed": num_offers,
                    "timestamp": self.timestamp
                })
                
                return True, num_offers
            else:
                logger.warning("⚠️  ETL terminé mais aucune donnée traitée")
                return False, 0
                
        except Exception as e:
            logger.error(f"❌ Erreur ETL: {e}")
            import traceback
            traceback.print_exc()
            return False, 0
    
    def run_clustering(self) -> Tuple[bool, Optional[int]]:
        """Exécute le clustering"""
        logger.info("🔍 DÉMARRAGE DU CLUSTERING")

        # Vérifier les dépendances
        if not self.check_module_dependencies("ml"):
            logger.error("❌ Dépendances manquantes pour le clustering")
            return False, 0

        try:
            from src.ml.clustering import HelloworkJobClustering

            # ✅ random_state FIXE (propre et stable)
            clusterer = HelloworkJobClustering(random_state=42)

            df_clustered = clusterer.run_pipeline()
            self.execution_stats["total_offers"] = len(df_clustered)
            
            if df_clustered is not None and not df_clustered.empty:
                num_clusters = df_clustered["cluster"].nunique()
                logger.info(f"✅ Clustering réussi: {num_clusters} clusters créés")
                return True, num_clusters

            logger.warning("⚠️ Clustering terminé mais aucun résultat")
            return False, 0

        except Exception as e:
            logger.error(f"❌ Erreur clustering: {e}", exc_info=True)
            return False, 0

    
    def run_dashboard(self):
        """Lance le dashboard"""
        logger.info("📊 DÉMARRAGE DU DASHBOARD")
        
        if not self.check_module_dependencies("dashboard"):
            logger.error("❌ Dépendances manquantes pour le dashboard")
            return False
        
        try:
            try:
                from src.dashboard.app import ProfessionalHelloworkDashboard
            except ImportError as e:
                logger.error(f"❌ Impossible d'importer le dashboard: {e}")
                logger.info("📝 Tentative avec un dashboard simple...")
                return self.run_simple_dashboard()
            
            dashboard = ProfessionalHelloworkDashboard()
            
            PORT = 8050
            DEBUG = False

            self.save_step_metadata("dashboard", {
                "status": "running",
                "port": PORT,
                "url": f"http://localhost:{PORT}",
                "timestamp": self.timestamp
            })
            
            print("\n" + "="*60)
            print("🌐 DASHBOARD HELLOWORK")
            print("="*60)
            print("\n✅ Dashboard lancé avec succès!")
            print("📱 Ouvrez votre navigateur à l'adresse:")
            print(f"   🔗 http://localhost:{PORT}")
            print("\n📊 Données disponibles:")
            print(f"   • Offres traitées: {self.execution_stats.get('total_offers', 0)}")
            print("\n🛑 Pour arrêter le dashboard, appuyez sur Ctrl+C")
            print("="*60)
            
            dashboard.run(debug=DEBUG, port=PORT)
            return True
            
        except KeyboardInterrupt:
            logger.info("🛑 Dashboard arrêté par l'utilisateur")
            return True
        except Exception as e:
            logger.error(f"❌ Erreur dashboard: {e}")
            import traceback
            traceback.print_exc()
        return self.run_simple_dashboard()

    
    def run_simple_dashboard(self):
        """Lance un dashboard simple de secours"""
        try:
            import dash
            from dash import html
            
            logger.info("📊 Lancement d'un dashboard simple...")
            
            app = dash.Dash(__name__)
            
            app.layout = html.Div([
                html.H1("📊 Dashboard Hellowork (Mode Simple)"),
                html.Hr(),
                html.P(f"Offres analysées: {self.execution_stats.get('total_offers', 0)}"),
                html.P("Le dashboard professionnel n'est pas disponible."),
                html.P("Exécutez: pip install dash plotly pour l'installer."),
                html.Hr(),
                html.P("📁 Données disponibles dans: data/processed/"),
                html.P("📄 Logs disponibles dans: logs/pipeline.log")
            ])
            
            print("\n🌐 Dashboard simple disponible sur: http://localhost:8051")
            app.run(debug=False, port=8051, host='0.0.0.0')
            return True
            
        except Exception as e:
            logger.error(f"❌ Impossible de lancer même le dashboard simple: {e}")
            return False
    
    def save_step_metadata(self, step_name: str, metadata: Dict):
        """Sauvegarde les métadonnées d'une étape"""
        self.execution_stats['details'][step_name] = metadata
        
        # Sauvegarder dans un fichier
        metadata_file = self.data_dir / "reports" / f"{step_name}_metadata_{self.timestamp}.json"
        try:
            import json
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False, default=str)
            logger.debug(f"📝 Métadonnées sauvegardées: {metadata_file}")
        except Exception as e:
            logger.warning(f"Impossible de sauvegarder les métadonnées: {e}")
    
    def save_execution_report(self):
        """Sauvegarde un rapport d'exécution complet"""
        report = {
            "pipeline_execution": self.execution_stats,
            "timestamp": self.timestamp,
            "environment": {
                "python_version": sys.version,
                "platform": sys.platform
            }
        }
        
        report_file = self.data_dir / "reports" / f"pipeline_report_{self.timestamp}.json"
        try:
            import json
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False, default=str)
            logger.info(f"📄 Rapport d'exécution sauvegardé: {report_file}")
        except Exception as e:
            logger.warning(f"Impossible de sauvegarder le rapport: {e}")
    
    def display_summary(self):
        """Affiche un résumé de l'exécution"""
        print("\n" + "="*80)
        print("📊 RÉCAPITULATIF DU PIPELINE")
        print("="*80)
        
        duration = self.execution_stats.get('duration', 0)
        steps_completed = self.execution_stats.get('steps_completed', 0)
        total_offers = self.execution_stats.get('total_offers', 0)
        
        print(f"\n⏱️  Durée totale: {duration:.1f} secondes")
        print(f"✅ Étapes complétées: {steps_completed}/4")
        print(f"📈 Offres collectées: {total_offers}")
        
        if 'details' in self.execution_stats:
            details = self.execution_stats['details']
            
            for step, info in details.items():
                if step == 'scraping':
                    print(f"\n🔍 SCRAPING:")
                    print(f"   • Offres collectées: {info.get('offers_collected', 0)}")
                elif step == 'etl':
                    print(f"\n🔄 ETL:")
                    print(f"   • Offres traitées: {info.get('offers_processed', 0)}")
                elif step == 'clustering':
                    print(f"\n🔍 CLUSTERING:")
                    print(f"   • Clusters créés: {info.get('n_clusters', 0)}")
                elif step == 'dashboard':
                    print(f"\n🌐 DASHBOARD:")
                    print(f"   • URL: {info.get('url', 'http://localhost:8050')}")
        
        print(f"\n📁 RÉPERTOIRES:")
        print(f"   • Données brutes: data/raw/")
        print(f"   • Données traitées: data/processed/")
        print(f"   • Rapports: data/reports/")
        print(f"   • Logs: logs/")
        
        print(f"\n📄 FICHIERS GÉNÉRÉS:")
        data_files = list(self.data_dir.rglob("*.csv")) + list(self.data_dir.rglob("*.json"))
        for file in sorted(data_files)[:10]:  # Afficher les 10 premiers
            rel_path = file.relative_to(self.data_dir)
            size = file.stat().st_size if file.exists() else 0
            print(f"   • {rel_path} ({size/1024:.1f} KB)")
        
        print("\n" + "="*80)
    
    def run_pipeline(self, steps: List[str] = None):
        """Exécute le pipeline complet ou spécifique"""
        if steps is None:
            steps = ['scraping', 'etl', 'clustering', 'dashboard']
        
        print(f"\n🚀 DÉMARRAGE DU PIPELINE - Étapes: {', '.join(steps)}")
        self.execution_stats['start_time'] = datetime.now()
        
        # Charger la configuration
        scraper_config = self.load_config()
        
        # Exécuter les étapes demandées
        for step in steps:
            print(f"\n{'='*50}")
            print(f"ÉTAPE: {step.upper()}")
            print(f"{'='*50}")
            
            start_step = time.time()
            
            if step == 'scraping':
                success, result = self.run_scraping(scraper_config)
            elif step == 'etl':
                success, result = self.run_etl()
            elif step == 'clustering':
                success, result = self.run_clustering()
            elif step == 'dashboard':
                success = self.run_dashboard()
                result = None
            else:
                logger.warning(f"Étape inconnue: {step}")
                continue
            
            duration = time.time() - start_step
            
            if step != 'dashboard':  # Dashboard est bloquant
                if success:
                    self.execution_stats['steps_completed'] += 1
                    print(f"✅ {step} terminé en {duration:.1f}s")
                    if result:
                        print(f"   Résultat: {result}")
                else:
                    self.execution_stats['steps_failed'] += 1
                    print(f"❌ {step} a échoué après {duration:.1f}s")
            
            # Pause entre les étapes (sauf avant dashboard)
            if step != 'dashboard' and steps.index(step) < len(steps) - 1:
                time.sleep(1)
        
        # Finaliser
        self.execution_stats['end_time'] = datetime.now()
        start_time = self.execution_stats['start_time']
        end_time = self.execution_stats['end_time']
        
        if start_time and end_time:
            self.execution_stats['duration'] = (end_time - start_time).total_seconds()
        
        # Sauvegarder le rapport
        if 'dashboard' not in steps:  # Pas de rapport si dashboard tourne
            self.save_execution_report()
            self.display_summary()
        
        logger.info("👋 Pipeline terminé")

def parse_arguments():
    """Parse les arguments de ligne de commande"""
    parser = argparse.ArgumentParser(description='Pipeline BI Hellowork')
    
    parser.add_argument(
        '--steps',
        type=str,
        default='all',
        help="Étapes à exécuter (scraping,etl,clustering,dashboard ou 'all')"
    )
    
    parser.add_argument(
        '--skip-scraping',
        action='store_true',
        help='Sauter le scraping (utiliser données existantes)'
    )
    
    parser.add_argument(
        '--skip-clustering',
        action='store_true',
        help='Sauter le clustering'
    )
    
    parser.add_argument(
        '--dashboard-only',
        action='store_true',
        help='Lancer uniquement le dashboard'
    )
    
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Mode rapide (scraping limité)'
    )
    
    parser.add_argument(
        '--no-headless',
        action='store_true',
        help='Désactiver le mode headless (afficher le navigateur)'
    )
    
    return parser.parse_args()

def main():
    """Fonction principale"""
    args = parse_arguments()
    
    print("\n" + "="*80)
    print("🚀 PIPELINE BUSINESS INTELLIGENCE - HELLOWORK")
    print("="*80)
    
    # Déterminer les étapes à exécuter
    if args.dashboard_only:
        steps = ['dashboard']
    elif args.steps != 'all':
        steps = [step.strip() for step in args.steps.split(',')]
    else:
        steps = ['scraping', 'etl', 'clustering', 'dashboard']
        
        if args.skip_scraping:
            steps.remove('scraping')
            print("⚠️  Scraping désactivé (utilisation des données existantes)")
        
        if args.skip_clustering:
            steps.remove('clustering')
            print("⚠️  Clustering désactivé")
    
    # Afficher la configuration
    print(f"\n⚙️  CONFIGURATION:")
    print(f"   • Étapes: {', '.join(steps)}")
    print(f"   • Mode rapide: {'Oui' if args.quick else 'Non'}")
    print(f"   • Mode headless: {'Non' if args.no_headless else 'Oui'}")
    print(f"   • Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Exécuter le pipeline
    pipeline = HelloworkPipeline()
    
    # Ajuster la configuration pour les options
    config = pipeline.load_config()
    if args.quick:
        config['scraper']['max_pages'] = 1
        config['scraper']['max_offers'] = 10
        print("   ⚡ Mode rapide activé (scraping limité)")
    
    if args.no_headless:
        config['scraper']['headless'] = False
        print("   👁️  Mode headless désactivé (navigateur visible)")
    
    print("\n" + "="*80)
    print("🚀 LANCEMENT DU PIPELINE...")
    print("="*80)
    
    try:
        pipeline.run_pipeline(steps)
        
    except KeyboardInterrupt:
        print("\n\n🛑 Pipeline interrompu par l'utilisateur")
        logger.info("Pipeline interrompu par l'utilisateur")
        
    except Exception as e:
        print(f"\n\n❌ Erreur critique: {e}")
        logger.error(f"Erreur critique: {e}", exc_info=True)
        
    finally:
        print("\n" + "="*80)
        print("👋 FIN DU PROGRAMME")
        print("="*80)

if __name__ == "__main__":
    main()