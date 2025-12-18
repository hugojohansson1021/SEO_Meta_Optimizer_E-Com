"""Main script for SEO optimization"""
import os
import sys
import logging
import pandas as pd
from datetime import datetime
from tqdm import tqdm
from src.scraper import ProductScraper
from src.ai_optimizer import SEOOptimizer
from src.validator import SEOValidator
from src.config import (
    OUTPUT_DIR, LOG_DIR, OPENAI_API_KEY, SEO_RULES,
    extract_brand_from_url, get_filename_from_url
)

# Setup logging
os.makedirs(LOG_DIR, exist_ok=True)
log_file = os.path.join(LOG_DIR, f'seo_optimizer_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Verify API key is loaded
if not OPENAI_API_KEY:
    print("\n❌ ERROR: OPENAI_API_KEY not found in .env file!")
    print("Please check your .env file and ensure it contains:")
    print("OPENAI_API_KEY=sk-your-key-here\n")
    sys.exit(1)
else:
    print(f"✅ API Key loaded: {OPENAI_API_KEY[:20]}...")


def main():
    print("\n" + "=" * 60)
    print("🤖 SEO Meta Tag Optimizer")
    print("=" * 60)
    print("\n💡 Tips: Klistra in en kategori-URL från en e-handel")
    print("   Exempel: https://example.com/kategori/produkter/\n")
    
    # Get category URL from user
    category_url = input("📝 Ange kategori-URL: ").strip()
    
    if not category_url:
        print("\n❌ Ingen URL angiven. Avslutar.\n")
        return
    
    # Validate URL format
    if not category_url.startswith(('http://', 'https://')):
        print("\n❌ URL måste börja med http:// eller https://\n")
        return
    
    # Extract brand from URL and set in SEO_RULES
    brand_name = extract_brand_from_url(category_url)
    SEO_RULES['meta_title']['brand_name'] = brand_name
    
    print(f"\n🎯 Processar: {category_url}")
    print(f"🏷️  Detekterat brand: {brand_name}")
    
    # Initialize components
    print("\n🔧 Initierar crawler...")
    scraper = ProductScraper()
    optimizer = SEOOptimizer()
    validator = SEOValidator()
    
    # Step 1: Extract product URLs
    print(f"\n{'='*60}")
    print("STEG 1: Söker efter produkter")
    print('='*60)
    
    product_urls = scraper.extract_product_urls(category_url)
    
    if not product_urls:
        print("\n❌ Inga produkter hittades. Möjliga orsaker:")
        print("   • Sajten använder komplex JavaScript")
        print("   • URL:en är inte en kategori-sida")
        print("   • Produkter har ovanligt URL-mönster")
        print("\n💡 Försök med en annan URL eller kontakta support.\n")
        return
    
    print(f"\n✅ Hittade {len(product_urls)} produkter!")
    
    # Ask for confirmation
    if len(product_urls) > 50:
        print(f"\n⚠️  VARNING: {len(product_urls)} produkter kommer att processas")
        print(f"💰 Uppskattad kostnad: ~${len(product_urls) * 0.02:.2f} (GPT-4o-mini)")
        confirm = input("\n❓ Vill du fortsätta? (ja/nej): ").strip().lower()
        if confirm not in ['ja', 'j', 'yes', 'y']:
            print("\n🛑 Avbrutet av användare.\n")
            return
    
    # Step 2: Process each product
    print(f"\n{'='*60}")
    print("STEG 2: Processar produkter med AI")
    print('='*60)
    
    results = []
    errors = 0
    generated = 0
    already_ok = 0
    
    for url in tqdm(product_urls, desc="📦 Produkter", unit="produkt"):
        # Scrape product data
        product_data = scraper.extract_product_data(url)
        
        # Check for issues
        if product_data.get('issues') and product_data['issues'] != "OK":
            logger.warning(f"{url}: {product_data['issues']}")
            errors += 1
            results.append({
                'URL': url,
                'Befintlig_Title': product_data.get('existing_title', ''),
                'Befintlig_Desc': product_data.get('existing_description', ''),
                'Befintlig_H1': product_data.get('h1', ''),
                'AI_Valt_Keyword': '',
                'NY_Title': '',
                'NY_Desc': '',
                'Title_Längd': 0,
                'Desc_Längd': 0,
                'Status': product_data['issues']
            })
            continue
        
        # Generate optimized meta tags
        optimized = optimizer.generate_meta_tags(product_data)
        
        # Track stats
        if optimized.get('status') == 'Genererad':
            generated += 1
        elif 'ser bra ut' in optimized.get('status', ''):
            already_ok += 1
        
        # Validate
        validation = validator.validate_meta_tags({
            **product_data,
            **optimized
        })
        
        # Store result
        results.append({
            'URL': url,
            'Befintlig_Title': product_data.get('existing_title', ''),
            'Befintlig_Desc': product_data.get('existing_description', ''),
            'Befintlig_H1': product_data.get('h1', ''),
            'AI_Valt_Keyword': optimized.get('selected_keyword', ''),
            'NY_Title': optimized.get('new_title', ''),
            'NY_Desc': optimized.get('new_description', ''),
            'Title_Längd': optimized.get('title_length', 0),
            'Desc_Längd': optimized.get('desc_length', 0),
            'Status': optimized.get('status', 'OK')
        })
    
    # Cleanup browser resources
    print("\n🧹 Stänger browser...")
    scraper.close()

    # Step 3: Save to CSV with custom filename
    print(f"\n{'='*60}")
    print("STEG 3: Sparar resultat")
    print('='*60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Generate filename from URL
    filename = get_filename_from_url(category_url)
    output_file = os.path.join(OUTPUT_DIR, filename)
    
    # If file exists, add timestamp
    if os.path.exists(output_file):
        base_name = filename.rsplit('.', 1)[0]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{base_name}_{timestamp}.csv"
        output_file = os.path.join(OUTPUT_DIR, filename)
    
    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False, encoding='utf-8-sig')
    
    print(f"\n✅ KLART! Resultat sparade i:")
    print(f"   📄 {output_file}")
    print(f"\n📊 STATISTIK:")
    print(f"   • Totalt processade: {len(results)} produkter")
    print(f"   • Nya meta tags genererade: {generated}")
    print(f"   • Redan optimala: {already_ok}")
    print(f"   • Fel/Varningar: {errors}")
    print(f"\n📝 Logg sparad i:")
    print(f"   {log_file}\n")


if __name__ == "__main__":
    scraper = None
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Avbrutet av användare (Ctrl+C)")
        print("Delvis data kan ha sparats.\n")
        sys.exit(0)
    except Exception as e:
        logger.exception("Fatal error:")
        print(f"\n❌ Ett oväntat fel uppstod: {e}")
        print("Se loggfilen för mer detaljer.\n")
        sys.exit(1)