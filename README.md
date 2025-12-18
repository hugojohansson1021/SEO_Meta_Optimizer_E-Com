# SEO Meta Tag Optimizer

Automatisera SEO-optimering av e-handelsprodukter med AI.

## 🚀 Installation
```bash
# 1. Klona/skapa projektet
mkdir seo-optimizer && cd seo-optimizer

# 2. Skapa virtual environment
python3 -m venv venv

# 3. Aktivera venv
source venv/bin/activate  # Mac/Linux
# ELLER
venv\Scripts\activate  # Windows

# 4. Installera dependencies
pip install -r requirements.txt

# 5. Konfigurera API key
cp .env
# Redigera .env och lägg till din OpenAI API key
```

## ⚙️ Konfiguration

Redigera `.env`:
```bash
OPENAI_API_KEY=sk-din-api-nyckel-här
OPENAI_MODEL=gpt-4o-mini
```

## 📖 Användning
```bash
python main.py
```

Ange kategori-URL när du blir tillfrågad, t.ex.:
```
https://example.com/kategori/vandringsjackor/
```

## 📊 Output

CSV-fil genereras i `output/` mappen med kolumner:
- URL
- Befintlig_Title
- Befintlig_Desc
- Befintlig_H1
- NY_Title
- NY_Desc
- Title_Längd
- Desc_Längd
- Keyword
- Status

## 🔧 SEO-regler

- **Meta Title**: 50-60 tecken, keyword först, brand sist (pipe separator)
- **Meta Description**: 150-160 tecken, keyword först, inkluderar CTA
- **3-King Strategi**: Samma keyword i title, description och H1

## 📝 Loggar

Alla körningar loggas i `logs/` mappen.

## 🛠️ Felsökning

**"Saknar H1"**: Produktsidan saknar H1-tagg  
**"Saknar produktbeskrivning"**: Ingen beskrivning hittades  
**"Meta titel och meta beskrivning ser bra ut"**: Redan optimalt  

## 💰 Kostnader

GPT-4o-mini: ~$0.15/1M input tokens, $0.60/1M output tokens  
Uppskattat: ~$0.01-0.02 per 100 produkter

## 📄 Licens

MIT