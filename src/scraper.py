"""Stealth web scraping with human-like behavior"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import random
import logging
import re
from typing import List, Dict, Optional
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from fake_useragent import UserAgent
from .config import (
    REQUEST_TIMEOUT, MAX_RETRIES, RETRY_DELAY,
    MIN_DELAY_BETWEEN_PAGES, MAX_DELAY_BETWEEN_PAGES,
    MIN_SCROLL_DELAY, MAX_SCROLL_DELAY
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProductScraper:
    def __init__(self, use_playwright=True):
        self.use_playwright = use_playwright
        self.ua = UserAgent()
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.ua.random})
        self.playwright = None
        self.browser = None
        self.context = None
        self._is_closed = False

        if use_playwright:
            self._init_stealth_browser()
    
    def _init_stealth_browser(self):
        """Initialize a stealth browser that looks like a real user"""
        # Clean up any existing instances first
        if self.playwright or self.browser or self.context:
            logger.debug("Cleaning up existing browser before reinitializing...")
            try:
                if self.context:
                    self.context.close()
                if self.browser:
                    self.browser.close()
                if self.playwright:
                    self.playwright.stop()
            except Exception as e:
                logger.debug(f"Error during pre-init cleanup: {e}")
            finally:
                self.playwright = None
                self.browser = None
                self.context = None

        self._is_closed = False

        self.playwright = sync_playwright().start()
        
        # Launch browser with realistic settings
        self.browser = self.playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--no-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process'
            ]
        )
        
        # Create context with realistic viewport and settings
        self.context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=self.ua.chrome,
            locale='sv-SE',
            timezone_id='Europe/Stockholm',
            permissions=['geolocation'],
            geolocation={'longitude': 18.0686, 'latitude': 59.3293},  # Stockholm
            color_scheme='light',
            device_scale_factor=1,
            has_touch=False,
            is_mobile=False,
            java_script_enabled=True,
            # Extra stealth settings
            extra_http_headers={
                'Accept-Language': 'sv-SE,sv;q=0.9,en-US;q=0.8,en;q=0.7',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
        )
        
        logger.info("🥷 Stealth browser initialized with Swedish user profile")
    
    def close(self):
        """Cleanup Playwright resources - call this explicitly when done"""
        if self._is_closed:
            return

        try:
            logger.info("Closing browser...")
            if self.context:
                self.context.close()
                self.context = None
            if self.browser:
                self.browser.close()
                self.browser = None
            if self.playwright:
                self.playwright.stop()
                self.playwright = None
            self._is_closed = True
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.debug(f"Error during cleanup: {e}")

    def __del__(self):
        """Cleanup Playwright resources on object destruction"""
        self.close()
    
    def _human_delay(self, min_delay=None, max_delay=None):
        """Simulate human-like delay"""
        min_d = min_delay or MIN_DELAY_BETWEEN_PAGES
        max_d = max_delay or MAX_DELAY_BETWEEN_PAGES
        delay = random.uniform(min_d, max_d)
        time.sleep(delay)
    
    def _smooth_scroll(self, page):
        """Simulate human-like scrolling"""
        if page.is_closed():
            return
        
        try:
            # Get page height
            page_height = page.evaluate("document.body.scrollHeight")
            viewport_height = page.viewport_size['height']
            
            # Scroll in chunks
            current_position = 0
            scroll_attempts = 0
            max_scrolls = 5  # Limit scrolls to avoid infinite loops
            
            while current_position < page_height and scroll_attempts < max_scrolls:
                if page.is_closed():
                    break
                    
                # Random scroll distance (300-800px)
                scroll_distance = random.randint(300, 800)
                current_position += scroll_distance
                
                # Scroll
                page.evaluate(f"window.scrollTo(0, {current_position})")
                
                # Random delay between scrolls
                time.sleep(random.uniform(MIN_SCROLL_DELAY, MAX_SCROLL_DELAY))
                
                # Sometimes pause longer (like a human reading)
                if random.random() < 0.3:
                    time.sleep(random.uniform(0.5, 1.0))
                
                scroll_attempts += 1
            
            # Scroll back to top
            if not page.is_closed():
                page.evaluate("window.scrollTo(0, 0)")
                time.sleep(0.5)
            
        except Exception as e:
            logger.debug(f"Scroll failed: {e}")
    
    def _simulate_human_behavior(self, page):
        """Simulate realistic human browsing behavior"""
        if page.is_closed():
            return
            
        try:
            # Random mouse movements (fewer to avoid issues)
            for _ in range(random.randint(1, 2)):
                if page.is_closed():
                    break
                x = random.randint(100, 1000)
                y = random.randint(100, 600)
                page.mouse.move(x, y)
                time.sleep(random.uniform(0.1, 0.2))
                
        except Exception as e:
            logger.debug(f"Human behavior simulation failed: {e}")
    
    def _inject_stealth_scripts(self, page):
        """Inject anti-detection scripts"""
        page.add_init_script("""
            // Webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Chrome property
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['sv-SE', 'sv', 'en-US', 'en']
            });
            
            // Permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)
    
    def get_page_playwright(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch page using stealth Playwright"""
        max_attempts = 2

        for attempt in range(max_attempts):
            # Check if browser is still alive, reinitialize if needed
            if not self.context or not self.browser or self._is_closed:
                logger.warning("Browser context was closed, reinitializing...")
                try:
                    self._init_stealth_browser()
                except Exception as e:
                    logger.error(f"Failed to reinitialize browser: {e}")
                    if attempt < max_attempts - 1:
                        logger.info("Retrying with fresh browser...")
                        time.sleep(2)
                        continue
                    return None

            page = None
            try:
                # Verify context is still usable
                if not self.context or not hasattr(self.context, 'new_page'):
                    raise Exception("Context is not valid")

                page = self.context.new_page()
            
                # Inject anti-detection scripts BEFORE navigation
                self._inject_stealth_scripts(page)

                # Navigate with longer timeout
                logger.info(f"🌐 Navigating to: {url} (attempt {attempt + 1}/{max_attempts})")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)  # 60 sec timeout
                except PlaywrightTimeout:
                    logger.warning("Page load timeout, trying to continue anyway...")

                # Wait for page to stabilize
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except PlaywrightTimeout:
                    logger.debug("Network idle timeout (normal for some sites)")

                # Additional wait for dynamic content
                page.wait_for_timeout(3000)  # Wait 3 seconds

                # Try to scroll (with better error handling)
                try:
                    self._smooth_scroll(page)
                except Exception as e:
                    logger.warning(f"Scroll simulation failed: {e}")

                # Try mouse movements (with better error handling)
                try:
                    self._simulate_human_behavior(page)
                except Exception as e:
                    logger.warning(f"Human behavior simulation failed: {e}")

                # Get HTML content
                content = page.content()

                # Close page properly
                if page and not page.is_closed():
                    page.close()

                # Human delay before next request
                self._human_delay()

                return BeautifulSoup(content, 'lxml')

            except Exception as e:
                logger.error(f"Playwright error for {url} (attempt {attempt + 1}/{max_attempts}): {e}")

                # Mark context as potentially bad
                if "closed" in str(e).lower() or "crashed" in str(e).lower():
                    logger.warning("Browser appears to be in bad state, will reinitialize on retry")
                    self._is_closed = True
                    try:
                        if self.context:
                            self.context.close()
                        if self.browser:
                            self.browser.close()
                        if self.playwright:
                            self.playwright.stop()
                    except Exception as cleanup_err:
                        logger.debug(f"Cleanup error: {cleanup_err}")
                    finally:
                        self.context = None
                        self.browser = None
                        self.playwright = None

                # Make sure page is closed
                if page and not page.is_closed():
                    try:
                        page.close()
                    except:
                        pass

                # Retry if we have attempts left
                if attempt < max_attempts - 1:
                    logger.info(f"Retrying in 3 seconds...")
                    time.sleep(3)
                    continue

                return None

        # If we get here, all attempts failed
        return None
    
    def get_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a webpage"""
        if self.use_playwright:
            return self.get_page_playwright(url)
        
        # Fallback to requests (with stealth headers)
        for attempt in range(MAX_RETRIES):
            try:
                # Randomize headers
                headers = {
                    'User-Agent': self.ua.random,
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'sv-SE,sv;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Cache-Control': 'max-age=0'
                }
                
                response = self.session.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                
                # Human delay
                self._human_delay()
                
                return BeautifulSoup(response.content, 'lxml')
                
            except requests.RequestException as e:
                logger.warning(f"Attempt {attempt + 1}/{MAX_RETRIES} failed for {url}: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (attempt + 1))  # Exponential backoff
                else:
                    logger.error(f"Failed to fetch {url} after {MAX_RETRIES} attempts")
                    return None
    
    def is_product_url(self, url: str) -> bool:
        """
        Validate if URL is actually a product page
        Filters out: login, cart, checkout, categories, account pages
        """
        url_lower = url.lower()
        
        # Blacklist patterns - EXCLUDE these
        blacklist = [
            '/mitt-konto',
            '/my-account',
            '/login',
            '/lost-password',
            '/kassa',
            '/checkout',
            '/cart',
            '/varukorg',
            '/kategorier/',
            '/categories/',
            '/category/',
            '/kategori/',
            '/collections/',  # Shopify collections
            '/search',
            '/sok',
            '/kontakt',
            '/contact',
            '/om-oss',
            '/about',
            '/terms',
            '/privacy',
            '/integritet',
            '/cookiepolicy'
        ]
        
        # Check blacklist
        if any(pattern in url_lower for pattern in blacklist):
            return False
        
        # Exclude URLs with query parameters (usually filters/search)
        if '?' in url and 'produkt' not in url_lower and 'product' not in url_lower:
            return False
        
        # Whitelist patterns - MUST have one of these
        whitelist_patterns = [
            '/produkt/',
            '/product/',
            '/produkter/',
            '/products/',
            '-p\\d+',  # Ends with -p12345
        ]
        
        # Check whitelist
        if any(re.search(pattern, url_lower) for pattern in whitelist_patterns):
            return True
        
        return False
    
    def extract_product_urls(self, category_url: str) -> List[str]:
        """Extract all product URLs from a category page"""
        logger.info(f"🔍 Scraping category: {category_url}")
        soup = self.get_page(category_url)
        
        if not soup:
            return []
        
        product_urls = set()
        base_domain = f"{urlparse(category_url).scheme}://{urlparse(category_url).netloc}"
        
        # Find ALL links
        all_links = soup.find_all('a', href=True)
        logger.info(f"📊 Found {len(all_links)} total links on page")
        
        # Filter only product links
        for link in all_links:
            href = link.get('href', '')
            if not href:
                continue
            
            # Make absolute URL
            full_url = urljoin(base_domain, href)
            
            # Validate it's a product URL
            if self.is_product_url(full_url):
                product_urls.add(full_url)
        
        # Remove duplicates and sort
        product_urls = sorted(list(product_urls))
        
        logger.info(f"✅ Found {len(product_urls)} valid product URLs")
        
        # Debug: print first 5 URLs
        if product_urls:
            logger.info("📦 Sample product URLs:")
            for url in product_urls[:5]:
                logger.info(f"   • {url}")
        else:
            logger.warning("⚠️  No product URLs found!")
            logger.info("🔍 Sample links for debugging:")
            sample_links = [a.get('href') for a in all_links[:10] if a.get('href')]
            for sample in sample_links[:10]:
                logger.info(f"   • {sample}")
        
        return product_urls
    
    def extract_product_data(self, product_url: str) -> Dict[str, str]:
        """Extract SEO data from a product page"""
        logger.info(f"📄 Scraping product: {product_url}")

        # Check if browser is still alive, reinitialize if needed
        if self.use_playwright and (not self.context or not self.browser or self._is_closed):
            logger.warning("Browser context was closed, reinitializing...")
            try:
                self._init_stealth_browser()
            except Exception as e:
                logger.error(f"Failed to reinitialize browser: {e}")
                return {
                    'url': product_url,
                    'status': 'Error: Browser initialization failed'
                }

        # Special handling for Playwright to ensure JS loads
        page = None
        try:
            # Verify context is still usable
            if not self.context or not hasattr(self.context, 'new_page'):
                raise Exception("Context is not valid, reinitializing...")

            page = self.context.new_page()

            # Inject stealth scripts
            self._inject_stealth_scripts(page)

            # Navigate and wait for DOM to be ready
            logger.debug(f"Loading: {product_url}")
            try:
                page.goto(product_url, wait_until="domcontentloaded", timeout=60000)
            except PlaywrightTimeout:
                logger.warning("Page load timeout, trying to continue anyway...")

            # Wait extra time for Shopify to render
            page.wait_for_timeout(5000)  # 5 seconds

            # Try to wait for common product selectors
            try:
                page.wait_for_selector('h1, .product-title, [class*="product"]', timeout=5000)
            except PlaywrightTimeout:
                logger.warning("Product selectors didn't load")

            # Get HTML
            content = page.content()
            soup = BeautifulSoup(content, 'lxml')

            # Close page
            if page and not page.is_closed():
                page.close()

        except Exception as e:
            logger.error(f"Failed to load product page: {e}")
            if page and not page.is_closed():
                try:
                    page.close()
                except:
                    pass

            # Even if page load fails, try to extract product name from URL
            url_parts = product_url.rstrip('/').split('/')
            fallback_h1 = ""
            if 'products' in url_parts:
                product_slug = url_parts[-1]
                fallback_h1 = product_slug.replace('-', ' ').title()
                logger.info(f"Page load failed, using URL-based title: {fallback_h1}")

            return {
                'url': product_url,
                'existing_title': '',
                'existing_description': '',
                'h1': fallback_h1,
                'product_description': '',
                'issues': 'OK' if fallback_h1 else 'Saknar H1',
                'status': f'Error: Failed to fetch page (using URL fallback)' if fallback_h1 else 'Error: Failed to fetch page'
            }

        data = {'url': product_url}

        # Extract meta title
        meta_title = soup.find('title')
        data['existing_title'] = meta_title.get_text(strip=True) if meta_title else ""
        if data['existing_title']:
            logger.debug(f"✓ Found existing title: {data['existing_title'][:50]}...")
        else:
            logger.warning("⚠️  No existing title found on page")

        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if not meta_desc:
            meta_desc = soup.find('meta', attrs={'property': 'og:description'})
        data['existing_description'] = meta_desc.get('content', '').strip() if meta_desc else ""
        if data['existing_description']:
            logger.debug(f"✓ Found existing description: {data['existing_description'][:50]}...")
        else:
            logger.warning("⚠️  No existing description found on page")

        # Extract H1 - Try multiple selectors for Shopify
        h1_selectors = [
            'h1',
            '.product-title',
            '.product__title',
            '[class*="ProductTitle"]',
            '[class*="product-title"]',
            'h1[class*="title"]',
            '.product-single__title'
        ]

        h1_text = ""
        for selector in h1_selectors:
            h1_elem = soup.select_one(selector)
            if h1_elem:
                h1_text = h1_elem.get_text(strip=True)
                if h1_text:
                    logger.debug(f"Found H1 using selector '{selector}': {h1_text}")
                    break

        # Fallback: Use product name from URL if no H1 found
        if not h1_text:
            logger.warning(f"No H1 found on page, using URL fallback")
            # Extract from URL: /products/classic-stjarna-koppar → "Classic Stjarna Koppar"
            url_parts = product_url.rstrip('/').split('/')
            if 'products' in url_parts:
                product_slug = url_parts[-1]
                # Clean up slug: replace hyphens, capitalize
                h1_text = product_slug.replace('-', ' ').title()
                logger.info(f"✓ Using URL-based title: {h1_text}")
            else:
                logger.error(f"Could not extract H1 from URL: {product_url}")

        data['h1'] = h1_text

        # Extract product description
        desc_selectors = [
            '.product-description',
            '.product__description',
            '.product-content',
            '.product-info',
            '[class*="ProductDescription"]',
            '[class*="product-description"]',
            '.woocommerce-product-details__short-description',
            '[itemprop="description"]',
            '.entry-content',
            '.description',
            'div[class*="desc"]',
            '.product_description',
            '#product-description'
        ]

        product_desc = ""
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                text = desc_elem.get_text(strip=True)
                if len(text) > 50:
                    product_desc = text[:1000]
                    break

        # Fallback: Use meta description if no product description
        if not product_desc and data.get('existing_description'):
            product_desc = data['existing_description']

        data['product_description'] = product_desc

        # Status checks
        issues = []
        if not data['h1']:
            issues.append("Saknar H1")
        if not data['product_description']:
            issues.append("Saknar produktbeskrivning")

        data['issues'] = ", ".join(issues) if issues else "OK"

        # Add small delay
        self._human_delay(2, 4)

        return data