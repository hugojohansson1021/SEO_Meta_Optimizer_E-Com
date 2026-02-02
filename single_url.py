"""SEO optimizer - processes single URLs or batch from file (CSV/TXT)"""
import os
import sys
import logging
import pandas as pd
from datetime import datetime
from src.scraper import ProductScraper
from src.ai_optimizer import SEOOptimizer
from src.validator import SEOValidator
from src.config import (
    OUTPUT_DIR, LOG_DIR, OPENAI_API_KEY, SEO_RULES,
    extract_brand_from_url, get_filename_from_url
)


def load_urls_from_file(file_path: str) -> list:
    """Load URLs from a CSV or TXT file."""
    urls = []
    file_path = file_path.strip().strip('"').strip("'")

    if not os.path.exists(file_path):
        print(f"\n❌ Filen hittades inte: {file_path}")
        return []

    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.csv':
        df = pd.read_csv(file_path)
        # Try common column names for URLs
        url_columns = ['url', 'URL', 'Url', 'link', 'Link', 'address', 'Address']
        url_col = None
        for col in url_columns:
            if col in df.columns:
                url_col = col
                break
        if url_col is None:
            # Use first column if no standard name found
            url_col = df.columns[0]
            print(f"⚠️  Använder första kolumnen '{url_col}' som URL-kolumn")
        urls = df[url_col].dropna().tolist()
    elif ext == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip()]
    else:
        print(f"\n❌ Filtypen '{ext}' stöds inte. Använd .csv eller .txt")
        return []

    # Filter valid URLs
    valid_urls = [u for u in urls if u.startswith(('http://', 'https://'))]
    invalid_count = len(urls) - len(valid_urls)
    if invalid_count > 0:
        print(f"⚠️  {invalid_count} ogiltiga URLs filtrerades bort")

    return valid_urls

# Setup logging
os.makedirs(LOG_DIR, exist_ok=True)
log_file = os.path.join(LOG_DIR, f'seo_single_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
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


def process_url(url: str, scraper, optimizer, validator, verbose: bool = True) -> dict:
    """Process a single URL and return the result."""
    product_data = scraper.extract_product_data(url)

    if product_data.get('issues') and product_data['issues'] != "OK":
        logger.warning(f"{url}: {product_data['issues']}")
        if verbose:
            print(f"⚠️  Varning: {product_data['issues']}")

    if verbose:
        print(f"   Title: {product_data.get('existing_title', 'Ingen')[:50]}...")
        print(f"   H1:    {product_data.get('h1', 'Ingen')[:50]}")

    optimized = optimizer.generate_meta_tags(product_data)

    validator.validate_meta_tags({**product_data, **optimized})

    return {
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
    }


def main():
    print("\n" + "=" * 60)
    print("SEO Meta Tag Optimizer")
    print("=" * 60)
    print("\n[1] Enskild URL")
    print("[2] Batch från fil (CSV/TXT)")
    choice = input("\nVälj läge (1/2): ").strip()

    if choice == '2':
        # Batch mode
        print("\n💡 Filformat som stöds:")
        print("   CSV: Kolumn med namn 'url', 'URL', 'link' eller första kolumnen")
        print("   TXT: En URL per rad\n")
        file_path = input("📁 Ange sökväg till fil: ").strip()

        urls = load_urls_from_file(file_path)
        if not urls:
            print("\n❌ Inga giltiga URLs hittades. Avslutar.\n")
            return

        print(f"\n✅ Hittade {len(urls)} URLs att processa")

        # Extract brand from first URL
        brand_name = extract_brand_from_url(urls[0])
        SEO_RULES['meta_title']['brand_name'] = brand_name
        print(f"🏷️  Detekterat brand: {brand_name}")

        # Initialize components
        print("\n🔧 Initierar...")
        scraper = ProductScraper()
        optimizer = SEOOptimizer()
        validator = SEOValidator()

        results = []
        for i, url in enumerate(urls, 1):
            print(f"\n{'='*60}")
            print(f"[{i}/{len(urls)}] {url[:50]}...")
            print('='*60)

            try:
                result = process_url(url, scraper, optimizer, validator, verbose=True)
                results.append(result)
                print(f"✅ Klar - Keyword: {result['AI_Valt_Keyword']}")
            except Exception as e:
                logger.error(f"Fel vid {url}: {e}")
                print(f"❌ Fel: {e}")
                results.append({
                    'URL': url,
                    'Status': f'FEL: {str(e)[:50]}'
                })

        # Cleanup
        print("\n🧹 Stänger browser...")
        scraper.close()

        # Save results
        print(f"\n{'='*60}")
        print(f"✅ BATCH KLAR - {len(results)} URLs processade")
        print('='*60)

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(OUTPUT_DIR, f"batch_{timestamp}.csv")

        df = pd.DataFrame(results)
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n✅ Resultat sparade till: {output_file}")

    else:
        # Single URL mode
        print("\n💡 Tips: Klistra in en produkt-URL direkt")
        print("   Exempel: https://example.com/products/min-produkt\n")

        product_url = input("📝 Ange produkt-URL: ").strip()

        if not product_url:
            print("\n❌ Ingen URL angiven. Avslutar.\n")
            return

        if not product_url.startswith(('http://', 'https://')):
            print("\n❌ URL måste börja med http:// eller https://\n")
            return

        brand_name = extract_brand_from_url(product_url)
        SEO_RULES['meta_title']['brand_name'] = brand_name

        print(f"\n🎯 Processar: {product_url}")
        print(f"🏷️  Detekterat brand: {brand_name}")

        print("\n🔧 Initierar...")
        scraper = ProductScraper()
        optimizer = SEOOptimizer()
        validator = SEOValidator()

        print(f"\n{'='*60}")
        print("Hämtar produktdata...")
        print('='*60)

        result = process_url(product_url, scraper, optimizer, validator, verbose=True)

        print("\n🧹 Stänger browser...")
        scraper.close()

        print(f"\n{'='*60}")
        print("✅ RESULTAT")
        print('='*60)

        print(f"\n🔑 AI-valt keyword: {result['AI_Valt_Keyword']}")
        print(f"\n📝 NY Meta Title ({result['Title_Längd']} tecken):")
        print(f"   {result['NY_Title']}")
        print(f"\n📝 NY Meta Description ({result['Desc_Längd']} tecken):")
        print(f"   {result['NY_Desc']}")
        print(f"\n📊 Status: {result['Status']}")

        save = input("\n💾 Spara till CSV? (ja/nej): ").strip().lower()
        if save in ['ja', 'j', 'yes', 'y']:
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(OUTPUT_DIR, f"single_{timestamp}.csv")

            df = pd.DataFrame([result])
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"\n✅ Sparad till: {output_file}")

    print(f"\n📝 Logg sparad i: {log_file}\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Avbrutet av användare (Ctrl+C)\n")
        sys.exit(0)
    except Exception as e:
        logger.exception("Fatal error:")
        print(f"\n❌ Ett oväntat fel uppstod: {e}")
        print("Se loggfilen för mer detaljer.\n")
        sys.exit(1)
