import json
from pathlib import Path
from src.scraper.config import ScraperConfig

# 1. Vérifier le fichier JSON
config_path = Path("config/scraper_config.json")
print("📁 CHEMIN DU FICHIER:", config_path.absolute())
print("📁 EXISTE ?", config_path.exists())

if config_path.exists():
    with open(config_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print("\n📋 CONTENU DU FICHIER JSON:")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    
    # 2. Vérifier la valeur spécifique
    print(f"\n🔍 VALEURS IMPORTANTES:")
    print(f"   max_offers_per_search: {data.get('max_offers_per_search', 'NON TROUVÉ')}")
    print(f"   max_total_offers: {data.get('max_total_offers', 'NON TROUVÉ')}")
    print(f"   max_pages: {data.get('max_pages', 'NON TROUVÉ')}")
    
    # 3. Charger avec ScraperConfig
    print("\n🧪 TEST CHARGEMENT ScraperConfig:")
    config = ScraperConfig.load(str(config_path))
    print(f"   config.max_offers_per_search = {config.max_offers_per_search}")
    print(f"   config.max_total_offers = {config.max_total_offers}")
    print(f"   config.max_pages = {config.max_pages}")
else:
    print("❌ FICHIER DE CONFIG INTROUVABLE !")