# Package pour le web scraping
# src/scraper/__init__.py
from .hellowork_scraper import HelloworkProScraper
from .config import ScraperConfig
from data.models.offer import JobOffer

__version__ = "1.0.0"
__all__ = ['HelloworkProScraper', 'ScraperConfig', 'JobOffer']