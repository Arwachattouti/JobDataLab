"""
Parser pour les données JSON-LD
"""
import json
import re
from typing import Dict, Optional
from datetime import datetime
from data.models.offer import JobOffer

class JsonLdParser:
    """Parse les données JSON-LD"""
    
    @staticmethod
    def parse_json_ld(json_data: Dict) -> Optional[JobOffer]:
        """Parse les données JSON-LD en JobOffer"""
        try:
            # Vérifier que c'est un JobPosting
            if json_data.get("@type") != "JobPosting":
                return None
            
            offer = JobOffer()
            
            # Informations de base
            offer.title = json_data.get('title', '')
            offer.description = json_data.get('description', '')
            offer.url = json_data.get('url', '')
            
            # Entreprise
            hiring_org = json_data.get('hiringOrganization', {})
            if isinstance(hiring_org, dict):
                offer.company = hiring_org.get('name', '')
            
            # Localisation
            job_location = json_data.get('jobLocation', {})
            if isinstance(job_location, dict):
                address = job_location.get('address', {})
                if isinstance(address, dict):
                    city = address.get('addressLocality', '')
                    region = address.get('addressRegion', '')
                    country = address.get('addressCountry', '')
                    
                    location_parts = []
                    if city:
                        location_parts.append(city)
                    if region and region != city:
                        location_parts.append(region)
                    if country and country != 'FR':
                        location_parts.append(country)
                    
                    offer.location = ', '.join(location_parts)
            
            # Salaire
            salary = json_data.get('baseSalary', {})
            if isinstance(salary, dict):
                value = salary.get('value', {})
                if isinstance(value, dict):
                    offer.salary_min = value.get('minValue')
                    offer.salary_max = value.get('maxValue')
                    offer.salary_unit = value.get('unitText', '')
            
            # Contrat et type
            offer.contract_type = json_data.get('employmentType', '')
            offer.industry = ', '.join(json_data.get('industry', []))
            
            # ✨ MODE DE TRAVAIL - AJOUT ICI ✨
            # Chercher dans plusieurs champs possibles
            work_mode = (
                json_data.get('jobLocationType') or 
                json_data.get('applicantLocationRequirements') or
                json_data.get('workLocation')
            )
            if work_mode:
                # Normaliser les valeurs
                work_mode_lower = str(work_mode).lower()
                if 'telecommute' in work_mode_lower or 'remote' in work_mode_lower:
                    offer.work_mode = 'Télétravail'
                elif 'hybrid' in work_mode_lower or 'hybride' in work_mode_lower:
                    offer.work_mode = 'Hybride'
                elif 'onsite' in work_mode_lower or 'on-site' in work_mode_lower:
                    offer.work_mode = 'Sur site'
                else:
                    offer.work_mode = work_mode
            
            # Dates
            date_posted = json_data.get('datePosted', '')
            if date_posted:
                try:
                    offer.date_posted = datetime.fromisoformat(
                        date_posted.replace('Z', '+00:00')
                    ).strftime('%Y-%m-%d')
                except:
                    offer.date_posted = date_posted
            
            # Compétences et qualifications
            offer.skills = json_data.get('skills', '')
            
            # Expérience
            experience = json_data.get('experienceRequirements', {})
            if isinstance(experience, dict):
                months = experience.get('monthsOfExperience')
                if months:
                    if months >= 12:
                        offer.experience_required = f"{months // 12} ans"
                    else:
                        offer.experience_required = f"{months} mois"
            
            # Éducation
            education = json_data.get('educationRequirements', {})
            if isinstance(education, dict):
                offer.education_level = education.get('credentialCategory', '')
            
            # ID source
            if offer.url:
                match = re.search(r'/emplois/(\d+)\.html', offer.url)
                if match:
                    offer.source_id = match.group(1)
            
            return offer
            
        except Exception as e:
            print(f"⚠️ Erreur parsing JSON-LD: {e}")
            return None