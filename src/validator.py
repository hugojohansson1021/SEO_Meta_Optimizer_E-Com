"""SEO validation logic"""
import logging
from typing import Dict
from .config import SEO_RULES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SEOValidator:
    def __init__(self):
        self.rules = SEO_RULES
    
    def validate_meta_tags(self, data: Dict[str, str]) -> Dict[str, bool]:
        """Validate generated meta tags against SEO rules"""
        
        validation = {
            'title_length_ok': False,
            'desc_length_ok': False,
            'keyword_in_title': False,
            'keyword_in_desc': False,
            'brand_in_title': False
        }
        
        title = data.get('new_title', '')
        desc = data.get('new_description', '')
        keyword = data.get('h1', '').lower()
        
        # Length validation
        title_len = len(title)
        desc_len = len(desc)
        
        validation['title_length_ok'] = (
            self.rules['meta_title']['min_length'] <= title_len <= 
            self.rules['meta_title']['max_length']
        )
        
        validation['desc_length_ok'] = (
            self.rules['meta_description']['min_length'] <= desc_len <= 
            self.rules['meta_description']['max_length']
        )
        
        # Keyword validation (3-King strategy)
        title_lower = title.lower()
        desc_lower = desc.lower()
        
        if keyword:
            # Check if keyword is in first 3 words
            title_words = title_lower.split()[:3]
            desc_words = desc_lower.split()[:3]
            
            validation['keyword_in_title'] = any(keyword in word for word in title_words)
            validation['keyword_in_desc'] = any(keyword in word for word in desc_words)
        
        # Brand validation
        brand = self.rules['meta_title']['brand_name'].lower()
        separator = self.rules['meta_title']['brand_separator']
        
        validation['brand_in_title'] = (brand in title_lower and separator in title)
        
        # Log validation results
        all_ok = all(validation.values())
        if not all_ok:
            logger.warning(f"Validation issues: {validation}")
        
        return validation