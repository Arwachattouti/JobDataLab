"""
Modèle de données pour les offres d'emploi
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict
import uuid

@dataclass
class JobOffer:
    """Représente une offre d'emploi"""
    # Identifiant unique
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_id: Optional[str] = None
    
    # Informations principales
    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    
    # Détails du contrat
    contract_type: str = ""
    industry: str = ""
    work_mode: Optional[str] = None
    experience_required: str = ""
    education_level: str = ""
    skills: str = ""
    
    # Salaire
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_unit: str = ""
    
    # Métadonnées
    url: str = ""
    source: str = "Hellowork"
    date_posted: Optional[str] = None
    date_scraped: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Informations de recherche
    search_keyword: str = ""
    search_location: str = ""
    
    def to_dict(self) -> Dict:
        """Convertit l'objet en dictionnaire"""
        return {
            "id": self.id,
            "source_id": self.source_id,
            "titre": self.title,
            "entreprise": self.company,
            "lieu": self.location,
            "description": self.description,
            "contrat_type": self.contract_type,
            "industrie": self.industry,
            "work_mode": self.work_mode,
            "experience_requise": self.experience_required,
            "niveau_etudes": self.education_level,
            "competences": self.skills,
            "salaire_min": self.salary_min,
            "salaire_max": self.salary_max,
            "salaire_unite": self.salary_unit,
            "url": self.url,
            "source": self.source,
            "date_publication": self.date_posted,
            "date_scraping": self.date_scraped,
            "recherche_keyword": self.search_keyword,
            "recherche_location": self.search_location
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'JobOffer':
        """Crée un JobOffer depuis un dictionnaire"""
        # Mapping des noms de colonnes
        mapping = {
            'titre': 'title',
            'entreprise': 'company',
            'lieu': 'location',
            'description': 'description',
            'contrat_type': 'contract_type',
            'industrie': 'industry',
            'work_mode': 'work_mode',
            'experience_requise': 'experience_required',
            'niveau_etudes': 'education_level',
            'competences': 'skills',
            'salaire_min': 'salary_min',
            'salaire_max': 'salary_max',
            'salaire_unite': 'salary_unit',
            'date_publication': 'date_posted',
            'date_scraping': 'date_scraped',
            'recherche_keyword': 'search_keyword',
            'recherche_location': 'search_location'
        }
        
        # Convertir les noms
        converted_data = {}
        for key, value in data.items():
            if key in mapping:
                converted_data[mapping[key]] = value
            elif hasattr(cls, key):
                converted_data[key] = value
        
        return cls(**converted_data)