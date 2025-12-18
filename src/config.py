"""Configuration settings for SEO Optimizer"""
import os
from dotenv import load_dotenv
from fake_useragent import UserAgent
from urllib.parse import urlparse

load_dotenv()

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# SEO Rules (brand_name will be set dynamically)
SEO_RULES = {
    "meta_title": {
        "min_length": 50,
        "max_length": 60,
        "brand_separator": "|",
        "brand_name": None  # Will be set dynamically from URL
    },
    "meta_description": {
        "min_length": 150,
        "max_length": 160
    }
}

# Scraping Configuration - STEALTH MODE
REQUEST_TIMEOUT = 30
ua = UserAgent()
USER_AGENT = ua.random  # Random real user agent
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

# Human-like delays
MIN_DELAY_BETWEEN_PAGES = 2  # seconds
MAX_DELAY_BETWEEN_PAGES = 5  # seconds
MIN_SCROLL_DELAY = 0.5
MAX_SCROLL_DELAY = 1.5

# Output Configuration
OUTPUT_DIR = "output"
LOG_DIR = "logs"


def extract_brand_from_url(url: str) -> str:
    """
    Extract brand name from URL (domain without TLD)
    
    Examples:
    - https://mellins.nu/... → "Mellins"
    - https://cybersajt.se/... → "Cybersajt"
    - https://shop.example.com/... → "Example"
    """
    parsed = urlparse(url)
    domain = parsed.netloc
    
    # Remove www. if present
    if domain.startswith('www.'):
        domain = domain[4:]
    
    # Get base domain (without TLD)
    parts = domain.split('.')
    
    # Handle subdomains (take main domain)
    if len(parts) >= 2:
        brand = parts[-2]  # Second to last part (before .com/.se/.nu)
    else:
        brand = parts[0]
    
    # Capitalize first letter
    return brand.capitalize()


def get_filename_from_url(url: str) -> str:
    """
    Generate CSV filename from URL
    
    Examples:
    - https://mellins.nu/kategorier/.../muscatrussin/ → "mellins_muscatrussin.csv"
    - https://example.com/products/shoes/ → "example_shoes.csv"
    """
    parsed = urlparse(url)
    domain = parsed.netloc
    
    # Remove www. and get base domain
    if domain.startswith('www.'):
        domain = domain[4:]
    domain_parts = domain.split('.')
    base_domain = domain_parts[0] if domain_parts else 'output'
    
    # Get last path segment
    path = parsed.path.rstrip('/')
    last_segment = path.split('/')[-1] if path else 'products'
    
    # Clean up segment (remove special chars)
    last_segment = last_segment.replace('-', '_')
    
    # Return: base_domain + last_segment
    return f"{base_domain}_{last_segment}.csv"