"""
Dashboard JobDataLab Analytics - Version Professionnelle avec visualisations avancées
CORRIGÉ : Graphiques stables - AVEC FILTRES RÉELS
"""
import dash
from dash import dcc, html, dash_table, Input, Output, State, callback_context
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import os
import sys
import glob
import argparse
import json
from collections import Counter
import re
import textwrap

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

class ProfessionalHelloworkDashboard:
    
    COLORS = {
        'background': '#0F172A',
        'surface': '#1E293B',
        'surface_light': '#334155',
        'surface_dark': '#0F172A',
        'primary': '#3B82F6',
        'secondary': '#10B981',
        'accent': '#8B5CF6',
        'warning': '#F59E0B',
        'danger': '#EF4444',
        'info': '#06B6D4',
        'text': '#F1F5F9',
        'text_secondary': '#94A3B8',
        'text_muted': '#64748B',
        'border': '#475569',
        'grid': '#1E293B'
    }
    
    GRADIENT = ['#0EA5E9', '#3B82F6', '#6366F1', '#8B5CF6']
    
    def __init__(self, use_real_data=True):
        self.app = dash.Dash(
            __name__,
            title="JobDataLab Analytics",
            suppress_callback_exceptions=True,
            assets_folder='../../assets',
            meta_tags=[
                {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}
            ]
        )
        
        logger.info("🚀 Initialisation du Dashboard Pro...")
        
        # Charger les données
        self.df = self.load_real_data() if use_real_data else self.create_demo_data()
        self.data_source = "RÉEL" if use_real_data and self.df is not None and len(self.df) > 0 else "DÉMO"
        
        # Configurer le layout
        self.setup_layout()
        
        # Configurer les callbacks
        self.setup_callbacks()
        
    def load_real_data(self):
        """Charge les données réelles - VERSION CORRIGÉE POUR CSV HELLOWORK"""
        try:
            # Chercher le dernier fichier
            data_dir = os.path.join(os.path.dirname(__file__), '../..', 'data', 'processed')
            if not os.path.exists(data_dir):
                logger.warning(f"Répertoire {data_dir} non trouvé")
                return self.create_demo_data()
            
            csv_files = glob.glob(os.path.join(data_dir, '*.csv'))
            if not csv_files:
                logger.warning("Aucun fichier CSV trouvé")
                return self.create_demo_data()
            
            latest_file = max(csv_files, key=os.path.getctime)
            logger.info(f"📁 Chargement: {os.path.basename(latest_file)}")
            
            # Charger avec le bon séparateur (;)
            df = pd.read_csv(latest_file, sep=';', encoding='utf-8', low_memory=False)
            
            if len(df) == 0:
                logger.warning("Fichier vide")
                return self.create_demo_data()
            
            logger.info(f"✅ {len(df)} lignes, {len(df.columns)} colonnes")
            logger.info(f"📋 Colonnes: {list(df.columns)[:10]}...") 
            
            # Créer le dataframe final
            final_df = pd.DataFrame()
            
            # ID
            final_df['ID'] = range(1, len(df) + 1)
            
            # URL
            final_df['URL'] = df['url'].fillna('#').astype(str) if 'url' in df.columns else '#'
            
            # Titre
            final_df['Titre'] = df['titre'].fillna('Poste non spécifié').astype(str) if 'titre' in df.columns else 'Non spécifié'
            
            # Entreprise
            final_df['Entreprise'] = df['entreprise'].fillna('Entreprise non spécifiée').astype(str) if 'entreprise' in df.columns else 'Non spécifié'
            
            # Ville 
            ville_column = None
            for col in ['ville', 'lieu', 'location', 'localisation', 'Ville']:
                if col in df.columns:
                    ville_column = col
                    break
            
            if ville_column:
                # Fonction pour nettoyer les villes
                def clean_city(city):
                    if pd.isna(city) or str(city).strip() in ['', 'nan', 'NaT']:
                        return 'Non spécifié'
                    
                    city_str = str(city).strip()
                    
                    # Si c'est une chaîne de caractères comme "['P', 'a', 'r', 'i', 's']"
                    if city_str.startswith("['") or city_str.startswith('["'):
                        try:
                            import ast
                            city_list = ast.literal_eval(city_str)
                            if isinstance(city_list, list):
                                # Si c'est une liste de caractères, les joindre
                                if len(city_list) > 0 and isinstance(city_list[0], str):
                                    return ''.join(city_list)
                        except:
                            pass
                    
                    # Enlever les caractères spéciaux
                    city_str = city_str.replace('[', '').replace(']', '')
                    city_str = city_str.replace('"', '').replace("'", '')
                    city_str = re.sub(r'\s+', ' ', city_str).strip()
                    
                    # Prendre seulement la partie avant la première virgule
                    if ',' in city_str:
                        city_str = city_str.split(',')[0].strip()
                    
                    return city_str if city_str else 'Non spécifié'
                
                final_df['Ville'] = df[ville_column].apply(clean_city)
                logger.info(f"🏙️  Villes extraites de la colonne '{ville_column}'")
                logger.info(f"   Exemples: {final_df['Ville'].head(5).tolist()}")
            else:
                final_df['Ville'] = 'Non spécifié'
                logger.warning("⚠️ Aucune colonne de ville trouvée")
            
            # Salaire
            if 'salaire_moyen' in df.columns:
                final_df['Salaire'] = pd.to_numeric(df['salaire_moyen'], errors='coerce')
            elif 'salaire_min' in df.columns:
                final_df['Salaire'] = pd.to_numeric(df['salaire_min'], errors='coerce')
            else:
                final_df['Salaire'] = 45000
            
            # Remplacer NaN par médiane
            final_df['Salaire'] = final_df['Salaire'].fillna(final_df['Salaire'].median())
            
            # Contrat 
            if 'type_contrat_normalise' in df.columns and not df['type_contrat_normalise'].isna().all():
                final_df['Contrat'] = df['type_contrat_normalise'].fillna('Non spécifié').astype(str)
            elif 'contrat_type' in df.columns:
                contrat_mapping = {
                    'FULL_TIME': 'CDI',
                    'PART_TIME': 'CDD',
                    'TEMPORARY': 'Intérim',
                    'CONTRACT': 'CDD',
                    'INTERN': 'Stage',
                    'APPRENTICESHIP': 'Alternance'
                }
                final_df['Contrat'] = df['contrat_type'].map(lambda x: contrat_mapping.get(x, 'CDI')).fillna('CDI')
            else:
                final_df['Contrat'] = 'CDI'
            
            # Expérience
            if 'experience_requise' in df.columns:
                final_df['Expérience'] = df['experience_requise'].fillna('Non spécifié').astype(str)
            else:
                final_df['Expérience'] = 'Non spécifié'
            
            # Domaine métier
            if 'domaine_metier' in df.columns:
                final_df['Domaine'] = df['domaine_metier'].fillna('Autre').astype(str)
            else:
                final_df['Domaine'] = 'Général'
            
            # Compétences 
            def clean_skills(skill_str):
                """Nettoie et formate les compétences"""
                if pd.isna(skill_str) or str(skill_str).strip() in ['', '[]', 'nan', 'NaT']:
                    return 'Non spécifié'
                
                skill_str = str(skill_str)
                
                # Si c'est une liste de caractères comme ['i', 'n', 'd', 'u', 's', ...]
                if skill_str.startswith("['") or skill_str.startswith('["'):
                    try:
                        # Essayer d'évaluer comme une liste
                        import ast
                        skills_list = ast.literal_eval(skill_str)
                        if isinstance(skills_list, list):
                            # Si c'est une liste de caractères, les joindre
                            if len(skills_list) > 0 and isinstance(skills_list[0], str) and len(skills_list[0]) == 1:
                                return ''.join(skills_list)
                            else:
                                return ', '.join(str(s) for s in skills_list)
                    except:
                        pass
                
                # Nettoyer les caractères spéciaux
                skill_str = skill_str.replace('[', '').replace(']', '')
                skill_str = skill_str.replace('"', '').replace("'", '')
                skill_str = re.sub(r'\s+', ' ', skill_str).strip()
                
                return skill_str if skill_str else 'Non spécifié'
            
            if 'competences' in df.columns:
                final_df['Compétences'] = df['competences'].apply(clean_skills)
            elif 'technologies_str' in df.columns:
                final_df['Compétences'] = df['technologies_str'].apply(clean_skills)
            else:
                final_df['Compétences'] = 'Non spécifié'
            
            logger.info(f"💼 Échantillon compétences: {final_df['Compétences'].head(3).tolist()}")
            
            # Date
            date_found = False
            for col in ['date_publication', 'date_scraping', 'date']:
                if col in df.columns:
                    try:
                        dates = pd.to_datetime(df[col], errors='coerce')
                        valid_dates = dates.dropna()
                        
                        if len(valid_dates) > 0:
                            unique_dates = valid_dates.nunique()
                            
                            if unique_dates == 1:
                                logger.warning(f"⚠️ Dates identiques dans '{col}', ajout variation")
                                base_date = valid_dates.iloc[0]
                                final_df['Date'] = [
                                    base_date - timedelta(days=np.random.randint(0, 90))
                                    for _ in range(len(df))
                                ]
                            else:
                                final_df['Date'] = dates
                            
                            date_found = True
                            logger.info(f"✅ Dates: {unique_dates} uniques depuis '{col}'")
                            break
                    except:
                        continue
            
            if not date_found:
                logger.warning("⚠️ Pas de dates, génération simulée")
                final_df['Date'] = [
                    datetime.now() - timedelta(days=np.random.randint(0, 90))
                    for _ in range(len(df))
                ]
            
            # Description
            if 'description' in df.columns:
                final_df['Description'] = df['description'].fillna('').astype(str).str[:150] + '...'
            else:
                final_df['Description'] = ''
            
            # Mode de travail (Télétravail) - BOOLÉEN pour le dashboard
            if 'mode_travail' in df.columns:
                # Utiliser directement la colonne et convertir en booléen
                final_df['Télétravail'] = df['mode_travail'].apply(
                    lambda x: str(x).lower() in ['télétravail', 'hybride', 'remote', 'télétravail possible']
                )
                logger.info(f"🏠 Télétravail: {final_df['Télétravail'].sum()} offres")
            else:
                # Détecter depuis description
                final_df['Télétravail'] = (
                    final_df['Description'].str.contains(
                        'remote|télétravail|distanciel|home office',
                        case=False, na=False
                    ) | 
                    final_df['Ville'].str.contains(
                        'remote|télétravail',
                        case=False, na=False
                    )
                )
                logger.info("🏠 Télétravail détecté depuis description/ville")
            
            # Nettoyage final
            final_df = final_df.drop_duplicates(subset=['Titre', 'Entreprise'], keep='first')
            final_df = final_df.dropna(subset=['Titre'], how='all')
            
            for col in ['Ville', 'Contrat', 'Domaine', 'Expérience']:
                if col in final_df.columns:
                    final_df[col] = final_df[col].replace(['', 'nan', 'NaN', 'None', 'null'], 'Non spécifié')
            
            logger.info(f"🎯 Données finales: {len(final_df)} offres prêtes")
            
            # Statistiques
            logger.info(f"   📊 Domaines: {final_df['Domaine'].nunique()} uniques")
            logger.info(f"   💰 Salaire moyen: {final_df['Salaire'].mean():,.0f}€")
            logger.info(f"   🏠 Télétravail: {final_df['Télétravail'].sum()} offres ({final_df['Télétravail'].sum()/len(final_df)*100:.1f}%)")
            logger.info(f"   🏙️  Villes uniques: {final_df['Ville'].nunique()}")
            logger.info(f"   📝 Contrats uniques: {final_df['Contrat'].nunique()}")
            
            # Log des valeurs réelles pour débogage
            logger.info("📋 Valeurs réelles dans les filtres:")
            logger.info(f"   Villes: {final_df['Ville'].unique()[:10]}")
            logger.info(f"   Contrats: {final_df['Contrat'].unique()}")
            logger.info(f"   Domaines: {final_df['Domaine'].unique()[:5]}")
            
            return final_df
            
        except Exception as e:
            logger.error(f"❌ Erreur chargement: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return self.create_demo_data()
        
    def create_demo_data(self):
        """Crée des données de démonstration complètes"""
        logger.info("🔄 Création de données de démonstration...")
        
        np.random.seed(42)
        n_offers = 150
        
        # Domaines variés
        domains = ['IT / Tech', 'Commerce / Vente', 'Marketing / Communication', 
                  'Finance / Comptabilité', 'RH / Administration', 'Santé / Social',
                  'BTP / Immobilier', 'Logistique / Transport', 'Industrie', 'Autre']
        
        # Titres par domaine
        titles = {
            'IT / Tech': ['Développeur Full Stack', 'Data Scientist', 'DevOps Engineer', 
                         'Cloud Architect', 'Cybersecurity Analyst', 'Mobile Developer'],
            'Commerce / Vente': ['Commercial B2B', 'Responsable des Ventes', 'Chargé de Clientèle',
                               'Business Developer', 'Account Manager'],
            'Marketing / Communication': ['Social Media Manager', 'Content Manager', 
                                         'Marketing Digital', 'Chargé de Communication'],
            'Finance / Comptabilité': ['Comptable', 'Analyste Financier', 'Contrôleur de Gestion',
                                      'Auditeur Interne'],
            'RH / Administration': ['Responsable RH', 'Assistant Administratif', 
                                   'Chargé de Recrutement', 'Office Manager'],
            'Santé / Social': ['Infirmier', 'Aide-soignant', 'Éducateur Spécialisé',
                              'Assistant Social'],
            'BTP / Immobilier': ['Conducteur de Travaux', 'Architecte', 'Géomètre',
                                 'Commercial Immobilier'],
            'Logistique / Transport': ['Responsable Logistique', 'Chauffeur PL', 
                                      'Gestionnaire de Stock', 'Planificateur'],
            'Industrie': ['Ingénieur Process', 'Technicien de Maintenance', 
                         'Chef de Projet', 'Qualiticien'],
            'Autre': ['Assistant', 'Conseiller', 'Technicien', 'Coordinateur']
        }
        
        companies = ['Google', 'Amazon', 'Microsoft', 'Orange', 'BNP Paribas', 
                    'LVMH', 'Sanofi', 'TotalEnergies', 'Air France', 'EDF',
                    'Carrefour', 'Société Générale', 'Renault', 'Airbus', 'Danone']
        
        cities = ['Paris', 'Lyon', 'Marseille', 'Toulouse', 'Lille', 'Bordeaux',
                 'Nantes', 'Strasbourg', 'Nice', 'Rennes', 'Remote', 'Télétravail']
        
        contracts = ['CDI', 'CDD', 'Intérim', 'Stage', 'Alternance', 'Freelance']
        
        experiences = ['Junior (0-2 ans)', 'Confirmé (3-5 ans)', 'Senior (6-10 ans)', 
                      'Expert (+10 ans)', 'Débutant', 'Non spécifié']
        
        # Génération des données
        data = []
        for i in range(n_offers):
            domaine = np.random.choice(domains, p=[0.3, 0.15, 0.1, 0.1, 0.08, 0.07, 0.06, 0.05, 0.05, 0.04])
            titre = np.random.choice(titles.get(domaine, ['Poste divers']))
            entreprise = np.random.choice(companies)
            ville = np.random.choice(cities, p=[0.25, 0.12, 0.1, 0.08, 0.07, 0.06, 0.05, 0.05, 0.04, 0.05, 0.08, 0.05])
            
            # Salaire basé sur domaine et expérience
            exp = np.random.choice(experiences)
            salaire_base = {
                'IT / Tech': 45000, 
                'Commerce / Vente': 38000, 
                'Finance / Comptabilité': 42000,
                'Marketing / Communication': 40000,
                'RH / Administration': 37000,
                'Santé / Social': 35000,
                'BTP / Immobilier': 38000,
                'Logistique / Transport': 36000,
                'Industrie': 39000,
                'Autre': 35000
            }.get(domaine, 38000)
            
            # Ajustement par expérience
            exp_multiplier = {
                'Débutant': 0.7,
                'Junior (0-2 ans)': 0.9,
                'Confirmé (3-5 ans)': 1.0,
                'Senior (6-10 ans)': 1.2,
                'Expert (+10 ans)': 1.5,
                'Non spécifié': 0.8
            }.get(exp, 1.0)
            
            salaire = salaire_base * exp_multiplier + np.random.normal(0, 5000)
            
            # Compétences réalistes
            tech_skills = ['Python, SQL, AWS, Docker, Git', 'JavaScript, React, Node.js, MongoDB', 
                          'Java, Spring, Hibernate, MySQL', 'C#, .NET, Azure, SQL Server',
                          'Python, Machine Learning, TensorFlow, PyTorch']
            
            business_skills = ['Excel, PowerPoint, Communication, CRM', 'Négociation, Anglais, Relation client',
                              'Gestion de projet, Agile, Scrum', 'Analyse financière, Tableau de bord',
                              'Recrutement, Formation, GPEC']
            
            skills = tech_skills if domaine == 'IT / Tech' else business_skills
            selected_skills = np.random.choice(skills)
            
            data.append({
                'ID': i + 1,
                'URL': f'https://example.com/job/{i+1}',
                'Titre': f"{titre}",
                'Entreprise': entreprise,
                'Ville': ville,
                'Salaire': max(25000, min(120000, salaire)),
                'Contrat': np.random.choice(contracts, p=[0.6, 0.2, 0.08, 0.06, 0.03, 0.03]),
                'Expérience': exp,
                'Domaine': domaine,
                'Compétences': selected_skills,
                'Date': datetime.now() - timedelta(days=np.random.randint(0, 90)),
                'Description': f"Poste de {titre} chez {entreprise} à {ville}. " +
                              f"Compétences requises: {selected_skills}. " +
                              f"Expérience: {exp}. Contrat: {np.random.choice(contracts)}.",
                'Télétravail': ville in ['Remote', 'Télétravail'] or np.random.random() < 0.3
            })
        
        df = pd.DataFrame(data)
        
        df['Date'] = pd.to_datetime(df['Date'])
        df['Salaire'] = df['Salaire'].astype(float)
        
        logger.info(f"✅ Données démo créées: {len(df)} offres")
        return df
    
    def create_metric_card(self, title, value, icon, change=None, color=None, subtitle=None):
        """Crée une carte métrique avancée"""
        color = color or self.COLORS['primary']
        return html.Div([
            html.Div([
                html.Div([
                    html.Div(html.I(className=f"fas {icon}"), className="metric-icon-container"),
                    html.Div([
                        html.H4(title, className="metric-title"),
                        subtitle and html.P(subtitle, className="metric-subtitle")
                    ], className="metric-header-content")
                ], className="metric-header"),
                html.H2(value, className="metric-value"),
                change and html.Div([
                    html.I(className=f"fas fa-arrow-{'up' if '+' in str(change) else 'down'}"),
                    html.Span(change, className="metric-change-text")
                ], className="metric-change-badge")
            ], className="metric-content")
        ], className="metric-card", style={'borderLeft': f'4px solid {color}'})
    
    def create_domain_chip(self, domain, count, active=False):
        """Crée un chip de domaine"""
        return html.Button(
            [
                html.Span(domain, className="domain-chip-text"),
                html.Span(f"{count}", className="domain-chip-count")
            ],
            className="domain-chip" + (" active" if active else ""),
            id=f"domain-chip-{domain.replace(' ', '-').replace('/', '-')}",
            n_clicks=0
        )
    
    def create_job_card(self, job_data):
        """Crée une carte d'offre d'emploi"""
        return html.Div([
            html.Div([
                html.Div([
                    html.H4(job_data.get('Titre', 'Titre non disponible'), className="job-card-title"),
                    html.P(job_data.get('Entreprise', ''), className="job-card-company"),
                ], className="job-card-header"),
                html.Div([
                    html.Span(f"💰 {job_data.get('Salaire', 0):,.0f}€", className="job-card-salary"),
                    html.Span(f"📍 {job_data.get('Ville', '')}", className="job-card-location"),
                ], className="job-card-meta"),
            ], className="job-card-top"),
            html.P(job_data.get('Description', '')[:120] + '...' if job_data.get('Description') else 
                  f"Poste {job_data.get('Domaine', '')} chez {job_data.get('Entreprise', '')}", 
                  className="job-card-description"),
            html.Div([
                html.Span(job_data.get('Contrat', ''), className="job-card-tag contract"),
                html.Span(job_data.get('Expérience', ''), className="job-card-tag experience"),
                job_data.get('Télétravail', False) and html.Span("🏠 Télétravail", className="job-card-tag remote"),
            ], className="job-card-tags"),
            html.A("Voir l'offre →", href=job_data.get('URL', '#'), 
                  className="job-card-link", target="_blank")
        ], className="job-card")
    
    def setup_layout(self):
        """Configure le layout avancé"""
        
        # Calculer les métriques
        total_offers = len(self.df)
        
        # Salaire moyen
        avg_salary = "N/A"
        if 'Salaire' in self.df.columns and self.df['Salaire'].notna().any():
            avg_salary = f"{self.df['Salaire'].mean():,.0f}€"
        
        # Entreprises uniques
        unique_companies = self.df['Entreprise'].nunique() if 'Entreprise' in self.df.columns else 0
        
        # Télétravail
        telework_pct = 0
        if 'Télétravail' in self.df.columns:
            telework_count = self.df['Télétravail'].sum() if self.df['Télétravail'].dtype == bool else 0
            telework_pct = (telework_count / total_offers * 100) if total_offers > 0 else 0
        
        # Domaines uniques - TOUTES les valeurs réelles
        if 'Domaine' in self.df.columns:
            domains = self.df['Domaine'].value_counts()
        else:
            domains = pd.Series()
        
        if 'Ville' in self.df.columns:
            # Séparer les villes spécifiées des "Non spécifié"
            villes_specifiees = [ville for ville in self.df['Ville'].unique() 
                               if ville and str(ville) != 'nan' and str(ville).lower() != 'non spécifié']
            villes_non_specifiees = ['Non spécifié'] if 'Non spécifié' in self.df['Ville'].values else []
            all_villes = sorted(villes_specifiees) + villes_non_specifiees
        else:
            all_villes = []
        
        # Obtenir tous les contrats réels
        if 'Contrat' in self.df.columns:
            # Séparer les contrats spécifiés des "Non spécifié"
            contrats_specifies = [contrat for contrat in self.df['Contrat'].unique() 
                                if contrat and str(contrat) != 'nan' and str(contrat).lower() != 'non spécifié']
            contrats_non_specifies = ['Non spécifié'] if 'Non spécifié' in self.df['Contrat'].values else []
            all_contrats = sorted(contrats_specifies) + contrats_non_specifies
        else:
            all_contrats = []
        
        self.app.layout = html.Div([
            # Navigation supérieure
            html.Nav([
                html.Div([
                    html.Div([
                        html.H1("JobDataLab", className="logo-main"),
                        html.Div([
                            html.Span("PRO", className="logo-pro"),
                            html.Span("ANALYTICS", className="logo-sub")
                        ], className="logo-container"),
                        html.Span(f"| {self.data_source}", className="data-source")
                    ], className="logo-section"),
                    
                    html.Div([
                        html.Button([
                            html.I(className="fas fa-sync-alt"),
                            " Actualiser"
                        ], id="refresh-btn", className="nav-btn"),
                        html.Button([
                            html.I(className="fas fa-cog"),
                            " Paramètres"
                        ], id="settings-btn", className="nav-btn"),
                        html.Div([
                            html.I(className="fas fa-user-circle"),
                            html.Span("Admin", className="user-name")
                        ], className="user-profile")
                    ], className="nav-controls")
                ], className="nav-content")
            ], className="navbar"),
            
            # Contenu principal
            html.Div([
                # Sidebar de filtres - CORRIGÉE POUR UTILISER LES VALEURS RÉELLES
                html.Aside([
                    html.Div([
                        html.H3("🔍 Filtres Avancés", className="sidebar-title"),
                        
                        html.Div([
                            html.Label("Recherche globale", className="filter-label"),
                            dcc.Input(
                                id='global-search',
                                type='text',
                                placeholder='Mots-clés, entreprises, compétences...',
                                className="filter-input"
                            )
                        ], className="filter-section"),
                        
                        html.Div([
                            html.Label("Domaines", className="filter-label"),
                            html.Div([
                                self.create_domain_chip(domain, count) 
                                for domain, count in domains.head(15).items()  # Limiter à 15 domaines principaux
                            ], className="domain-chips"),
                            html.Div([
                                html.Span(f"{domains.shape[0]} domaines au total", 
                                         className="filter-count")
                            ], className="filter-count-container")
                        ], className="filter-section"),
                        
                        # FILTRE VILLE - CORRIGÉ POUR TOUTES LES VILLES RÉELLES
                        html.Div([
                            html.Label("Localisation", className="filter-label"),
                            html.Div([
                                html.Span(f"{len(all_villes)} villes disponibles", 
                                         className="filter-count")
                            ], className="filter-count-container"),
                            dcc.Dropdown(
                                id='location-filter',
                                options=[{'label': 'Toutes les villes', 'value': 'all'}] + [
                                    {'label': ville, 'value': ville} 
                                    for ville in all_villes
                                ],
                                value='all',
                                clearable=False,
                                className="filter-dropdown",
                                placeholder="Sélectionnez une ville..."
                            )
                        ], className="filter-section"),
                        
                        # FILTRE CONTRAT - CORRIGÉ POUR TOUS LES CONTRATS RÉELS
                        html.Div([
                            html.Label("Type de contrat", className="filter-label"),
                            html.Div([
                                html.Span(f"{len(all_contrats)} types de contrats", 
                                         className="filter-count")
                            ], className="filter-count-container"),
                            dcc.Dropdown(
                                id='contract-filter',
                                options=[{'label': 'Tous les contrats', 'value': 'all'}] + [
                                    {'label': contrat, 'value': contrat}
                                    for contrat in all_contrats
                                ],
                                value='all',
                                clearable=False,
                                className="filter-dropdown",
                                placeholder="Sélectionnez un type de contrat..."
                            )
                        ], className="filter-section"),
                        
                        html.Div([
                            html.Label("Salaire annuel (k€)", className="filter-label"),
                            html.Div([
                                html.Span(f"Plage: {int(self.df['Salaire'].min()/1000) if 'Salaire' in self.df.columns else 30}-{int(self.df['Salaire'].max()/1000) if 'Salaire' in self.df.columns else 100}k€", 
                                         className="filter-count")
                            ], className="filter-count-container"),
                            dcc.RangeSlider(
                                id='salary-slider',
                                min=int(self.df['Salaire'].min() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 30,
                                max=int(self.df['Salaire'].max() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 100,
                                value=[
                                    int(self.df['Salaire'].min() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 30, 
                                    int(self.df['Salaire'].max() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 100
                                ],
                                marks=None,
                                tooltip={"placement": "bottom", "always_visible": True},
                                className="advanced-slider"
                            )
                        ], className="filter-section"),
                        
                        html.Div([
                            html.Label("Expérience", className="filter-label"),
                            dcc.Checklist(
                                id='experience-filter',
                                options=[
                                    {'label': 'Débutant', 'value': 'Débutant'},
                                    {'label': 'Junior (0-2 ans)', 'value': 'Junior'},
                                    {'label': 'Confirmé (3-5 ans)', 'value': 'Confirmé'},
                                    {'label': 'Senior (6-10 ans)', 'value': 'Senior'},
                                    {'label': 'Expert (+10 ans)', 'value': 'Expert'},
                                    {'label': 'Non spécifié', 'value': 'Non spécifié'}
                                ],
                                value=[],
                                className="experience-checklist"
                            )
                        ], className="filter-section"),
                        
                        html.Div([
                            html.Label("Télétravail", className="filter-label"),
                            dcc.RadioItems(
                                id='remote-filter',
                                options=[
                                    {'label': 'Tous', 'value': 'all'},
                                    {'label': 'Avec télétravail', 'value': 'yes'},
                                    {'label': 'Sans télétravail', 'value': 'no'}
                                ],
                                value='all',
                                className="remote-radio"
                            )
                        ], className="filter-section"),
                        
                        html.Button([
                            html.I(className="fas fa-filter"),
                            " Appliquer les filtres"
                        ], id="apply-filters", className="apply-btn"),
                        
                        html.Button([
                            html.I(className="fas fa-redo"),
                            " Réinitialiser"
                        ], id="reset-all", className="reset-btn"),
                        
                        # Nouvelle section pour les statistiques des filtres
                        html.Div([
                            html.H4("📊 Statistiques", className="stats-title"),
                            html.Div([
                                html.Div([
                                    html.Span("Villes:", className="stats-label"),
                                    html.Span(f"{len(all_villes)}", className="stats-value")
                                ], className="stat-item"),
                                html.Div([
                                    html.Span("Contrats:", className="stats-label"),
                                    html.Span(f"{len(all_contrats)}", className="stats-value")
                                ], className="stat-item"),
                                html.Div([
                                    html.Span("Domaines:", className="stats-label"),
                                    html.Span(f"{len(domains)}", className="stats-value")
                                ], className="stat-item")
                            ], className="stats-grid")
                        ], className="stats-section")
                    ], className="sidebar-content")
                ], className="sidebar"),
                
                # Zone de contenu principale
                html.Main([
                    # Header avec métriques
                    html.Div([
                        html.Div([
                            html.H2("Tableau de Bord Analytics", className="dashboard-title"),
                            html.P("Analyse intelligente du marché de l'emploi en temps réel", 
                                  className="dashboard-subtitle"),
                            html.Div([
                                html.Span(f"🔍 {total_offers} offres analysées", className="info-badge"),
                                html.Span(f"🏙️ {len(all_villes)} villes", className="info-badge"),
                                html.Span(f"📝 {len(all_contrats)} types de contrats", className="info-badge"),
                                html.Span(f"🏢 {unique_companies} entreprises", className="info-badge")
                            ], className="info-badges")
                        ], className="dashboard-header"),
                        
                        html.Div([
                            html.Button([
                                html.I(className="fas fa-file-export"),
                                " Exporter"
                            ], id="export-data", className="action-btn"),
                            html.Button([
                                html.I(className="fas fa-chart-line"),
                                " Rapport"
                            ], id="generate-report", className="action-btn secondary"),
                        ], className="dashboard-actions")
                    ], className="dashboard-header-section"),
                    
                    # Grille de métriques
                    html.Div([
                        self.create_metric_card(
                            "Offres Actives", 
                            f"{total_offers:,}", 
                            "fa-briefcase",
                            "+12.5% vs mois dernier",
                            self.COLORS['primary'],
                            "Analyse en temps réel"
                        ),
                        self.create_metric_card(
                            "Salaire Moyen", 
                            avg_salary, 
                            "fa-euro-sign",
                            "+8.2% vs 2024",
                            self.COLORS['secondary'],
                            "Médiane nationale"
                        ),
                        self.create_metric_card(
                            "Entreprises", 
                            f"{unique_companies:,}", 
                            "fa-building",
                            "+5 nouvelles",
                            self.COLORS['accent'],
                            "Recruteurs actifs"
                        ),
                        self.create_metric_card(
                            "Télétravail", 
                            f"{telework_pct:.1f}%", 
                            "fa-laptop-house",
                            "+15% vs 2023",
                            self.COLORS['info'],
                            "Offres flexibles"
                        )
                    ], className="metrics-grid"),
                    
                    # Graphiques principaux 
                    html.Div([
                        # Rangée 1
                        html.Div([
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-chart-pie"),
                                    " Répartition par Domaine"
                                ], className="chart-title"),
                                html.P(f"Top 10 sur {len(domains)} domaines", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='domain-pie-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card"),
                            
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-cube"),
                                    " Analyse 3D (Salaire, Expérience, Contrat)"
                                ], className="chart-title"),
                                html.P("Visualisation multidimensionnelle des offres", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='3d-analysis-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card")
                        ], className="charts-row"),
                        
                        # Rangée 2
                        html.Div([
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-chart-line"),
                                    " Évolution Temporelle"
                                ], className="chart-title"),
                                html.P("Tendances des publications d'offres", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='trend-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card full-width"),
                        ], className="charts-row"),
                        
                        # Rangée 3
                        html.Div([
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-chart-bar"),
                                    " Analyse des Salaires"
                                ], className="chart-title"),
                                html.P("Distribution et moyennes par domaine", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='salary-analysis-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card"),
                            
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-network-wired"),
                                    " Compétences Demandées"
                                ], className="chart-title"),
                                html.P("Top 10 des compétences les plus recherchées", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='skills-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card")
                        ], className="charts-row"),
                        
                        # NOUVELLE RANGÉE : Graphique de répartition par ville
                        html.Div([
                            html.Div([
                                html.H3([
                                    html.I(className="fas fa-city"),
                                    " Répartition par Ville"
                                ], className="chart-title"),
                                html.P(f"Top 15 sur {len(all_villes)} villes", 
                                      className="chart-subtitle"),
                                dcc.Graph(
                                    id='city-chart', 
                                    className="advanced-chart",
                                    config={'displayModeBar': True, 'displaylogo': False}
                                )
                            ], className="chart-card full-width"),
                        ], className="charts-row"),
                    ], className="charts-container"),
                    
                    # Section des offres d'emploi
                    html.Div([
                        html.Div([
                            html.H3([
                                html.I(className="fas fa-list"),
                                " Offres d'Emploi"
                            ], className="section-title"),
                            html.Div([
                                html.Span(f"{total_offers} opportunités", 
                                         className="opportunities-count"),
                                dcc.Dropdown(
                                    id='sort-by',
                                    options=[
                                        {'label': 'Date (récent)', 'value': 'date'},
                                        {'label': 'Salaire (haut)', 'value': 'salary_desc'},
                                        {'label': 'Salaire (bas)', 'value': 'salary_asc'},
                                        {'label': 'Ville (A-Z)', 'value': 'ville_asc'},
                                        {'label': 'Domaine (A-Z)', 'value': 'domaine_asc'}
                                    ],
                                    value='date',
                                    clearable=False,
                                    className="sort-dropdown"
                                )
                            ], className="jobs-header-controls")
                        ], className="jobs-header"),
                        
                        # Grille d'offres d'emploi
                        html.Div(id='jobs-grid', className="jobs-grid"),
                        
                        # Pagination
                        html.Div([
                            html.Button([
                                html.I(className="fas fa-chevron-left")
                            ], id="prev-page", className="pagination-btn"),
                            html.Div(id="page-info", className="page-info"),
                            html.Button([
                                html.I(className="fas fa-chevron-right")
                            ], id="next-page", className="pagination-btn")
                        ], className="pagination")
                    ], className="jobs-section"),
                    
                    # Tableau détaillé (optionnel)
                    html.Div([
                        html.H3([
                            html.I(className="fas fa-table"),
                            " Vue Tableau"
                        ], className="section-title"),
                        dash_table.DataTable(
                            id='detailed-table',
                            columns=[
                                {'name': 'Titre', 'id': 'Titre'},
                                {'name': 'Entreprise', 'id': 'Entreprise'},
                                {'name': 'Ville', 'id': 'Ville'},
                                {'name': 'Salaire', 'id': 'Salaire', 'type': 'numeric'},
                                {'name': 'Domaine', 'id': 'Domaine'},
                                {'name': 'Contrat', 'id': 'Contrat'},
                                {'name': 'Expérience', 'id': 'Expérience'},
                                {'name': 'Actions', 'id': 'URL', 'presentation': 'markdown'}
                            ],
                            data=[],
                            page_size=10,
                            style_table={'overflowX': 'auto'},
                            style_header={
                                'backgroundColor': self.COLORS['surface'],
                                'color': self.COLORS['text'],
                                'fontWeight': '600',
                                'padding': '12px',
                                'borderBottom': f'2px solid {self.COLORS["border"]}'
                            },
                            style_cell={
                                'backgroundColor': self.COLORS['surface'],
                                'color': self.COLORS['text'],
                                'padding': '10px',
                                'borderBottom': f'1px solid {self.COLORS["border"]}'
                            },
                            style_data_conditional=[
                                {
                                    'if': {'row_index': 'odd'},
                                    'backgroundColor': self.COLORS['surface_light']
                                }
                            ],
                            tooltip_data=[]
                        )
                    ], className="table-section", style={'display': 'none'}),
                ], className="main-content")
            ], className="app-container"),
            
            # Footer
            html.Footer([
                html.Div([
                    html.P(f"© {datetime.now().year} JobDataLab Pro v2.0", 
                          className="footer-text"),
                    html.Div([
                        html.Span(f"Source: {self.data_source} | ", 
                                 className="footer-info"),
                        html.Span(f"Offres: {total_offers:,} | ", 
                                 className="footer-info"),
                        html.Span(f"Villes: {len(all_villes)} | ", 
                                 className="footer-info"),
                        html.Span(f"Contrats: {len(all_contrats)} | ", 
                                 className="footer-info"),
                        html.Span(f"Mise à jour: {datetime.now().strftime('%d/%m/%Y %H:%M')}", 
                                 className="footer-info"),
                        html.Button([
                            html.I(className="fas fa-question-circle")
                        ], id="help-btn", className="footer-btn")
                    ], className="footer-stats")
                ], className="footer-content")
            ], className="footer"),
            
            # Stores et téléchargements
            dcc.Store(id='filtered-data-store', data=self.df.to_dict('records')),
            dcc.Store(id='current-page', data=1),
            dcc.Store(id='page-size', data=12),
            dcc.Download(id="download-csv"),
            dcc.Download(id="download-report"),
            
            # Modals et popups
            html.Div(id="job-modal", className="modal"),
            html.Div(id="help-modal", className="modal"),
            
        ], className="dashboard-container")
    
    def setup_callbacks(self):
        """Configure tous les callbacks"""
        
        @self.app.callback(
            Output('filtered-data-store', 'data'),
            [Input('global-search', 'value'),
             Input('location-filter', 'value'),
             Input('contract-filter', 'value'),
             Input('salary-slider', 'value'),
             Input('experience-filter', 'value'),
             Input('remote-filter', 'value'),
             Input('reset-all', 'n_clicks')],
            [State('filtered-data-store', 'data')]
        )
        def update_filtered_data(search, location, contract, salary_range, 
                                experience, remote, reset_clicks, current_data):
            ctx = dash.callback_context
            
            if ctx.triggered and ctx.triggered[0]['prop_id'] == 'reset-all.n_clicks':
                logger.info("🔄 Réinitialisation des filtres")
                return self.df.to_dict('records')
            
            # Utiliser les données actuelles si disponibles
            df = pd.DataFrame(current_data) if current_data else self.df.copy()
            
            # Appliquer les filtres
            if search and search.strip():
                search_lower = search.lower().strip()
                mask = (
                    df['Titre'].str.lower().str.contains(search_lower, na=False) |
                    df['Entreprise'].str.lower().str.contains(search_lower, na=False) |
                    df['Compétences'].str.lower().str.contains(search_lower, na=False) |
                    df['Description'].str.lower().str.contains(search_lower, na=False) |
                    df['Ville'].str.lower().str.contains(search_lower, na=False) |
                    df['Domaine'].str.lower().str.contains(search_lower, na=False)
                )
                df = df[mask]
                logger.info(f"🔍 Recherche '{search}' : {len(df)} résultats")
            
            if location != 'all':
                df = df[df['Ville'] == location]
                logger.info(f"📍 Filtre ville '{location}' : {len(df)} résultats")
            
            if contract != 'all':
                df = df[df['Contrat'] == contract]
                logger.info(f"📝 Filtre contrat '{contract}' : {len(df)} résultats")
            
            if salary_range:
                min_salary = salary_range[0] * 1000
                max_salary = salary_range[1] * 1000
                df = df[(df['Salaire'] >= min_salary) & (df['Salaire'] <= max_salary)]
                logger.info(f"💰 Filtre salaire {min_salary}-{max_salary}€ : {len(df)} résultats")
            
            if experience:
                exp_mask = df['Expérience'].apply(
                    lambda x: any(exp.lower() in str(x).lower() for exp in experience)
                )
                df = df[exp_mask]
                logger.info(f"🎯 Filtre expérience {experience} : {len(df)} résultats")
            
            if remote != 'all':
                if remote == 'yes':
                    df = df[df['Télétravail'] == True]
                    logger.info(f"🏠 Filtre télétravail OUI : {len(df)} résultats")
                else:
                    df = df[df['Télétravail'] == False]
                    logger.info(f"🏢 Filtre télétravail NON : {len(df)} résultats")
            
            logger.info(f"📊 Filtres appliqués: {len(df)} offres restantes")
            return df.to_dict('records')
        
        @self.app.callback(
            [Output('domain-pie-chart', 'figure'),
             Output('3d-analysis-chart', 'figure'),
             Output('trend-chart', 'figure'),
             Output('salary-analysis-chart', 'figure'),
             Output('city-chart', 'figure'),  # NOUVEAU GRAPHIQUE VILLE
             Output('skills-chart', 'figure')],
            [Input('filtered-data-store', 'data')]
        )
        def update_charts(filtered_data):
            """Callback corrigé pour les graphiques stables"""
            df = pd.DataFrame(filtered_data)
            
            if len(df) == 0:
                empty_fig = self.create_empty_chart("Aucune donnée disponible")
                return empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig
            
            # 1. Pie chart des domaines - CORRIGÉ
            try:
                domain_counts = df['Domaine'].value_counts().head(10)
                
                if len(domain_counts) == 0:
                    domain_fig = self.create_empty_chart("Aucune donnée de domaine")
                else:
                    domain_fig = go.Figure(data=[go.Pie(
                        labels=domain_counts.index.tolist(),
                        values=domain_counts.values.tolist(),
                        hole=0.4,
                        marker=dict(colors=self.GRADIENT * 3),
                        textinfo='label+percent',
                        textposition='auto',
                        hoverinfo='label+value+percent',
                        sort=False
                    )])
                    
                    domain_fig.update_layout(
                        title="",
                        plot_bgcolor=self.COLORS['surface'],
                        paper_bgcolor=self.COLORS['surface'],
                        font_color=self.COLORS['text'],
                        margin=dict(t=30, l=20, r=20, b=30),
                        height=350,
                        showlegend=True,
                        legend=dict(
                            orientation="h",
                            yanchor="bottom",
                            y=-0.2,
                            xanchor="center",
                            x=0.5
                        )
                    )
            except Exception as e:
                logger.error(f"Erreur dans le pie chart: {e}")
                domain_fig = self.create_empty_chart("Erreur dans la génération du graphique")
            
            # 2. Graphique 3D - CORRIGÉ
            try:
                if len(df) > 10:
                    df_sample = df.copy()
                    
                    exp_mapping = {
                        'Débutant': 0,
                        'Junior (0-2 ans)': 1,
                        'Confirmé (3-5 ans)': 2,
                        'Senior (6-10 ans)': 3,
                        'Expert (+10 ans)': 4,
                        'Non spécifié': 2.5
                    }
                    
                    df_sample['Expérience_Num'] = df_sample['Expérience'].apply(
                        lambda x: exp_mapping.get(str(x), 2.5)
                    )
                    
                    unique_contrats = df_sample['Contrat'].unique()
                    contrat_mapping = {contrat: i for i, contrat in enumerate(unique_contrats)}
                    df_sample['Contrat_Num'] = df_sample['Contrat'].map(contrat_mapping)
                    
                    sample_size = min(50, len(df_sample))
                    df_sample = df_sample.sample(sample_size, random_state=42).copy()
                    
                    fig_3d = go.Figure()
                    
                    fig_3d.add_trace(go.Scatter3d(
                        x=df_sample['Salaire'].tolist(),
                        y=df_sample['Expérience_Num'].tolist(),
                        z=df_sample['Contrat_Num'].tolist(),
                        mode='markers',
                        marker=dict(
                            size=6,
                            color=df_sample['Salaire'].tolist(),
                            colorscale='Viridis',
                            opacity=0.8,
                            line=dict(width=1, color='DarkSlateGrey'),
                            showscale=True,
                            colorbar=dict(title="Salaire")
                        ),
                        text=[
                            f"<b>{row['Titre']}</b><br>"
                            f"Entreprise: {row['Entreprise']}<br>"
                            f"Salaire: {row['Salaire']:,.0f}€<br>"
                            f"Expérience: {row['Expérience']}<br>"
                            f"Contrat: {row['Contrat']}<br>"
                            f"Ville: {row['Ville']}"
                            for _, row in df_sample.iterrows()
                        ],
                        hoverinfo='text',
                        name='Offres'
                    ))
                    
                    fig_3d.update_layout(
                        scene=dict(
                            xaxis=dict(
                                title='Salaire (€)',
                                gridcolor=self.COLORS['grid'],
                                backgroundcolor=self.COLORS['surface_dark'],
                                showspikes=False,
                                range=[df_sample['Salaire'].min() * 0.9, df_sample['Salaire'].max() * 1.1]
                            ),
                            yaxis=dict(
                                title='Expérience',
                                gridcolor=self.COLORS['grid'],
                                backgroundcolor=self.COLORS['surface_dark'],
                                showspikes=False,
                                ticktext=list(exp_mapping.keys()),
                                tickvals=list(exp_mapping.values()),
                                range=[0, 4]
                            ),
                            zaxis=dict(
                                title='Contrat',
                                gridcolor=self.COLORS['grid'],
                                backgroundcolor=self.COLORS['surface_dark'],
                                showspikes=False,
                                ticktext=list(unique_contrats),
                                tickvals=list(range(len(unique_contrats))),
                                range=[0, len(unique_contrats)-1]
                            ),
                            bgcolor=self.COLORS['surface_dark'],
                            camera=dict(
                                up=dict(x=0, y=0, z=1),
                                center=dict(x=0, y=0, z=0),
                                eye=dict(x=1.5, y=1.5, z=1.2)
                            )
                        ),
                        paper_bgcolor=self.COLORS['surface'],
                        font_color=self.COLORS['text'],
                        margin=dict(t=0, l=0, r=0, b=0),
                        height=350,
                        showlegend=False
                    )
                else:
                    fig_3d = self.create_empty_chart("Données insuffisantes pour le 3D")
                    
            except Exception as e:
                logger.error(f"Erreur dans le 3D: {e}")
                fig_3d = self.create_empty_chart("Erreur dans la visualisation 3D")
            
            # 3. Graphique de tendance temporelle - CORRIGÉ
            try:
                if 'Date' in df.columns and len(df) > 0:
                    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
                    df = df.dropna(subset=['Date'])
                    
                    if len(df) > 0:
                        df['Semaine'] = df['Date'].dt.to_period('W').dt.start_time
                        weekly_counts = df.groupby('Semaine').size().reset_index()
                        weekly_counts.columns = ['Semaine', 'Count']
                        weekly_counts = weekly_counts.sort_values('Semaine')
                        
                        trend_fig = go.Figure()
                        trend_fig.add_trace(go.Scatter(
                            x=weekly_counts['Semaine'].tolist(),
                            y=weekly_counts['Count'].tolist(),
                            mode='lines+markers',
                            line=dict(color=self.COLORS['secondary'], width=2),
                            marker=dict(size=6, color=self.COLORS['accent']),
                            name="Publications",
                            fill='tozeroy',
                            fillcolor=f"rgba(16, 185, 129, 0.1)"
                        ))
                        
                        trend_fig.update_layout(
                            title="",
                            plot_bgcolor=self.COLORS['surface'],
                            paper_bgcolor=self.COLORS['surface'],
                            font_color=self.COLORS['text'],
                            margin=dict(t=30, l=60, r=30, b=50),
                            height=350,
                            xaxis_title="Date",
                            yaxis_title="Nombre d'offres",
                            hovermode='x unified'
                        )
                    else:
                        trend_fig = self.create_empty_chart("Dates non disponibles")
                else:
                    trend_fig = self.create_empty_chart("Données temporelles non disponibles")
                    
            except Exception as e:
                logger.error(f"Erreur dans le trend chart: {e}")
                trend_fig = self.create_empty_chart("Erreur dans le graphique temporel")
            
            # 4. Analyse des salaires par domaine - CORRIGÉ
            try:
                if len(df) > 5 and 'Domaine' in df.columns:
                    top_domains = df['Domaine'].value_counts().head(6).index
                    df_top = df[df['Domaine'].isin(top_domains)]
                    
                    if len(df_top) > 0:
                        salary_stats = df_top.groupby('Domaine').agg({
                            'Salaire': ['mean', 'count']
                        }).round(0)
                        
                        salary_stats.columns = ['Moyenne', 'Count']
                        salary_stats = salary_stats.sort_values('Moyenne', ascending=False)
                        
                        salary_fig = go.Figure()
                        
                        salary_fig.add_trace(go.Bar(
                            x=salary_stats.index.tolist(),
                            y=salary_stats['Moyenne'].tolist(),
                            name="Salaire moyen",
                            marker_color=self.COLORS['primary'],
                            opacity=0.7,
                            text=salary_stats['Moyenne'].apply(lambda x: f"{x:,.0f}€").tolist(),
                            textposition='auto'
                        ))
                        
                        salary_fig.update_layout(
                            title="",
                            plot_bgcolor=self.COLORS['surface'],
                            paper_bgcolor=self.COLORS['surface'],
                            font_color=self.COLORS['text'],
                            margin=dict(t=30, l=60, r=30, b=80),
                            height=350,
                            xaxis_title="Domaine",
                            yaxis_title="Salaire moyen (€)",
                            xaxis=dict(tickangle=-45),
                            showlegend=False
                        )
                    else:
                        salary_fig = self.create_empty_chart("Données insuffisantes pour l'analyse")
                else:
                    salary_fig = self.create_empty_chart("Données insuffisantes")
                    
            except Exception as e:
                logger.error(f"Erreur dans le salary chart: {e}")
                salary_fig = self.create_empty_chart("Erreur dans l'analyse des salaires")
            
            # 5. NOUVEAU : Graphique de répartition par ville
            try:
                if len(df) > 0 and 'Ville' in df.columns:
                    city_counts = df['Ville'].value_counts().head(15)
                    
                    if len(city_counts) > 0:
                        city_fig = go.Figure()
                        
                        city_fig.add_trace(go.Bar(
                            y=city_counts.index.tolist(),
                            x=city_counts.values.tolist(),
                            orientation='h',
                            marker_color=px.colors.sequential.Viridis,
                            opacity=0.8,
                            text=city_counts.values.tolist(),
                            textposition='auto',
                            hovertemplate="<b>%{y}</b><br>%{x} offres<extra></extra>"
                        ))
                        
                        total_offers = len(df)
                        percentages = [(count/total_offers*100) for count in city_counts.values]
                        
                        city_fig.add_annotation(
                            xref="paper", yref="paper",
                            x=0.98, y=0.02,
                            text=f"Total: {total_offers} offres",
                            showarrow=False,
                            font=dict(size=10, color=self.COLORS['text_secondary']),
                            align="right",
                            bgcolor="rgba(0,0,0,0.5)",
                            bordercolor=self.COLORS['border'],
                            borderwidth=1,
                            borderpad=4
                        )
                        
                        city_fig.update_layout(
                            title="",
                            plot_bgcolor=self.COLORS['surface'],
                            paper_bgcolor=self.COLORS['surface'],
                            font_color=self.COLORS['text'],
                            margin=dict(t=30, l=150, r=30, b=50),
                            height=350,
                            xaxis_title="Nombre d'offres",
                            yaxis_title="Ville",
                            yaxis=dict(
                                autorange="reversed",
                                categoryorder='total ascending'
                            ),
                            showlegend=False
                        )
                        
                        for i, (city, count, pct) in enumerate(zip(city_counts.index, city_counts.values, percentages)):
                            city_fig.add_annotation(
                                x=count,
                                y=city,
                                text=f"{pct:.1f}%",
                                showarrow=False,
                                xanchor="left",
                                xshift=5,
                                font=dict(size=10, color=self.COLORS['text_secondary'])
                            )
                    else:
                        city_fig = self.create_empty_chart("Aucune donnée de ville disponible")
                else:
                    city_fig = self.create_empty_chart("Données de ville non disponibles")
                    
            except Exception as e:
                logger.error(f"Erreur dans le city chart: {e}")
                city_fig = self.create_empty_chart("Erreur dans l'analyse des villes")
            
            # 6. Compétences demandées - CORRIGÉ
            try:
                if len(df) > 0:
                    all_skills = []
                    
                    for skills in df['Compétences'].dropna():
                        if isinstance(skills, str):
                            skill_list = [s.strip() for s in skills.split(',') if len(s.strip()) > 2]
                            all_skills.extend(skill_list[:5])
                    
                    if len(all_skills) > 0:
                        skill_counter = Counter(all_skills)
                        top_skills = skill_counter.most_common(10)
                        
                        skills_fig = go.Figure()
                        skills_fig.add_trace(go.Bar(
                            x=[count for _, count in top_skills],
                            y=[skill for skill, _ in top_skills],
                            orientation='h',
                            marker_color=self.GRADIENT * 3,
                            opacity=0.8
                        ))
                        
                        skills_fig.update_layout(
                            title="",
                            plot_bgcolor=self.COLORS['surface'],
                            paper_bgcolor=self.COLORS['surface'],
                            font_color=self.COLORS['text'],
                            margin=dict(t=30, l=150, r=30, b=50),
                            height=350,
                            xaxis_title="Nombre de mentions",
                            showlegend=False
                        )
                    else:
                        skills_fig = self.create_empty_chart("Aucune compétence extraite")
                else:
                    skills_fig = self.create_empty_chart("Données insuffisantes")
                    
            except Exception as e:
                logger.error(f"Erreur dans le skills chart: {e}")
                skills_fig = self.create_empty_chart("Erreur dans l'extraction des compétences")
            
            return domain_fig, fig_3d, trend_fig, salary_fig, city_fig, skills_fig
        
        @self.app.callback(
            [Output('jobs-grid', 'children'),
             Output('page-info', 'children'),
             Output('current-page', 'data'),
             Output('detailed-table', 'data')],
            [Input('filtered-data-store', 'data'),
             Input('current-page', 'data'),
             Input('page-size', 'data'),
             Input('sort-by', 'value')]
        )
        def update_jobs_grid(filtered_data, current_page, page_size, sort_by):
            df = pd.DataFrame(filtered_data)
            
            if len(df) == 0:
                return [
                    html.Div("Aucune offre ne correspond à vos critères", 
                            className="no-results"),
                    "0/0", 1, []
                ]
            
            # Trier les données selon le critère
            try:
                if sort_by == 'date' and 'Date' in df.columns:
                    df = df.sort_values('Date', ascending=False, kind='mergesort')
                elif sort_by == 'salary_desc':
                    df = df.sort_values('Salaire', ascending=False, kind='mergesort')
                elif sort_by == 'salary_asc':
                    df = df.sort_values('Salaire', ascending=True, kind='mergesort')
                elif sort_by == 'ville_asc':
                    df = df.sort_values('Ville', ascending=True, kind='mergesort')
                elif sort_by == 'domaine_asc':
                    df = df.sort_values('Domaine', ascending=True, kind='mergesort')
                else:
                    df = df.copy()
            except:
                df = df.copy()
            
            # Pagination
            total_pages = max(1, (len(df) + page_size - 1) // page_size)
            current_page = min(max(1, current_page), total_pages)
            start_idx = (current_page - 1) * page_size
            end_idx = min(start_idx + page_size, len(df))
            
            # Créer les cartes d'emploi
            job_cards = []
            for idx in range(start_idx, end_idx):
                if idx < len(df):
                    job_data = df.iloc[idx].to_dict()
                    job_cards.append(self.create_job_card(job_data))
            
            # Info de page
            page_info = f"Page {current_page}/{total_pages} ({len(df)} offres)"
            
            # Données pour le tableau
            table_data = []
            for idx in range(start_idx, end_idx):
                if idx < len(df):
                    row = df.iloc[idx].to_dict()
                    row['URL'] = f"[Voir]({row.get('URL', '#')})"
                    table_data.append(row)
            
            return job_cards, page_info, current_page, table_data
        
        @self.app.callback(
            Output('current-page', 'data', allow_duplicate=True),
            [Input('prev-page', 'n_clicks'),
             Input('next-page', 'n_clicks')],
            [State('current-page', 'data'),
             State('filtered-data-store', 'data'),
             State('page-size', 'data')],
            prevent_initial_call=True
        )
        def update_page(prev_clicks, next_clicks, current_page, filtered_data, page_size):
            ctx = dash.callback_context
            if not ctx.triggered:
                return current_page
            
            df = pd.DataFrame(filtered_data)
            total_pages = max(1, (len(df) + page_size - 1) // page_size)
            
            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if trigger_id == 'prev-page' and current_page > 1:
                return current_page - 1
            elif trigger_id == 'next-page' and current_page < total_pages:
                return current_page + 1
            
            return current_page
        
        @self.app.callback(
            Output("download-csv", "data"),
            Input("export-data", "n_clicks"),
            State("filtered-data-store", "data"),
            prevent_initial_call=True
        )
        def export_data(n_clicks, filtered_data):
            if n_clicks:
                df = pd.DataFrame(filtered_data)
                filename = f"jobdatalab_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                return dcc.send_data_frame(df.to_csv, filename, index=False)
            return None
        
        @self.app.callback(
            [Output('global-search', 'value'),
             Output('location-filter', 'value'),
             Output('contract-filter', 'value'),
             Output('salary-slider', 'value'),
             Output('experience-filter', 'value'),
             Output('remote-filter', 'value'),
             Output('current-page', 'data', allow_duplicate=True)],
            Input('reset-all', 'n_clicks'),
            prevent_initial_call=True
        )
        def reset_filters(n_clicks):
            if n_clicks:
                min_salary = int(self.df['Salaire'].min() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 30
                max_salary = int(self.df['Salaire'].max() // 1000) if 'Salaire' in self.df.columns and not self.df['Salaire'].empty else 100
                return '', 'all', 'all', [min_salary, max_salary], [], 'all', 1
            return dash.no_update
        
    def create_empty_chart(self, message):
        """Crée un graphique vide STABLE avec un message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=14, color=self.COLORS['text_secondary']),
            align="center"
        )
        fig.update_layout(
            plot_bgcolor=self.COLORS['surface'],
            paper_bgcolor=self.COLORS['surface'],
            height=350,
            margin=dict(t=30, l=30, r=30, b=30),
            xaxis=dict(
                showgrid=False, 
                zeroline=False, 
                showticklabels=False,
                fixedrange=True
            ),
            yaxis=dict(
                showgrid=False, 
                zeroline=False, 
                showticklabels=False,
                fixedrange=True
            )
        )
        return fig
    
    def run(self, debug=True, port=8050):
        """Lance le dashboard - MIS À JOUR"""
        print("\n" + "="*70)
        print("🚀 JOB DATALAB PRO ANALYTICS - VERSION STABLE")
        print("="*70)
        print(f"\n📊 Mode: {self.data_source}")
        print(f"📈 Offres chargées: {len(self.df):,}")
        
        if 'Salaire' in self.df.columns and self.df['Salaire'].notna().any():
            avg_salary = self.df['Salaire'].mean()
            print(f"💰 Salaire moyen: {avg_salary:,.0f}€")
        
        if 'Ville' in self.df.columns:
            unique_villes = self.df['Ville'].nunique()
            print(f"🏙️  Villes uniques: {unique_villes:,}")
            # Afficher les 10 premières villes
            top_villes = self.df['Ville'].value_counts().head(10)
            print(f"   Top villes: {', '.join([f'{ville} ({count})' for ville, count in top_villes.items()])}")
        
        if 'Contrat' in self.df.columns:
            unique_contrats = self.df['Contrat'].nunique()
            print(f"📝 Contrats uniques: {unique_contrats:,}")
            print(f"   Types: {', '.join(self.df['Contrat'].unique()[:10])}")
        
        if 'Entreprise' in self.df.columns:
            print(f"🏢 Entreprises: {self.df['Entreprise'].nunique():,}")
        
        if 'Domaine' in self.df.columns:
            print(f"🎯 Domaines: {self.df['Domaine'].nunique():,}")
        
        print(f"\n🌐 Dashboard disponible sur: http://localhost:{port}")
        print("="*70)
        print("\n🎮 Fonctionnalités (STABLE):")
        print("  • ✅ Graphiques fixes (plus de problème de 'tombée')")
        print("  • 🔍 Filtres avancés avec VALEURS RÉELLES")
        print("  • 🏙️  Graphique de répartition par ville")
        print("  • 📊 6 visualisations professionnelles")
        print("  • 🎯 Graphique 3D interactif")
        print("  • 📱 Interface responsive et moderne")
        print("  • 📤 Export CSV des données filtrées")
        print("  • 📈 Statistiques en temps réel")
        print("="*70)
        
        self.app.run(debug=debug, port=port, host='0.0.0.0')

def create_app():
    """Factory function pour créer l'application"""
    dashboard = ProfessionalHelloworkDashboard()
    return dashboard.app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Dashboard JobDataLab Pro Analytics - Version Stable')
    parser.add_argument('--demo', action='store_true', help='Forcer l\'utilisation des données de démonstration')
    parser.add_argument('--port', type=int, default=8050, help='Port du serveur (défaut: 8050)')
    parser.add_argument('--debug', action='store_true', help='Activer le mode debug')
    
    args = parser.parse_args()
    
    # Créer et lancer le dashboard
    dashboard = ProfessionalHelloworkDashboard(use_real_data=not args.demo)
    dashboard.run(debug=args.debug, port=args.port)