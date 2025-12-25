"""
Parser pour extraire les données depuis le HTML
"""
import re
from typing import Dict, List
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By

class HtmlParser:
    """Parse les données depuis le HTML"""
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
    
    def extract_data(self) -> Dict:
        """Extrait les données depuis le HTML"""
        data = {}
        
        try:
            # Titre et entreprise
            self._extract_title_and_company(data)
            
            # Localisation
            self._extract_location(data)
            
            # Salaire
            self._extract_salary(data)
            
            # Contrat
            self._extract_contract(data)
            
            # ✨ MODE DE TRAVAIL - AJOUT ICI ✨
            self._extract_work_mode(data)
            
            # Description
            self._extract_description(data)
            
            # ID de l'offre
            self._extract_offer_id(data)
            
        except Exception as e:
            print(f"⚠️ Erreur extraction HTML: {e}")
        
        return data
    
    def _extract_title_and_company(self, data: Dict):
        """Extrait le titre et l'entreprise"""
        try:
            # Essayer plusieurs sélecteurs
            selectors = [
                "h1",
                ".job-title",
                "[data-testid='job-title']",
                "title"
            ]
            
            for selector in selectors:
                try:
                    if selector == "title":
                        title = self.driver.title
                        if "|" in title:
                            data['title'] = title.split("|")[0].strip()
                    else:
                        element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        text = element.text.strip()
                        if text:
                            # Vérifier si le texte contient "\n" pour séparer titre/entreprise
                            if "\n" in text:
                                parts = text.split("\n")
                                data['title'] = parts[0].strip()
                                if len(parts) > 1:
                                    data['company'] = parts[1].strip()
                            else:
                                data['title'] = text
                            break
                except:
                    continue
            
            # Si pas d'entreprise trouvée, chercher dans le texte
            if 'company' not in data:
                page_text = self.driver.page_source
                if "chez" in page_text.lower():
                    match = re.search(r'chez\s+([^<>\n]+)', page_text, re.IGNORECASE)
                    if match:
                        data['company'] = match.group(1).strip()
                        
        except Exception as e:
            print(f"  ⚠️ Erreur extraction titre/entreprise: {e}")
    
    def _extract_location(self, data: Dict):
        """Extrait la localisation"""
        try:
            # Liste des principales villes françaises
            cities = ['Paris', 'Lyon', 'Marseille', 'Toulouse', 'Bordeaux', 
                     'Nantes', 'Lille', 'Nice', 'Strasbourg', 'Montpellier',
                     'Rennes', 'Reims', 'Saint-Étienne', 'Le Havre', 'Toulon',
                     'Grenoble', 'Dijon', 'Angers', 'Nîmes', 'Villeurbanne']
            
            # Chercher des éléments de localisation
            location_selectors = [
                "[data-testid='job-location']",
                ".job-location",
                ".location",
                "[itemprop='addressLocality']"
            ]
            
            for selector in location_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    text = element.text.strip()
                    if text and any(city in text for city in cities):
                        data['location'] = text
                        return
                except:
                    continue
            
            # Recherche textuelle
            page_text = self.driver.page_source
            for city in cities:
                if city in page_text:
                    # Chercher le contexte autour de la ville
                    pattern = rf'[^<>]*{city}[^<>]*'
                    matches = re.findall(pattern, page_text, re.IGNORECASE)
                    if matches:
                        for match in matches:
                            if len(match) < 100:
                                data['location'] = match.strip()
                                return
                            
        except Exception as e:
            print(f"  ⚠️ Erreur extraction localisation: {e}")
    
    def _extract_salary(self, data: Dict):
        """Extrait le salaire"""
        try:
            # Chercher des éléments avec €
            elements = self.driver.find_elements(
                By.XPATH, 
                "//*[contains(text(), '€') or contains(text(), 'EUR')]"
            )
            
            for elem in elements:
                text = elem.text.strip()
                if '€' in text and len(text) < 100:
                    # Nettoyer le texte
                    text = re.sub(r'\s+', ' ', text)
                    data['salary_text'] = text
                    
                    # Essayer d'extraire des valeurs numériques
                    matches = re.findall(r'(\d+[\s\d]*)\s*€', text)
                    if len(matches) >= 2:
                        try:
                            data['salary_min'] = float(matches[0].replace(' ', ''))
                            data['salary_max'] = float(matches[1].replace(' ', ''))
                        except:
                            pass
                    elif len(matches) == 1:
                        try:
                            data['salary_min'] = float(matches[0].replace(' ', ''))
                        except:
                            pass
                    break
                    
        except Exception as e:
            print(f"  ⚠️ Erreur extraction salaire: {e}")
    
    def _extract_contract(self, data: Dict):
        """Extrait le type de contrat"""
        try:
            contracts = ['CDI', 'CDD', 'Stage', 'Alternance', 'Freelance', 'Intérim']
            
            # Chercher dans des éléments spécifiques
            contract_selectors = [
                ".contract-type",
                "[data-testid='contract-type']",
                ".job-contract"
            ]
            
            for selector in contract_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    text = element.text.strip().upper()
                    for contract in contracts:
                        if contract in text:
                            data['contract_type'] = contract
                            return
                except:
                    continue
            
            # Recherche textuelle dans la page
            page_text = self.driver.page_source.upper()
            for contract in contracts:
                if contract in page_text:
                    data['contract_type'] = contract
                    return
                    
        except Exception as e:
            print(f"  ⚠️ Erreur extraction contrat: {e}")
    
    def _extract_work_mode(self, data: Dict):
        """Extrait le mode de travail (télétravail/sur site/hybride)"""
        try:
            # Mots-clés à chercher
            keywords = {
                'Télétravail': [
                    'télétravail', 'teletravail', 'remote', '100% télétravail',
                    'full remote', 'travail à distance', 'travail a distance'
                ],
                'Hybride': [
                    'hybride', 'hybrid', 'télétravail partiel', 
                    'télétravail possible', '2 jours de télétravail',
                    '3 jours de télétravail', 'flex office'
                ],
                'Sur site': [
                    'sur site', 'présentiel', 'sur place', 
                    'au bureau', 'on-site', 'onsite'
                ]
            }
            
            # Chercher dans des éléments spécifiques d'abord
            work_mode_selectors = [
                ".work-mode",
                "[data-testid='work-mode']",
                ".remote-info",
                "[data-testid='remote']"
            ]
            
            for selector in work_mode_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    text = element.text.strip().lower()
                    
                    # Vérifier chaque catégorie
                    for mode, terms in keywords.items():
                        if any(term in text for term in terms):
                            data['work_mode'] = mode
                            return
                except:
                    continue
            
            # Recherche textuelle dans toute la page
            page_text = self.driver.page_source.lower()
            
            # Priorité : Télétravail > Hybride > Sur site
            for mode, terms in keywords.items():
                for term in terms:
                    if term in page_text:
                        data['work_mode'] = mode
                        return
                    
        except Exception as e:
            print(f"  ⚠️ Erreur extraction mode de travail: {e}")
    
    def _extract_description(self, data: Dict):
        """Extrait la description"""
        try:
            # Chercher des sections avec du texte
            description_selectors = [
                ".job-description",
                "[data-testid='job-description']",
                ".description",
                "section"
            ]
            
            descriptions = []
            for selector in description_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for element in elements:
                        text = element.text.strip()
                        if len(text) > 100 and len(text) < 5000:
                            descriptions.append(text)
                except:
                    continue
            
            if descriptions:
                # Prendre la description la plus longue
                data['description'] = max(descriptions, key=len)
                
        except Exception as e:
            print(f"  ⚠️ Erreur extraction description: {e}")
    
    def _extract_offer_id(self, data: Dict):
        """Extrait l'ID de l'offre depuis l'URL"""
        try:
            current_url = self.driver.current_url
            match = re.search(r'/emplois/(\d+)\.html', current_url)
            if match:
                data['source_id'] = match.group(1)
        except:
            pass