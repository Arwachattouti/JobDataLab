"""
Analyseur de site Hellowork - Pour comprendre la structure
"""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
from pathlib import Path

class HelloworkAnalyzer:
    """Analyse la structure de Hellowork pour trouver les bons sélecteurs"""
    
    def __init__(self):
        self.setup_driver()
        
    def setup_driver(self):
        """Configure Chrome pour l'analyse"""
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        # IMPORTANT: Désactiver la détection d'automation
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
    def analyze_search_page(self, keyword="Développeur Java", location="Paris"):
        """Analyse une page de recherche"""
        print(f"🔍 Analyse de la page de recherche: {keyword} à {location}")
        
        # Construire l'URL
        url = f"https://www.hellowork.com/fr-fr/emploi/recherche.html?k={keyword.replace(' ', '+')}&l={location}"
        print(f"🌐 URL: {url}")
        
        self.driver.get(url)
        time.sleep(5)
        
        # Accepter les cookies
        self.accept_cookies()
        time.sleep(3)
        
        # Analyser la structure
        structure = {
            'url': url,
            'title': self.driver.title,
            'elements_found': self.find_all_elements(),
            'offer_links': self.find_offer_links(),
            'page_structure': self.analyze_page_structure()
        }
        
        # Sauvegarder l'analyse
        self.save_analysis(structure, "search_page")
        
        return structure
    
    def analyze_offer_page(self, offer_url):
        """Analyse une page d'offre détaillée"""
        print(f"📄 Analyse de la page d'offre: {offer_url}")
        
        self.driver.get(offer_url)
        time.sleep(4)
        
        structure = {
            'url': offer_url,
            'title': self.driver.title,
            'html_structure': self.get_detailed_structure(),
            'data_elements': self.find_data_elements(),
            'page_text': self.driver.find_element(By.TAG_NAME, "body").text[:1000]
        }
        
        # Sauvegarder
        self.save_analysis(structure, "offer_page")
        
        return structure
    
    def accept_cookies(self):
        """Accepte les cookies"""
        try:
            # Chercher le bouton cookies
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                text = btn.text.strip()
                if text and any(word in text.lower() for word in ['accepter', 'ok', 'agree']):
                    btn.click()
                    print("✅ Cookies acceptés")
                    return
        except:
            print("ℹ️ Pas de popup cookies trouvée")
    
    def find_all_elements(self):
        """Trouve tous les éléments intéressants"""
        elements = {}
        
        # Chercher par data-cy (sélecteurs spécifiques Hellowork)
        data_cy_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-cy]")
        for elem in data_cy_elements[:20]:  # Limiter
            try:
                data_cy = elem.get_attribute("data-cy")
                text = elem.text.strip()[:100]
                tag = elem.tag_name
                classes = elem.get_attribute("class")
                
                elements[f"data-cy='{data_cy}'"] = {
                    'tag': tag,
                    'text': text,
                    'classes': classes,
                    'is_offer': 'emplois' in elem.get_attribute("href", "") or 'emploi' in elem.get_attribute("href", "")
                }
            except:
                continue
        
        # Chercher par classes Tailwind (tw-)
        tw_elements = self.driver.find_elements(By.CSS_SELECTOR, "[class*='tw-']")
        tw_classes = {}
        for elem in tw_elements[:50]:
            try:
                classes = elem.get_attribute("class")
                if classes:
                    for cls in classes.split():
                        if cls.startswith('tw-'):
                            tw_classes[cls] = tw_classes.get(cls, 0) + 1
            except:
                continue
        
        # Chercher les liens d'offres
        offer_links = []
        all_links = self.driver.find_elements(By.TAG_NAME, "a")
        for link in all_links:
            try:
                href = link.get_attribute("href")
                if href and "/emplois/" in href and href.endswith(".html"):
                    offer_links.append({
                        'href': href,
                        'text': link.text.strip()[:50]
                    })
            except:
                continue
        
        return {
            'data_cy_elements': elements,
            'tw_classes_count': dict(sorted(tw_classes.items(), key=lambda x: x[1], reverse=True)[:20]),
            'offer_links_found': len(offer_links),
            'sample_offer_links': offer_links[:3]
        }
    
    def find_offer_links(self):
        """Trouve les liens vers les offres"""
        links = []
        
        # Méthode 1: Chercher par data-cy="offerTitle"
        try:
            offer_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-cy='offerTitle']")
            for elem in offer_elements:
                href = elem.get_attribute("href")
                if href:
                    links.append({
                        'method': 'data-cy="offerTitle"',
                        'href': href,
                        'text': elem.text.strip()[:50]
                    })
        except:
            pass
        
        # Méthode 2: Chercher par pattern d'URL
        try:
            all_links = self.driver.find_elements(By.TAG_NAME, "a")
            for link in all_links:
                href = link.get_attribute("href")
                if href and "/fr-fr/emplois/" in href and href.endswith(".html"):
                    # Éviter les doublons
                    if not any(l['href'] == href for l in links):
                        links.append({
                            'method': 'url_pattern',
                            'href': href,
                            'text': link.text.strip()[:50]
                        })
        except:
            pass
        
        return links
    
    def analyze_page_structure(self):
        """Analyse la structure HTML de la page"""
        structure = {}
        
        # Compter les balises
        tags = ['h1', 'h2', 'h3', 'h4', 'article', 'section', 'div', 'a', 'button', 'p']
        for tag in tags:
            try:
                elements = self.driver.find_elements(By.TAG_NAME, tag)
                structure[f'tag_{tag}'] = len(elements)
                
                # Prendre un échantillon pour h3 (souvent les titres d'offres)
                if tag == 'h3' and elements:
                    sample_texts = [e.text.strip()[:50] for e in elements[:5] if e.text.strip()]
                    structure['h3_samples'] = sample_texts
            except:
                pass
        
        return structure
    
    def get_detailed_structure(self):
        """Obtient la structure détaillée d'une page"""
        structure = {}
        
        # Titre principal
        try:
            h1 = self.driver.find_element(By.TAG_NAME, "h1")
            structure['h1'] = h1.text.strip()
        except:
            structure['h1'] = "Non trouvé"
        
        # Sections importantes
        sections = self.driver.find_elements(By.TAG_NAME, "section")
        structure['sections'] = []
        
        for i, section in enumerate(sections[:10]):
            try:
                section_data = {
                    'id': section.get_attribute("id"),
                    'class': section.get_attribute("class"),
                    'text_preview': section.text.strip()[:100]
                }
                structure['sections'].append(section_data)
            except:
                pass
        
        # Boutons avec € (salaire)
        try:
            euro_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), '€')]")
            structure['euro_elements'] = [elem.text.strip()[:50] for elem in euro_elements[:5]]
        except:
            structure['euro_elements'] = []
        
        # Localisation
        try:
            location_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Paris') or contains(text(), 'Lyon') or contains(text(), 'Marseille')]")
            structure['location_hints'] = [elem.text.strip()[:50] for elem in location_elements[:5]]
        except:
            structure['location_hints'] = []
        
        return structure
    
    def find_data_elements(self):
        """Trouve les éléments contenant des données importantes"""
        data = {}
        
        # Chercher toutes les div avec données
        divs = self.driver.find_elements(By.TAG_NAME, "div")
        for div in divs[:100]:  # Limiter
            try:
                text = div.text.strip()
                if text and 10 < len(text) < 200:
                    classes = div.get_attribute("class")
                    
                    # Catégoriser
                    if '€' in text:
                        data.setdefault('salaires', []).append({
                            'text': text,
                            'classes': classes
                        })
                    elif any(word in text.lower() for word in ['paris', 'lyon', 'marseille', 'toulouse']):
                        data.setdefault('localisations', []).append({
                            'text': text,
                            'classes': classes
                        })
                    elif any(word in text.lower() for word in ['cdi', 'cdd', 'stage', 'contrat']):
                        data.setdefault('contrats', []).append({
                            'text': text,
                            'classes': classes
                        })
            except:
                continue
        
        return data
    
    def save_analysis(self, data, name):
        """Sauvegarde l'analyse dans un fichier"""
        analysis_dir = Path("analysis")
        analysis_dir.mkdir(exist_ok=True)
        
        filename = analysis_dir / f"{name}_{int(time.time())}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Analyse sauvegardée: {filename}")
        
        # Sauvegarder aussi le HTML
        html_file = analysis_dir / f"{name}_{int(time.time())}.html"
        html_file.write_text(self.driver.page_source[:50000], encoding='utf-8')
    
    def close(self):
        """Ferme le navigateur"""
        self.driver.quit()
        print("✅ Navigateur fermé")

def run_analysis():
    """Exécute l'analyse complète"""
    print("="*60)
    print("🔬 ANALYSE COMPLÈTE DE HELLOWORK.COM")
    print("="*60)
    
    analyzer = HelloworkAnalyzer()
    
    try:
        # 1. Analyser une page de recherche
        print("\n1. ANALYSE PAGE DE RECHERCHE")
        print("-"*40)
        search_analysis = analyzer.analyze_search_page("Développeur Java", "Paris")
        
        print(f"\n📊 RÉSULTATS RECHERCHE:")
        print(f"• Titre page: {search_analysis['title']}")
        print(f"• Liens d'offre trouvés: {search_analysis['elements_found']['offer_links_found']}")
        
        if search_analysis['elements_found']['sample_offer_links']:
            print(f"• Exemple liens:")
            for link in search_analysis['elements_found']['sample_offer_links']:
                print(f"  - {link['text']} → {link['href']}")
        
        # 2. Analyser une page d'offre si disponible
        if search_analysis['elements_found']['sample_offer_links']:
            print("\n2. ANALYSE PAGE D'OFFRE")
            print("-"*40)
            
            first_offer = search_analysis['elements_found']['sample_offer_links'][0]['href']
            offer_analysis = analyzer.analyze_offer_page(first_offer)
            
            print(f"\n📊 RÉSULTATS OFFRE:")
            print(f"• Titre: {offer_analysis['title']}")
            print(f"• H1 trouvé: {offer_analysis['html_structure'].get('h1', 'Non trouvé')}")
            
            if offer_analysis['html_structure'].get('euro_elements'):
                print(f"• Éléments avec €: {offer_analysis['html_structure']['euro_elements']}")
            
            if offer_analysis['html_structure'].get('location_hints'):
                print(f"• Indices localisation: {offer_analysis['html_structure']['location_hints']}")
        
        # 3. Résumé des sélecteurs trouvés
        print("\n3. SÉLECTEURS RECOMMANDÉS")
        print("-"*40)
        print("""
📌 POUR LA PAGE DE RECHERCHE:
• Liens offres: [data-cy="offerTitle"]
• Titre offre: [data-cy="offerTitle"] h3 .tw-typo-l
• Entreprise: [data-cy="offerTitle"] .tw-typo-s
• Localisation: [data-cy="localisationCard"]
• Contrat: [data-cy="contractCard"]

📌 POUR LA PAGE D'OFFRE:
• Titre: h1
• Entreprise: [data-cy="companyName"] ou chercher "chez"
• Salaire: //*[contains(text(), '€')]
• Description: section:contains('profil recherché')
        """)
        
        print("\n✅ Analyse terminée!")
        print("📁 Les fichiers d'analyse sont dans le dossier 'analysis/'")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        analyzer.close()

if __name__ == "__main__":
    run_analysis()