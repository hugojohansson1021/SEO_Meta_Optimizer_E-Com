"""OpenAI integration for SEO optimization"""
import json
import logging
from typing import Dict
import httpx
from openai import OpenAI
from .config import OPENAI_API_KEY, OPENAI_MODEL, SEO_RULES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SEOOptimizer:
    def __init__(self):
        # Initialize OpenAI client with custom httpx client (fixes proxies error)
        http_client = httpx.Client(
            timeout=60.0,
            follow_redirects=True,
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        
        self.client = OpenAI(
            api_key=OPENAI_API_KEY,
            http_client=http_client
        )
        
        self.model = OPENAI_MODEL
        self.rules = SEO_RULES
        logger.info("✅ OpenAI client initialized successfully")

    def select_best_keyword(self, h1: str, product_description: str) -> str:
        """
        Använd AI för att välja det bästa SEO-keywordet från H1 och beskrivning

        Args:
            h1: Produktens H1-tagg
            product_description: Produktbeskrivning

        Returns:
            Optimalt keyword (2-4 ord)
        """
        prompt = f"""Du är en SEO-expert. Analysera denna produkt och välj det BÄSTA sökordet (keyword) för SEO.

REGLER:
1. Keywordet ska vara 2-4 ord långt
2. Välj ordet människor faktiskt söker på (inte märkesnamn eller produktkoder)
3. Prioritera konkreta, beskrivande ord
4. Använd svenska stavning
5. Tänk: "Vad skulle jag googla om jag ville köpa detta?"

PRODUKTDATA:
H1: {h1}
Beskrivning: {product_description[:300]}

EXEMPEL PÅ BRA KEYWORDS:
- "Julstjärna koppar" (inte "Classic Stjärna X2341")
- "LED-ljusslinga vit" (inte "Pisello Garland Model A")
- "Gravljus LED" (inte "Memorial Light Series 3")

Svara ENDAST med keywordet, ingen annan text.
Exempel svar: "Julstjärna koppar"
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Du är en SEO-expert. Svara ENDAST med det optimala keywordet, ingen förklaring."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=50
            )

            keyword = response.choices[0].message.content.strip()

            # Cleanup (remove quotes, extra spaces)
            keyword = keyword.strip('"').strip("'").strip()

            logger.info(f"AI valde keyword: '{keyword}' (från H1: '{h1}')")
            return keyword

        except Exception as e:
            logger.error(f"Keyword selection failed: {e}")
            # Fallback till H1 om API failar
            return h1

    def generate_meta_tags(self, product_data: Dict[str, str]) -> Dict[str, str]:
        """Generate optimized meta title and description using OpenAI"""
        
        # Check if current meta tags are already optimal
        current_title_len = len(product_data.get('existing_title', ''))
        current_desc_len = len(product_data.get('existing_description', ''))
        
        if (self.rules['meta_title']['min_length'] <= current_title_len <= self.rules['meta_title']['max_length'] and
            self.rules['meta_description']['min_length'] <= current_desc_len <= self.rules['meta_description']['max_length']):
            logger.info(f"Meta tags already optimal for {product_data['url']}")
            # Still select keyword for tracking purposes
            h1 = product_data.get('h1', '').strip()
            description = product_data.get('product_description', '')
            selected_keyword = self.select_best_keyword(h1, description) if h1 else h1
            return {
                'selected_keyword': selected_keyword,
                'new_title': product_data['existing_title'],
                'new_description': product_data['existing_description'],
                'title_length': current_title_len,
                'desc_length': current_desc_len,
                'status': 'Meta titel och meta beskrivning ser bra ut'
            }

        # Use AI to select best keyword from H1 and description
        h1 = product_data.get('h1', '').strip()
        description = product_data.get('product_description', '')

        if not h1:
            return {
                'selected_keyword': '',
                'new_title': '',
                'new_description': '',
                'title_length': 0,
                'desc_length': 0,
                'status': 'Saknar H1 - Kan inte generera'
            }

        # Let AI choose optimal keyword
        keyword = self.select_best_keyword(h1, description)
        
        # Build prompt
        prompt = self._build_prompt(keyword, product_data)
        
        try:
            # Call OpenAI API with retry logic
            max_attempts = 3
            for attempt in range(max_attempts):
                try:
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {
                                "role": "system",
                                "content": "Du är en SEO-expert som följer instruktioner exakt. Svara alltid med valid JSON."
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        temperature=0.3,
                        max_tokens=500
                    )
                    break  # Success, exit retry loop
                except Exception as e:
                    if attempt < max_attempts - 1:
                        logger.warning(f"API call failed (attempt {attempt + 1}/{max_attempts}): {e}")
                        import time
                        time.sleep(2 ** attempt)  # Exponential backoff
                    else:
                        raise
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON response
            result = self._parse_response(content)
            
            # Validate lengths
            actual_title_len = len(result['title'])
            actual_desc_len = len(result['description'])

            # Check if within bounds
            title_ok = self.rules['meta_title']['min_length'] <= actual_title_len <= self.rules['meta_title']['max_length']
            desc_ok = self.rules['meta_description']['min_length'] <= actual_desc_len <= self.rules['meta_description']['max_length']

            # Build status message
            status_parts = []
            if not title_ok:
                if actual_title_len < self.rules['meta_title']['min_length']:
                    status_parts.append(f"⚠️ Title för kort ({actual_title_len} tecken, behöver {self.rules['meta_title']['min_length']}-{self.rules['meta_title']['max_length']})")
                else:
                    status_parts.append(f"⚠️ Title för lång ({actual_title_len} tecken)")
                logger.warning(f"Title out of bounds: {actual_title_len} chars - '{result['title']}'")

            if not desc_ok:
                if actual_desc_len < self.rules['meta_description']['min_length']:
                    status_parts.append(f"Desc för kort ({actual_desc_len} tecken)")
                else:
                    status_parts.append(f"Desc för lång ({actual_desc_len} tecken)")
                logger.warning(f"Description out of bounds: {actual_desc_len} chars")

            status = ' | '.join(status_parts) if status_parts else 'Genererad'

            return {
                'selected_keyword': keyword,
                'new_title': result['title'],
                'new_description': result['description'],
                'title_length': actual_title_len,
                'desc_length': actual_desc_len,
                'status': status
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response as JSON: {e}")
            logger.error(f"Response content: {content}")
            return {
                'selected_keyword': keyword,
                'new_title': '',
                'new_description': '',
                'title_length': 0,
                'desc_length': 0,
                'status': 'Error: Invalid AI response'
            }
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return {
                'selected_keyword': keyword if 'keyword' in locals() else '',
                'new_title': '',
                'new_description': '',
                'title_length': 0,
                'desc_length': 0,
                'status': f'Error: {str(e)}'
            }
    
    def _build_prompt(self, keyword: str, product_data: Dict[str, str]) -> str:
        """Build the prompt for OpenAI"""
        h1 = product_data.get('h1', '')
        brand_suffix = f" {self.rules['meta_title']['brand_separator']} {self.rules['meta_title']['brand_name']}"
        brand_suffix_length = len(brand_suffix)

        return f"""Du är en SEO-expert. Skapa PERFEKTA meta tags för denna produkt.

KRITISK REGEL FÖR META TITLE:
Meta title MÅSTE vara EXAKT 50-60 tecken totalt. ALDRIG kortare än 50!

STRUKTUR:
"{keyword}" + BESKRIVANDE TEXT + "{brand_suffix}"

EXEMPEL PÅ RÄTT (50-60 tecken):
✅ "Glaskupa Vit 20cm - ORSA Design för Takfäste | A-ljus" (55 tecken)
✅ "Julstjärna Koppar - Classic Design Adventsfönster | A-ljus" (61 tecken - ok!)
✅ "LED Ljusslinga Vit - 10m Utomhusbruk Vattentät | A-ljus" (58 tecken)

EXEMPEL PÅ FEL (för korta):
❌ "Glaskupa vit 20cm | A-ljus" (26 tecken) - FÖR KORT!
❌ "Julstjärna koppar | A-ljus" (27 tecken) - FÖR KORT!
❌ "LED ljusslinga | A-ljus" (24 tecken) - FÖR KORT!

SÅ HÄR SKAPAR DU TITELN:
1. Börja med keyword: "{keyword}"
2. Lägg till BESKRIVANDE information från H1 och produktbeskrivning:
   - Produktnamn/modell (ex: "ORSA Design")
   - Användningsområde (ex: "för Takfäste", "Adventsfönster", "Utomhusbruk")
   - Egenskaper (ex: "Vattentät", "Classic Design", "Modern")
3. Avsluta med: "{brand_suffix}" (detta är {brand_suffix_length} tecken)
4. Räkna EXAKT antal tecken - måste vara 50-60!

HÅRDA REGLER:
1. Meta Title:
   - MINST 50 tecken, MAX 60 tecken
   - Börja med keyword: "{keyword}"
   - Lägg till beskrivande mellantext (se exempel ovan)
   - Avsluta med: "{brand_suffix}"
   - OM titeln blir under 50 tecken: LÄGG TILL MER BESKRIVANDE TEXT!

2. Meta Description:
   - EXAKT 150-160 tecken
   - Börja med keyword: "{keyword}"
   - Inkludera Call-to-Action
   - Beskriv produktens värde/användning

3. 3-KING STRATEGI:
   - Keyword "{keyword}" ska vara i BÖRJAN av både title och description
   - Använd EXAKT keyword-match

DATA:
- Primary keyword: {keyword}
- Ursprunglig H1: {h1}
- Produktbeskrivning: {product_data.get('product_description', 'Ingen beskrivning')[:500]}
- Befintlig title: {product_data.get('existing_title', 'Ingen')}

VIKTIGT:
1. Räkna tecken NOGGRANT
2. Använd information från H1 och beskrivning för att fylla ut titeln
3. Titeln måste vara beskrivande OCH inom 50-60 tecken
4. Svara ENDAST med giltig JSON:

{{
  "title": "din genererade title här",
  "description": "din genererade description här",
  "title_length": antal_tecken_i_title,
  "desc_length": antal_tecken_i_description
}}"""
    
    def _parse_response(self, content: str) -> Dict[str, any]:
        """Parse OpenAI response, handling markdown code blocks"""
        # Remove markdown code blocks if present
        content = content.strip()
        
        # Remove ```json and ``` if present
        if content.startswith('```'):
            lines = content.split('\n')
            # Remove first line if it's ```json or ```
            if lines[0].strip() in ['```json', '```']:
                lines = lines[1:]
            # Remove last line if it's ```
            if lines[-1].strip() == '```':
                lines = lines[:-1]
            content = '\n'.join(lines)
        
        # Parse JSON
        return json.loads(content.strip())