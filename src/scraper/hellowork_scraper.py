"""
Scraper professionnel pour Hellowork - Version refactorisée
"""
import json
import time
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging
import re

from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.scraper.config import ScraperConfig
from data.models.offer import JobOffer
from .parsers.json_ld_parser import JsonLdParser
from .parsers.html_parser import HtmlParser
from .driver_manager import DriverManager

logger = logging.getLogger(__name__)

class HelloworkProScraper:
    """Scraper principal pour Hellowork"""
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        if config is None:
            raise ValueError("ScraperConfig est obligatoire (chargée depuis JSON)")
        self.config = config
        self.driver_manager = DriverManager(self.config)
        self.driver = None
        self.wait = None
        self.offers: List[JobOffer] = []
    
    def start(self):
        """Démarre le scraper"""
        print("="*60)
        print("🚀 SCRAPING HELLOWORK PRO")
        print("="*60)
        
        self.driver = self.driver_manager.setup()
        self.wait = self.driver_manager.wait
        return self
    
    def search_offers(self, keyword: str, location: str) -> List[str]:

        print(f"\n🔍 Recherche: '{keyword}' à '{location if location else 'France'}'")
        
        urls = []
        
        for page in range(1, self.config.max_pages + 1):
            page_urls = self._search_page(keyword, location, page)
            if page_urls:
                urls.extend(page_urls)
            
            print(f"  Page {page}: {len(page_urls)} URLs trouvées")
            
            # VÉRIFIEZ CETTE LIGNE : utilise bien self.config
            if len(urls) >= self.config.max_offers_per_search:
                print(f"  ⏹️  Limite atteinte ({self.config.max_offers_per_search} URLs)")
                break
        
        # Limiter strictement au max_offers_per_search
        urls = urls[:self.config.max_offers_per_search]
        
        print(f"  → Total URLs uniques: {len(urls)}")
        return urls
    
    def _search_page(self, keyword: str, location: str, page: int) -> List[str]:
        """Scrape une page de résultats"""
        try:
            url = self._build_search_url(keyword, location, page)
            print(f"  📄 Chargement: {url}")
            
            self.driver.get(url)
            time.sleep(self.config.delay)
            
            # Accepter les cookies sur la première page
            if page == 1:
                self.driver_manager.accept_cookies()
                time.sleep(1)
            
            # Extraire les URLs
            return self._extract_offer_urls()
            
        except TimeoutException:
            print(f"  ⚠️ Timeout page {page}")
            return []
        except Exception as e:
            print(f"  ❌ Erreur page {page}: {str(e)[:100]}")
            return []
    
    def _build_search_url(self, keyword: str, location: str, page: int) -> str:
        """Construit l'URL de recherche"""
        import urllib.parse
        
        base_url = "https://www.hellowork.com/fr-fr/emploi/recherche.html"
        
        params = {
            'k': keyword,
            'l': location,
            'st': 'relevance',
            'ray': '20',
            'd': 'all',
            'p': str(page)
        }
        
        # Filtrer les paramètres vides
        params = {k: v for k, v in params.items() if v and str(v).strip()}
        query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
        
        return f"{base_url}?{query}"
    
    def _extract_offer_urls(self) -> List[str]:
        """Extrait les URLs des offres d'une page"""
        urls = []
        
        try:
            # Chercher tous les liens
            links = self.driver.find_elements(By.TAG_NAME, "a")
            
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if href:
                        # Normaliser l'URL
                        if href.startswith("/"):
                            href = "https://www.hellowork.com" + href
                        
                        # Vérifier si c'est une URL d'offre
                        if "/emplois/" in href and href.endswith(".html"):
                            # S'assurer que c'est une URL complète
                            if not href.startswith("http"):
                                href = "https://www.hellowork.com" + href
                            urls.append(href)
                except:
                    continue
            
            # Chercher aussi dans les éléments avec data-testid ou classes spécifiques
            selectors = [
                "[data-testid*='job']",
                ".job-card",
                ".offer-link",
                "[href*='/emplois/']"
            ]
            
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        try:
                            href = elem.get_attribute("href")
                            if href and "/emplois/" in href:
                                if href.startswith("/"):
                                    href = "https://www.hellowork.com" + href
                                if href not in urls:
                                    urls.append(href)
                        except:
                            continue
                except:
                    continue
            
            # Dédupliquer
            unique_urls = []
            seen = set()
            for url in urls:
                if url and url not in seen:
                    seen.add(url)
                    unique_urls.append(url)
            
            return unique_urls
            
        except Exception as e:
            print(f"    ⚠️ Erreur extraction URLs: {str(e)[:100]}")
            return []
    
    def scrape_offer(self, url: str, keyword: str, location: str) -> Optional[JobOffer]:
        """Scrape une offre individuelle"""
        print(f"  📄 Scraping: {url[:80]}...")
        
        try:
            # Charger la page
            self.driver.get(url)
            time.sleep(self.config.delay)
            
            # 1. Essayer d'extraire JSON-LD
            json_ld_offer = self._extract_json_ld()
            
            # 2. Extraire depuis HTML (fallback)
            html_parser = HtmlParser(self.driver)
            html_data = html_parser.extract_data()
            html_offer = JobOffer.from_dict(html_data) if html_data else None
            
            # 3. Fusionner les données
            if json_ld_offer and html_offer:
                offer = self._merge_offers(json_ld_offer, html_offer)
            elif json_ld_offer:
                offer = json_ld_offer
            elif html_offer:
                offer = html_offer
            else:
                print(f"    ⚠️ Aucune donnée extraite de l'offre")
                return None
            
            # 4. Ajouter les métadonnées
            if offer:
                offer.url = url
                offer.search_keyword = keyword
                offer.search_location = location
                
                # Extraire l'ID depuis l'URL
                match = re.search(r'/emplois/(\d+)\.html', url)
                if match:
                    offer.source_id = match.group(1)
                else:
                    # Essayer d'extraire de l'URL
                    parts = url.split('/')
                    for part in parts:
                        if part.isdigit() and len(part) > 5:
                            offer.source_id = part
                            break
            
            return offer
            
        except TimeoutException:
            print(f"    ⚠️ Timeout lors du chargement de l'offre")
            return None
        except Exception as e:
            print(f"    ❌ Erreur scraping offre: {str(e)[:100]}")
            logger.error(f"Erreur scraping offre {url}: {e}", exc_info=True)
            return None
    
    def _extract_json_ld(self) -> Optional[JobOffer]:
        """Extrait et parse les données JSON-LD"""
        try:
            # Chercher les scripts JSON-LD
            scripts = self.driver.find_elements(
                By.CSS_SELECTOR, 
                'script[type="application/ld+json"]'
            )
            
            if not scripts:
                # Essayer une recherche plus large
                scripts = self.driver.find_elements(By.TAG_NAME, "script")
            
            for script in scripts:
                try:
                    json_text = script.get_attribute("innerHTML")
                    if not json_text:
                        continue
                    
                    # Nettoyer le JSON si nécessaire
                    json_text = json_text.strip()
                    
                    # Vérifier si c'est du JSON
                    if not json_text or json_text[0] not in ('{', '['):
                        continue
                    
                    try:
                        data = json.loads(json_text)
                    except json.JSONDecodeError:
                        # Essayer de nettoyer le JSON
                        # Enlever les commentaires JS
                        lines = json_text.split('\n')
                        cleaned_lines = []
                        for line in lines:
                            line = line.strip()
                            if line and not line.startswith('//'):
                                cleaned_lines.append(line)
                        cleaned_text = '\n'.join(cleaned_lines)
                        
                        # Essayer de réparer les JSON malformés
                        cleaned_text = cleaned_text.replace("'", '"')
                        cleaned_text = re.sub(r',\s*}', '}', cleaned_text)
                        cleaned_text = re.sub(r',\s*]', ']', cleaned_text)
                        
                        try:
                            data = json.loads(cleaned_text)
                        except:
                            # Essayer d'extraire le premier objet JSON
                            match = re.search(r'\{.*\}', cleaned_text, re.DOTALL)
                            if match:
                                try:
                                    data = json.loads(match.group())
                                except:
                                    continue
                            else:
                                continue
                    
                    # Vérifier si c'est un JobPosting
                    if isinstance(data, dict) and data.get("@type") == "JobPosting":
                        # Parser les données JSON-LD
                        offer = JsonLdParser.parse_json_ld(data)
                        if offer and offer.title:
                            return offer
                    elif isinstance(data, list):
                        # Chercher un JobPosting dans la liste
                        for item in data:
                            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                                offer = JsonLdParser.parse_json_ld(item)
                                if offer and offer.title:
                                    return offer
                            
                except Exception as e:
                    logger.debug(f"Erreur parsing script: {e}")
                    continue
        
        except Exception as e:
            print(f"    ⚠️ Erreur extraction JSON-LD: {str(e)[:100]}")
            logger.debug(f"Erreur extraction JSON-LD: {e}")
        
        return None
    
    def _merge_offers(self, json_offer: JobOffer, html_offer: JobOffer) -> JobOffer:
        """Fusionne deux offres"""
        # Priorité: JSON-LD, puis HTML
        
        if not json_offer:
            return html_offer
        
        if not html_offer:
            return json_offer
        
        # Créer une nouvelle offre
        merged = JobOffer()
        
        # Liste des attributs à fusionner
        attributes = [
            'title', 'company', 'location', 'description',
            'contract_type', 'industry', 'work_mode', 'experience_required',
            'education_level', 'skills', 'salary_min', 'salary_max',
            'salary_unit', 'source_id'
        ]
        
        # Fusionner les attributs
        for attr in attributes:
            if hasattr(json_offer, attr) and hasattr(html_offer, attr):
                json_value = getattr(json_offer, attr)
                html_value = getattr(html_offer, attr)
                
                # Priorité au JSON-LD s'il a une valeur
                if json_value and str(json_value).strip():
                    setattr(merged, attr, json_value)
                elif html_value and str(html_value).strip():
                    setattr(merged, attr, html_value)
        
        # Copier les autres attributs de json_offer
        for attr in vars(json_offer):
            if not hasattr(merged, attr) or not getattr(merged, attr):
                json_value = getattr(json_offer, attr)
                if json_value:
                    setattr(merged, attr, json_value)
        
        # Compléter avec html_offer si manquant
        for attr in vars(html_offer):
            if not hasattr(merged, attr) or not getattr(merged, attr):
                html_value = getattr(html_offer, attr)
                if html_value:
                    setattr(merged, attr, html_value)
        
        return merged
    
    def run(self) -> pd.DataFrame:
        """Exécute le scraping complet"""
        try:
            self.start()

            # Vérifier que le driver est initialisé
            if not self.driver:
                print("❌ Échec de l'initialisation du driver")
                return pd.DataFrame()

            # Fallback si keywords ou locations sont vides
            keywords = self.config.keywords if self.config.keywords else [""]
            locations = self.config.locations if self.config.locations else ["France"]

            total_searches = len(keywords) * len(locations)
            current_search = 0

            stop_all = False  # permet de sortir des deux boucles

            for keyword in keywords:
                if stop_all:
                    break

                for location in locations:
                    current_search += 1
                    print(f"\n📊 Recherche {current_search}/{total_searches}")

                    if len(self.offers) >= self.config.max_total_offers:
                        print(f"⏹️  Limite totale atteinte ({self.config.max_total_offers} offres)")
                        stop_all = True
                        break

                    # Chercher les URLs
                    urls = self.search_offers(keyword, location)

                    if not urls:
                        print(f"  ℹ️  Aucune URL trouvée pour '{keyword or 'ALL'}' à '{location}'")
                        continue

                    # Scraper chaque offre
                    successful_scrapes = 0
                    for i, url in enumerate(urls):
                        if len(self.offers) >= self.config.max_total_offers:
                            print("  ⏹️  Limite totale atteinte")
                            stop_all = True
                            break

                        offer = self.scrape_offer(url, keyword, location)

                        if offer and offer.title:
                            self.offers.append(offer)
                            successful_scrapes += 1
                            print(f"    ✅ {i+1}/{len(urls)}: {offer.title[:50]}...")
                        else:
                            print(f"    ❌ {i+1}/{len(urls)}: Échec du scraping")

                        # Pause entre les offres
                        time.sleep(max(1, self.config.delay - 1))

                    print(f"  → {successful_scrapes}/{len(urls)} offres scrapées avec succès")

                    # Pause entre les recherches
                    if current_search < total_searches and not stop_all:
                        time.sleep(self.config.delay)

            print(f"\n🎉 {len(self.offers)} offres collectées!")

            # Convertir en DataFrame
            if self.offers:
                df = self._offers_to_dataframe()
                self._save_results(df)
                self._show_stats(df)
                return df

            print("\n⚠️ Aucune offre collectée")
            print("➡️ Suggestions:")
            print("   - Vérifiez votre connexion internet")
            print("   - Essayez avec headless=False pour voir ce qui se passe")
            print("   - Modifiez les paramètres dans config/scraper_config.json")
            return pd.DataFrame()

        except KeyboardInterrupt:
            print("\n\n⏹️  Scraping interrompu par l'utilisateur")
            if self.offers:
                df = self._offers_to_dataframe()
                self._save_results(df)
                return df
            return pd.DataFrame()

        except Exception as e:
            print(f"\n❌ Erreur lors du scraping: {str(e)[:200]}")
            logger.error(f"Erreur lors du scraping: {e}", exc_info=True)

            if self.offers:
                print("💾 Sauvegarde des offres collectées jusqu'à présent...")
                df = self._offers_to_dataframe()
                self._save_results(df)
                return df

            return pd.DataFrame()

        finally:
            if self.driver_manager:
                self.driver_manager.close()

    
    def _offers_to_dataframe(self) -> pd.DataFrame:
        """Convertit les offres en DataFrame"""
        try:
            data = []
            for offer in self.offers:
                try:
                    offer_dict = offer.to_dict()
                    data.append(offer_dict)
                except Exception as e:
                    logger.error(f"Erreur conversion offre en dict: {e}")
                    continue
            
            if data:
                df = pd.DataFrame(data)
                
                # Réorganiser les colonnes pour une meilleure lisibilité
                preferred_order = [
                    'titre', 'entreprise', 'lieu', 'contrat_type',
                    'experience_requise', 'niveau_etudes', 'competences',
                    'salaire_min', 'salaire_max', 'salaire_unite',
                    'description', 'industrie', 'url', 'source_id',
                    'date_publication', 'date_scraping', 'source',
                    'recherche_keyword', 'recherche_location', 'id'
                ]
                
                # Garder seulement les colonnes qui existent
                existing_cols = [col for col in preferred_order if col in df.columns]
                other_cols = [col for col in df.columns if col not in preferred_order]
                
                df = df[existing_cols + other_cols]
                return df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            print(f"❌ Erreur conversion en DataFrame: {e}")
            return pd.DataFrame()
    
    def _save_results(self, df: pd.DataFrame):
        """Sauvegarde les résultats"""
        try:
            if df.empty:
                print("⚠️ Aucune donnée à sauvegarder")
                return
            
            # Créer le répertoire
            output_dir = Path(self.config.data_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Générer un nom de fichier avec timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Sauvegarder en CSV
            csv_path = output_dir / f"hellowork_offres_{timestamp}.csv"
            try:
                df.to_csv(csv_path, index=False, encoding='utf-8', sep=';')
                print(f"   • CSV: {csv_path}")
            except Exception as e:
                print(f"   ❌ Erreur sauvegarde CSV: {str(e)[:100]}")
            
            # Sauvegarder en JSON
            json_path = output_dir / f"hellowork_offres_{timestamp}.json"
            try:
                df.to_json(json_path, orient='records', force_ascii=False, indent=2)
                print(f"   • JSON: {json_path}")
            except Exception as e:
                print(f"   ❌ Erreur sauvegarde JSON: {str(e)[:100]}")
            
            # Sauvegarder en Excel
            excel_path = output_dir / f"hellowork_offres_{timestamp}.xlsx"
            try:
                df.to_excel(excel_path, index=False)
                print(f"   • Excel: {excel_path}")
            except Exception as e:
                print(f"   ❌ Erreur sauvegarde Excel: {str(e)[:100]}")
            
            # Sauvegarder aussi un fichier "latest"
            latest_csv = output_dir / "hellowork_offres_latest.csv"
            try:
                df.to_csv(latest_csv, index=False, encoding='utf-8', sep=';')
                print(f"   • Latest: {latest_csv}")
            except Exception as e:
                print(f"   ❌ Erreur sauvegarde latest: {str(e)[:100]}")
            
        except Exception as e:
            print(f"❌ Erreur sauvegarde: {str(e)[:100]}")
    
    def _show_stats(self, df: pd.DataFrame):
        """Affiche les statistiques"""
        print("\n" + "="*60)
        print("📊 STATISTIQUES")
        print("="*60)
        
        if df.empty:
            print("Aucune donnée à analyser")
            return
        
        print(f"• Total offres: {len(df)}")
        
        try:
            # Entreprises
            if 'entreprise' in df.columns:
                companies = df['entreprise'].dropna()
                if not companies.empty:
                    print(f"• Entreprises uniques: {companies.nunique()}")
                    top_companies = companies.value_counts().head(5)
                    if not top_companies.empty:
                        print("• Top 5 entreprises:")
                        for company, count in top_companies.items():
                            company_str = str(company)[:40]
                            print(f"  - {company_str:<40} : {count}")
            
            # Localisations
            if 'lieu' in df.columns:
                locations = df['lieu'].dropna()
                if not locations.empty:
                    print(f"\n• Localisations uniques: {locations.nunique()}")
                    top_locations = locations.value_counts().head(5)
                    if not top_locations.empty:
                        print("• Top 5 localisations:")
                        for location, count in top_locations.items():
                            location_str = str(location)[:40]
                            print(f"  - {location_str:<40} : {count}")
            
            # Contrats
            if 'contrat_type' in df.columns:
                contracts = df['contrat_type'].dropna()
                if not contracts.empty:
                    print(f"\n• Types de contrat:")
                    contract_counts = contracts.value_counts()
                    for contract, count in contract_counts.items():
                        contract_str = str(contract)[:30]
                        print(f"  - {contract_str:<30} : {count}")
            
            # Salaires
            if 'salaire_min' in df.columns and 'salaire_max' in df.columns:
                # Filtrer les valeurs non nulles
                salaires_df = df[['salaire_min', 'salaire_max']].copy()
                salaires_df = salaires_df.dropna()
                
                if not salaires_df.empty:
                    # Convertir en numérique
                    try:
                        salaires_df['salaire_min'] = pd.to_numeric(salaires_df['salaire_min'], errors='coerce')
                        salaires_df['salaire_max'] = pd.to_numeric(salaires_df['salaire_max'], errors='coerce')
                        salaires_df = salaires_df.dropna()
                        
                        if not salaires_df.empty:
                            print(f"\n• Fourchette salariale (basée sur {len(salaires_df)} offres):")
                            print(f"  - Minimum: {salaires_df['salaire_min'].min():.0f} €")
                            print(f"  - Maximum: {salaires_df['salaire_max'].max():.0f} €")
                            print(f"  - Moyenne: {salaires_df['salaire_min'].mean():.0f} - {salaires_df['salaire_max'].mean():.0f} €")
                    except:
                        pass
            
            # Compétences (top)
            if 'competences' in df.columns:
                skills = df['competences'].dropna()
                if not skills.empty:
                    # Essayer d'extraire les compétences individuelles
                    all_skills = []
                    for skill_str in skills:
                        if isinstance(skill_str, str):
                            # Séparer par virgules, points, etc.
                            parts = re.split(r'[,;|/]', skill_str)
                            for part in parts:
                                part = part.strip()
                                if part and len(part) > 2 and len(part) < 30:
                                    all_skills.append(part)
                    
                    if all_skills:
                        from collections import Counter
                        top_skills = Counter(all_skills).most_common(10)
                        print(f"\n• Top 10 compétences:")
                        for skill, count in top_skills:
                            print(f"  - {skill:<30} : {count}")
            
            # Exemples d'offres
            print("\n" + "="*60)
            print("📋 EXEMPLES D'OFFRES")
            print("="*60)
            
            sample_size = min(3, len(df))
            for i in range(sample_size):
                row = df.iloc[i]
                print(f"\n{i+1}. {row.get('titre', 'Sans titre')[:60]}...")
                
                if 'entreprise' in df.columns:
                    company = row.get('entreprise', 'Non spécifiée')
                    print(f"   Entreprise: {company[:40]}")
                
                if 'lieu' in df.columns:
                    location = row.get('lieu', 'Non spécifié')
                    print(f"   Lieu: {location[:40]}")
                
                if 'contrat_type' in df.columns:
                    contract = row.get('contrat_type', 'Non spécifié')
                    print(f"   Contrat: {contract}")
                
                if 'experience_requise' in df.columns:
                    exp = row.get('experience_requise', 'Non spécifiée')
                    if pd.notna(exp):
                        print(f"   Expérience: {exp}")
                
                if 'salaire_min' in df.columns and 'salaire_max' in df.columns:
                    sal_min = row.get('salaire_min')
                    sal_max = row.get('salaire_max')
                    if pd.notna(sal_min) and pd.notna(sal_max):
                        print(f"   Salaire: {sal_min:.0f} - {sal_max:.0f} €")
                    elif pd.notna(sal_min):
                        print(f"   Salaire: à partir de {sal_min:.0f} €")
                
                if 'url' in df.columns:
                    url = row.get('url', '')
                    if url:
                        print(f"   URL: {url[:80]}...")
            
            print("\n" + "="*60)
            
        except Exception as e:
            print(f"⚠️ Erreur lors de l'affichage des stats: {str(e)[:100]}")

def main():
    config = ScraperConfig.from_json(
        Path("config/scraper_config.json")
    )

    scraper = HelloworkProScraper(config)
    df = scraper.run()
    return df

if __name__ == "__main__":
    main()