"""
Gestion du driver Selenium
"""
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from typing import Optional
import time

class DriverManager:
    """Gère le driver Selenium avec anti-détection"""
    
    def __init__(self, config):
        self.config = config
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
    
    def setup(self):
        """Configure et initialise le driver"""
        chrome_options = Options()
        
        if self.config.headless:
            chrome_options.add_argument("--headless=new")
        else:
            chrome_options.add_argument("--start-maximized")
        
        # Options de base
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Anti-détection
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        
        # User-agent réaliste
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Désactiver les images pour accélérer
        # chrome_options.add_argument("--blink-settings=imagesEnabled=false")
        
        # Désactifier les notifications
        chrome_options.add_argument("--disable-notifications")
        
        # Installer et configurer le driver
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Masquer l'automation
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Configurer le timeout
        self.wait = WebDriverWait(self.driver, self.config.timeout)
        
        # Configurer le temps de chargement de page
        self.driver.set_page_load_timeout(30)
        
        return self.driver
    
    def accept_cookies(self):
        """Accepte les cookies"""
        try:
            time.sleep(2)  # Attendre que la popup apparaisse
            
            # Différents sélecteurs de boutons cookies
            cookie_selectors = [
                "button[data-testid='agree-button']",
                "#didomi-notice-agree-button",
                "button:contains('Accepter')",
                "button:contains('Tout accepter')",
                "button:contains('OK')",
                ".accept-cookies",
                ".cookie-accept"
            ]
            
            for selector in cookie_selectors:
                try:
                    if "contains" in selector:
                        # Recherche par texte
                        buttons = self.driver.find_elements(By.TAG_NAME, "button")
                        for btn in buttons:
                            btn_text = btn.text.lower()
                            if any(word in btn_text for word in ['accepter', 'tout accepter', 'ok', 'agree']):
                                if btn.is_displayed() and btn.is_enabled():
                                    btn.click()
                                    print("    ✅ Cookies acceptés")
                                    time.sleep(1)
                                    return True
                    else:
                        # Recherche par CSS
                        button = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if button.is_displayed() and button.is_enabled():
                            button.click()
                            print("    ✅ Cookies acceptés (CSS)")
                            time.sleep(1)
                            return True
                except:
                    continue
            
            print("    ℹ️ Pas de popup cookies détectée")
            return False
            
        except Exception as e:
            print(f"    ⚠️ Erreur cookies: {e}")
            return False
    
    def close(self):
        """Ferme le driver"""
        if self.driver:
            try:
                self.driver.quit()
                print("✅ Navigateur fermé")
            except:
                pass