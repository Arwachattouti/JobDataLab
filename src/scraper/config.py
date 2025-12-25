from dataclasses import asdict, dataclass
from typing import List
from pathlib import Path
import json

@dataclass
class ScraperConfig:
    keywords: List[str]
    locations: List[str]
    max_pages: int = 15
    max_offers_per_search: int = 400
    max_total_offers: int = 400
    headless: bool = True
    delay: int = 3
    timeout: int = 20
    data_dir: str = "data/output"
    log_file: str = "logs/scraper.log"

    def __post_init__(self):
        # Fallback keyword
        if not self.keywords:
            self.keywords = [""]

        if not self.locations:
            raise ValueError("locations ne peut pas être vide")

        if self.delay < 1:
            self.delay = 1

    @classmethod
    def from_json(cls, json_path: Path) -> "ScraperConfig":
        if not json_path.exists():
            raise FileNotFoundError(f"Config introuvable : {json_path}")

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls(
            keywords=data.get("keywords", []),
            locations=data.get("locations", ["France"]),
            max_pages=data.get("max_pages", 15),  
            max_offers_per_search=data.get("max_offers_per_search", 400),  
            max_total_offers=data.get("max_total_offers", 400),  
            delay=data.get("delay", 3),  
            timeout=data.get("timeout", 20),  
            headless=data.get("headless", True),
            data_dir=data.get("data_dir", "data/raw"),
            log_file=data.get("log_file", "logs/scraper.log"),
        )
    
    def save(self, filepath: str = "config/scraper_config.json"):
        """Sauvegarde la configuration"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(self), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load(cls, filepath="config/scraper_config.json"):
        if not Path(filepath).exists():
            raise FileNotFoundError(f"Config manquante: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls(**data)
    
    @classmethod
    def create_from_dict(cls, config_dict: dict):
        """Crée une configuration depuis un dictionnaire"""
        return cls(**config_dict)