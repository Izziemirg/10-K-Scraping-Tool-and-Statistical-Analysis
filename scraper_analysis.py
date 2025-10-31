from google.colab import files
import os

# Create folder for uploads
os.makedirs('10k_files', exist_ok=True)
os.chdir('10k_files')

# Upload files
print("📁 Click 'Choose Files' and select all your 10-K HTML files")
uploaded = files.upload()

print(f"\n✓ Uploaded {len(uploaded)} files:")
for filename in uploaded.keys():
    print(f"  • {filename}")

#DoorDash Specific

import re
from collections import defaultdict
from html.parser import HTMLParser
import pandas as pd

# ============================================================================
# YOUR KEYWORD LIST (38 keywords)
# ============================================================================

KEYWORDS = {
    'Business Risk': [
        'regulation',
        'regulatory',
        'compliance',
        'privacy',
        'competitor',
        'competitors',
        'risk',
        'acquisition',
        'litigation',
    ],
    'Business Risk - Phrase': [
        'new markets',
    ],
    'Strategic': [
        'platform',
        'technology',
        'tech',
        'system',
        'cybersecurity',
        'merchant',
        'merchants',
        'dasher',
        'future',
        'result',
        'results',
    ],
    'Core Business': [
        'innovation',
        'value',
        'experience',
        'quality',
        'affordable',
        'convenience',
        'revenue',
        'cost',
        'market',
        'markets',
        'launch',
        'growth',
    ],
    'Technology': [
        'automated',
        'autonomous',
        'cloud',
        'application',
        'software',
        'mobile',
    ],
}

# ============================================================================
# HTML PARSER
# ============================================================================

class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
    
    def handle_data(self, data):
        self.text.append(data)
    
    def get_text(self):
        return ' '.join(self.text)

# ============================================================================
# IMPROVED EXTRACTION
# ============================================================================

def extract_risk_factors_from_html(filepath):
    """Extract Risk Factors section - IMPROVED VERSION"""
    print(f"  📄 Reading {filepath}...")
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Strip HTML
        stripper = HTMLStripper()
        stripper.feed(content)
        text = stripper.get_text()
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        
        print(f"  📝 Extracted {len(text):,} characters")
        
        # IMPROVED PATTERNS - Try multiple extraction strategies
        patterns = [
            # Pattern 1: Look for "Item 1A. Risk Factors" until "Item 1B"
            r'Item\s+1A\s*\.?\s*Risk\s+Factors\s+(.*?)\s+Item\s+1B',
            
            # Pattern 2: Look for "Item 1A" until "Item 1B" or "Item 2"
            r'Item\s+1A\s*\.?[^A-Z]*?(.*?)\s+(?:Item\s+1B|Item\s+2\s*\.?\s*Properties)',
            
            # Pattern 3: Start from "Risk Factors Summary" or similar
            r'Risk\s+Factors.*?Summary.*?(.*?)\s+(?:Item\s+1B|Unresolved\s+Staff)',
            
            # Pattern 4: Simpler - just "Risk Factors" to "Item 1B"
            r'Risk\s+Factors\s+(.*?)\s+Item\s+1B',
            
            # Pattern 5: Very broad - Item 1A to Item 1B/2
            r'(?:Item|ITEM)\s+1A(.*?)(?:Item|ITEM)\s+(?:1B|2)',
        ]
        
        for i, pattern in enumerate(patterns, 1):
            print(f"  🔍 Trying extraction pattern {i}...")
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            
            if match:
                risk_text = match.group(1).strip()
                
                # Count words
                words = re.findall(r'\b[a-zA-Z]+\b', risk_text.lower())
                word_count = len(words)
                
                # Must have at least 1000 words to be valid (Risk Factors sections are long)
                if word_count >= 1000:
                    page_count = max(1, round(word_count / 500))
                    print(f"  ✅ SUCCESS! Found {word_count:,} words (~{page_count} pages)")
                    return risk_text, word_count, page_count
                else:
                    print(f"  ⚠️  Pattern {i} matched but only {word_count} words (too short, skipping)")
        
        # If nothing worked, try one more very aggressive approach
        print(f"  🔧 Trying aggressive fallback extraction...")
        
        # Find the position of "Item 1A" and "Item 1B"
        item1a_pos = text.lower().find('item 1a')
        item1b_pos = text.lower().find('item 1b', item1a_pos + 100)
        
        if item1a_pos != -1 and item1b_pos != -1:
            # Extract everything between them
            risk_text = text[item1a_pos:item1b_pos].strip()
            
            # Remove the "Item 1A" header itself (first 100 chars or so)
            risk_text = risk_text[100:]
            
            words = re.findall(r'\b[a-zA-Z]+\b', risk_text.lower())
            word_count = len(words)
            
            if word_count >= 1000:
                page_count = max(1, round(word_count / 500))
                print(f"  ✅ FALLBACK SUCCESS! Found {word_count:,} words (~{page_count} pages)")
                return risk_text, word_count, page_count
        
        print(f"  ❌ Could not extract Risk Factors section")
        return None, 0, 0
        
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return None, 0, 0


def count_keyword(text, keyword):
    """Count keyword occurrences with word boundaries"""
    text_lower = text.lower()
    pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
    matches = re.findall(pattern, text_lower)
    return len(matches)


def infer_company_and_year(filename):
    """Infer company and year from filename - FIXED"""
    filename_lower = filename.lower()
    
    # Detect company
    if 'doordash' in filename_lower or 'dash' in filename_lower:
        company = 'DoorDash'
    elif 'uber' in filename_lower:
        company = 'Uber'
    elif 'instacart' in filename_lower or 'maplebear' in filename_lower:
        company = 'Instacart'
    else:
        company = 'Unknown'
    
    # Detect year - IMPROVED (looks for full 4-digit year)
    year_match = re.search(r'(2019|2020|2021|2022|2023|2024)', filename)
    if year_match:
        year = year_match.group(1)
    else:
        year = 'Unknown'
    
    return company, year


def analyze_file(filepath, company, year):
    """Analyze a single 10-K file"""
    print(f"\n{'='*70}")
    print(f"📊 Analyzing: {company} {year}")
    print(f"{'='*70}")
    
    # Extract Risk Factors
    risk_text, word_count, page_count = extract_risk_factors_from_html(filepath)
    
    if not risk_text:
        print(f"  ⚠️  Skipping {company} {year} - could not extract Risk Factors")
        return []
    
    # Count all keywords
    results = []
    
    for classification, keywords in KEYWORDS.items():
        for keyword in keywords:
            count = count_keyword(risk_text, keyword)
            normalized_1000 = (count / word_count * 1000) if word_count > 0 else 0
            normalized_page = (count / page_count) if page_count > 0 else 0
            
            results.append({
                'company': company,
                'year': year,
                'classification': classification,
                'keyword': keyword,
                'count': count,
                'word_count': word_count,
                'page_count': page_count,
                'normalized_per_1000_words': round(normalized_1000, 2),
                'normalized_per_page': round(normalized_page, 2),
            })
    
    return results

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    print("="*70)
    print("🚀 10-K KEYWORD ANALYSIS - FIXED VERSION")
    print("="*70)
    print()
    
    # Find all HTML files
    import glob
    html_files = glob.glob('*.html') + glob.glob('*.htm')
    
    if not html_files:
        print("❌ No HTML files found!")
        return None
    
    print(f"Found {len(html_files)} HTML file(s):\n")
    for f in html_files:
        company, year = infer_company_and_year(f)
        print(f"  • {f:50s} → {company} {year}")
    
    print("\n" + "="*70)
    print("⚙️  PROCESSING FILES")
    print("="*70)
    
    # Process all files
    all_results = []
    
    for html_file in sorted(html_files):
        company, year = infer_company_and_year(html_file)
        results = analyze_file(html_file, company, year)
        all_results.extend(results)
    
    if not all_results:
        print("\n❌ No results generated.")
        return None
    
    # Create DataFrame
    df = pd.DataFrame(all_results)
    
    # Save to CSV
    df.to_csv('keyword_results.csv_3', index=False)
    
    print("\n" + "="*70)
    print("✅ ANALYSIS COMPLETE!")
    print("="*70)
    print(f"\n📊 Total rows: {len(df):,}")
    
    # Summary statistics
    print("\n" + "="*70)
    print("📈 SUMMARY")
    print("="*70)
    
    companies = df['company'].unique()
    years = sorted(df['year'].unique())
    
    print(f"\n🏢 Companies: {', '.join(companies)}")
    print(f"📅 Years: {', '.join(years)}")
    
    # Show word counts by file
    print("\n📝 Word Counts by File:")
    for company in companies:
        for year in years:
            subset = df[(df['company'] == company) & (df['year'] == year)]
            if not subset.empty:
                wc = subset.iloc[0]['word_count']
                pc = subset.iloc[0]['page_count']
                print(f"   {company} {year}: {wc:,} words (~{pc} pages)")
    
    # Top keywords
    print("\n🔝 Top 10 Most Mentioned Keywords (Total):")
    top_keywords = df.groupby('keyword')['count'].sum().sort_values(ascending=False)
    for keyword, total in top_keywords.items():
        print(f"   {keyword:20s} {total:6,} mentions")
    
    # Sample results
    print("\n📋 Sample Results (First 15 rows):")
    display_df = df[['company', 'year', 'keyword', 'count', 'normalized_per_1000_words']]
    print(display_df.to_string(index=False))
    
    return df

# Run the analysis
df = main()

#Uber and CART Specific

import re
from collections import defaultdict
from html.parser import HTMLParser
import pandas as pd

# ============================================================================
# YOUR KEYWORD LIST (38 keywords)
# ============================================================================

KEYWORDS = {
    'Business Risk': [
        'regulation',
        'regulatory',
        'compliance',
        'privacy',
        'competitor',
        'competitors',
        'risk',
        'acquisition',
        'litigation',
    ],
    'Business Risk - Phrase': [
        'new markets',
    ],
    'Strategic': [
        'platform',
        'technology',
        'tech',
        'system',
        'cybersecurity',
        'merchant',
        'merchants',
        'dasher',
        'driver',
        'drivers',
        'courier',
        'shopper',
        'shoppers',
        'partner',
        'partners',
        'future',
        'result',
        'results',
    ],
    'Core Business': [
        'innovation',
        'value',
        'experience',
        'quality',
        'affordable',
        'convenience',
        'revenue',
        'cost',
        'market',
        'markets',
        'launch',
        'growth',
    ],
    'Technology': [
        'automated',
        'autonomous',
        'cloud',
        'application',
        'software',
        'mobile',
    ],
}

# ============================================================================
# HTML PARSER
# ============================================================================

class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
    
    def handle_data(self, data):
        self.text.append(data)
    
    def get_text(self):
        return ' '.join(self.text)

# ============================================================================
# IMPROVED EXTRACTION
# ============================================================================

def extract_risk_factors_from_html(filepath):
    """Extract Risk Factors section - IMPROVED VERSION"""
    print(f"  📄 Reading {filepath}...")
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Strip HTML
        stripper = HTMLStripper()
        stripper.feed(content)
        text = stripper.get_text()
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        
        print(f"  📝 Extracted {len(text):,} characters")
        
        # IMPROVED PATTERNS - Try multiple extraction strategies
        patterns = [
            # Pattern 1: Look for "Item 1A. Risk Factors" until "Item 1B"
            r'Item\s+1A\s*\.?\s*Risk\s+Factors\s+(.*?)\s+Item\s+1B',
            
            # Pattern 2: Look for "Item 1A" until "Item 1B" or "Item 2"
            r'Item\s+1A\s*\.?[^A-Z]*?(.*?)\s+(?:Item\s+1B|Item\s+2\s*\.?\s*Properties)',
            
            # Pattern 3: Start from "Risk Factors Summary" or similar
            r'Risk\s+Factors.*?Summary.*?(.*?)\s+(?:Item\s+1B|Unresolved\s+Staff)',
            
            # Pattern 4: Simpler - just "Risk Factors" to "Item 1B"
            r'Risk\s+Factors\s+(.*?)\s+Item\s+1B',
            
            # Pattern 5: Very broad - Item 1A to Item 1B/2
            r'(?:Item|ITEM)\s+1A(.*?)(?:Item|ITEM)\s+(?:1B|2)',
        ]
        
        for i, pattern in enumerate(patterns, 1):
            print(f"  🔍 Trying extraction pattern {i}...")
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            
            if match:
                risk_text = match.group(1).strip()
                
                # Count words
                words = re.findall(r'\b[a-zA-Z]+\b', risk_text.lower())
                word_count = len(words)
                
                # Must have at least 1000 words to be valid (Risk Factors sections are long)
                if word_count >= 1000:
                    page_count = max(1, round(word_count / 500))
                    print(f"  ✅ SUCCESS! Found {word_count:,} words (~{page_count} pages)")
                    return risk_text, word_count, page_count
                else:
                    print(f"  ⚠️  Pattern {i} matched but only {word_count} words (too short, skipping)")
        
        # If nothing worked, try one more very aggressive approach
        print(f"  🔧 Trying aggressive fallback extraction...")
        
        # Find the position of "Item 1A" and "Item 1B"
        item1a_pos = text.lower().find('item 1a')
        item1b_pos = text.lower().find('item 1b', item1a_pos + 100)
        
        if item1a_pos != -1 and item1b_pos != -1:
            # Extract everything between them
            risk_text = text[item1a_pos:item1b_pos].strip()
            
            # Remove the "Item 1A" header itself (first 100 chars or so)
            risk_text = risk_text[100:]
            
            words = re.findall(r'\b[a-zA-Z]+\b', risk_text.lower())
            word_count = len(words)
            
            if word_count >= 1000:
                page_count = max(1, round(word_count / 500))
                print(f"  ✅ FALLBACK SUCCESS! Found {word_count:,} words (~{page_count} pages)")
                return risk_text, word_count, page_count
        
        print(f"  ❌ Could not extract Risk Factors section")
        return None, 0, 0
        
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return None, 0, 0


def count_keyword(text, keyword):
    """Count keyword occurrences with word boundaries"""
    text_lower = text.lower()
    pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
    matches = re.findall(pattern, text_lower)
    return len(matches)


def infer_company_and_year(filename):
    """Infer company and year from filename - FIXED"""
    filename_lower = filename.lower()
    
    # Detect company
    if 'doordash' in filename_lower or 'dash' in filename_lower:
        company = 'DoorDash'
    elif 'uber' in filename_lower:
        company = 'Uber'
    elif 'instacart' in filename_lower or 'maplebear' or 'CART' or 'cart' in filename_lower:
        company = 'Instacart'
    else:
        company = 'Unknown'
    
    # Detect year - IMPROVED (looks for full 4-digit year)
    year_match = re.search(r'(2019|2020|2021|2022|2023|2024)', filename)
    if year_match:
        year = year_match.group(1)
    else:
        year = 'Unknown'
    
    return company, year


def analyze_file(filepath, company, year):
    """Analyze a single 10-K file"""
    print(f"\n{'='*70}")
    print(f"📊 Analyzing: {company} {year}")
    print(f"{'='*70}")
    
    # Extract Risk Factors
    risk_text, word_count, page_count = extract_risk_factors_from_html(filepath)
    
    if not risk_text:
        print(f"  ⚠️  Skipping {company} {year} - could not extract Risk Factors")
        return []
    
    # Count all keywords
    results = []
    
    for classification, keywords in KEYWORDS.items():
        for keyword in keywords:
            count = count_keyword(risk_text, keyword)
            normalized_1000 = (count / word_count * 1000) if word_count > 0 else 0
            normalized_page = (count / page_count) if page_count > 0 else 0
            
            results.append({
                'company': company,
                'year': year,
                'classification': classification,
                'keyword': keyword,
                'count': count,
                'word_count': word_count,
                'page_count': page_count,
                'normalized_per_1000_words': round(normalized_1000, 2),
                'normalized_per_page': round(normalized_page, 2),
            })
    
    return results

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    print("="*70)
    print("10-K KEYWORD ANALYSIS")
    print("="*70)
    print()
    
    # Find all HTML files
    import glob
    html_files = glob.glob('*.html') + glob.glob('*.htm')
    
    if not html_files:
        print("❌ No HTML files found!")
        return None
    
    print(f"Found {len(html_files)} HTML file(s):\n")
    for f in html_files:
        company, year = infer_company_and_year(f)
        print(f"  • {f:50s} → {company} {year}")
    
    print("\n" + "="*70)
    print("⚙️  PROCESSING FILES")
    print("="*70)
    
    # Process all files
    all_results = []
    
    for html_file in sorted(html_files):
        company, year = infer_company_and_year(html_file)
        results = analyze_file(html_file, company, year)
        all_results.extend(results)
    
    if not all_results:
        print("\n❌ No results generated.")
        return None
    
    # Create DataFrame
    df = pd.DataFrame(all_results)
    
    # Save to CSV
    df.to_csv('keyword_results.csv_3', index=False)
    
    print("\n" + "="*70)
    print("✅ ANALYSIS COMPLETE!")
    print("="*70)
    print(f"\n📊 Total rows: {len(df):,}")
    
    # Summary statistics
    print("\n" + "="*70)
    print("📈 SUMMARY")
    print("="*70)
    
    companies = df['company'].unique()
    years = sorted(df['year'].unique())
    
    print(f"\n🏢 Companies: {', '.join(companies)}")
    print(f"📅 Years: {', '.join(years)}")
    
    # Show word counts by file
    print("\n📝 Word Counts by File:")
    for company in companies:
        for year in years:
            subset = df[(df['company'] == company) & (df['year'] == year)]
            if not subset.empty:
                wc = subset.iloc[0]['word_count']
                pc = subset.iloc[0]['page_count']
                print(f"   {company} {year}: {wc:,} words (~{pc} pages)")
    
    # Top keywords
    print("\n🔝 Top 10 Most Mentioned Keywords (Total):")
    top_keywords = df.groupby('keyword')['count'].sum().sort_values(ascending=False)
    for keyword, total in top_keywords.items():
        print(f"   {keyword:20s} {total:6,} mentions")
    
    # Sample results
    print("\n📋 Sample Results (First 15 rows):")
    display_df = df[['company', 'year', 'keyword', 'count', 'normalized_per_1000_words']]
    print(display_df.to_string(index=False))
    
    return df

# Run the analysis
df = main()


"""
STATISTICAL TESTING FOR 10-K KEYWORD ANALYSIS
Tests significance of keyword frequency changes
"""

import pandas as pd
import numpy as np
from scipy.stats import chi2_contingency, spearmanr
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# LOAD DATA - FIXED
# ============================================================================

from google.colab import files
import os

# First, let's see what's in the directory
print("Current files in directory:")
print(os.listdir())
print()

# Upload file
print("📁 Please upload your keyword_results.csv file:")
uploaded = files.upload()

# Get the actual filename
filename = list(uploaded.keys())[0]
print(f"\n✓ File uploaded: {filename}")

# Load the CSV
try:
    df = pd.read_csv(filename)
    print("\n✅ File loaded successfully!")
except Exception as e:
    print(f"\n❌ Error loading file: {e}")
    print("\nTrying alternative loading methods...")
    # Try with explicit encoding
    df = pd.read_csv(filename, encoding='utf-8')

print("\n" + "="*70)
print("DATA LOADED")
print("="*70)
print(f"Total rows: {len(df)}")
print(f"Columns: {list(df.columns)}")
print(f"Companies: {df['company'].unique()}")
print(f"Years: {sorted(df['year'].unique())}")
print(f"Keywords: {df['keyword'].nunique()}")

# Show first few rows to verify
print("\nFirst 5 rows:")
print(df.head())

# ============================================================================
# IDENTIFY TOP MOVERS FOR TESTING
# ============================================================================

print("\n" + "="*70)
print("IDENTIFYING TOP MOVERS (DoorDash 2023→2024)")
print("="*70)

# Filter to DoorDash
dd = df[df['company'] == 'DoorDash'].copy()

# Get 2023 and 2024 data
dd_2023 = dd[dd['year'] == 2023].set_index('keyword')
dd_2024 = dd[dd['year'] == 2024].set_index('keyword')

# Calculate absolute change
dd_2024['change_from_2023'] = dd_2024['normalized_per_1000_words'] - dd_2023['normalized_per_1000_words']
dd_2024['pct_change_from_2023'] = (dd_2024['change_from_2023'] / dd_2023['normalized_per_1000_words']) * 100

# Get top 15 movers by absolute change
top_movers = dd_2024.nlargest(15, 'change_from_2023')[['normalized_per_1000_words', 'change_from_2023', 'pct_change_from_2023']]

print("\nTop 15 Keywords by Absolute Change (2023→2024):")
print("-" * 70)
for idx, row in top_movers.iterrows():
    print(f"{idx:20s} 2024: {row['normalized_per_1000_words']:5.2f}  |  Δ: {row['change_from_2023']:+5.2f}  |  %: {row['pct_change_from_2023']:+6.1f}%")

# Get list of keywords to test
keywords_to_test = top_movers.index.tolist()

print(f"\n✓ Will test these {len(keywords_to_test)} keywords for significance")

# ============================================================================
# TEST 1: CHI-SQUARE TESTS (Keyword Frequency Changes Over Time)
# ============================================================================

print("\n" + "="*70)
print("TEST 1: CHI-SQUARE - KEYWORD CHANGES ACROSS YEARS (DoorDash)")
print("="*70)
print("\nTesting if keyword frequencies changed significantly 2021→2024")
print("* = p<0.05, ** = p<0.01, *** = p<0.001\n")

chi_square_results = []

for keyword in keywords_to_test:
    # Get data for this keyword across all years
    keyword_data = dd[dd['keyword'] == keyword].sort_values('year')
    
    if len(keyword_data) < 2:
        continue
    
    # Create contingency table: [keyword_count, other_words] for each year
    contingency = []
    years_list = []
    
    for _, row in keyword_data.iterrows():
        count = int(row['count'])
        word_count = int(row['word_count'])
        other_words = word_count - count
        contingency.append([count, other_words])
        years_list.append(int(row['year']))
    
    # Need at least 2 years
    if len(contingency) < 2:
        continue
    
    # Run chi-square test
    try:
        chi2, p_value, dof, expected = chi2_contingency(contingency)
        
        # Determine significance
        if p_value < 0.001:
            sig = "***"
            interpretation = "Highly Significant"
        elif p_value < 0.01:
            sig = "**"
            interpretation = "Very Significant"
        elif p_value < 0.05:
            sig = "*"
            interpretation = "Significant"
        else:
            sig = ""
            interpretation = "Not Significant"
        
        chi_square_results.append({
            'keyword': keyword,
            'chi_square': chi2,
            'p_value': p_value,
            'dof': dof,
            'significance': sig,
            'interpretation': interpretation,
            'years_tested': f"{min(years_list)}-{max(years_list)}"
        })
        
        print(f"{keyword:20s} χ²={chi2:7.2f}  p={p_value:.4f} {sig:3s}  {interpretation}")
        
    except Exception as e:
        print(f"{keyword:20s} ERROR: {str(e)}")

# Convert to DataFrame
chi_df = pd.DataFrame(chi_square_results)

# ============================================================================
# TEST 2: TREND ANALYSIS (Spearman Correlation)
# ============================================================================

print("\n" + "="*70)
print("TEST 2: TREND ANALYSIS - Directional trends over time")
print("="*70)
print("\nSpearman correlation: Tests if frequency correlates with year")
print("Positive r = increasing trend, Negative r = decreasing trend\n")

trend_results = []

for keyword in keywords_to_test:
    keyword_data = dd[dd['keyword'] == keyword].sort_values('year')
    
    if len(keyword_data) < 3:  # Need at least 3 points for trend
        continue
    
    years = keyword_data['year'].astype(int).values
    frequencies = keyword_data['normalized_per_1000_words'].values
    
    # Spearman correlation (handles non-linear trends better)
    correlation, p_value = spearmanr(years, frequencies)
    
    if p_value < 0.05:
        if correlation > 0:
            trend = "↑ Increasing"
            sig = "*"
        else:
            trend = "↓ Decreasing"
            sig = "*"
    else:
        trend = "→ No clear trend"
        sig = ""
    
    trend_results.append({
        'keyword': keyword,
        'correlation': correlation,
        'p_value': p_value,
        'trend': trend,
        'significance': sig
    })
    
    print(f"{keyword:20s} r={correlation:+.3f}  p={p_value:.4f} {sig:3s}  {trend}")

trend_df = pd.DataFrame(trend_results)

# ============================================================================
# TEST 3: COMPANY COMPARISONS (DoorDash vs Uber in 2024)
# ============================================================================

print("\n" + "="*70)
print("TEST 3: COMPANY COMPARISON - DoorDash vs Uber (2024)")
print("="*70)
print("\nTesting if DoorDash differs significantly from Uber\n")

comparison_results = []

# Filter to 2024 only
dd_2024_data = df[(df['company'] == 'DoorDash') & (df['year'] == 2024)]
uber_2024_data = df[(df['company'] == 'Uber') & (df['year'] == 2024)]

for keyword in keywords_to_test:
    dd_keyword = dd_2024_data[dd_2024_data['keyword'] == keyword]
    uber_keyword = uber_2024_data[uber_2024_data['keyword'] == keyword]
    
    if dd_keyword.empty or uber_keyword.empty:
        continue
    
    # Get counts and word counts
    dd_count = int(dd_keyword['count'].values[0])
    dd_words = int(dd_keyword['word_count'].values[0])
    dd_freq = float(dd_keyword['normalized_per_1000_words'].values[0])
    
    uber_count = int(uber_keyword['count'].values[0])
    uber_words = int(uber_keyword['word_count'].values[0])
    uber_freq = float(uber_keyword['normalized_per_1000_words'].values[0])
    
    # Chi-square test for comparison
    contingency = [
        [dd_count, dd_words - dd_count],
        [uber_count, uber_words - uber_count]
    ]
    
    try:
        chi2, p_value, dof, expected = chi2_contingency(contingency)
        
        # Calculate difference
        diff = dd_freq - uber_freq
        pct_diff = (diff / uber_freq * 100) if uber_freq > 0 else 0
        
        if p_value < 0.05:
            sig = "*"
            if diff > 0:
                interpretation = "DD significantly higher"
            else:
                interpretation = "Uber significantly higher"
        else:
            sig = ""
            interpretation = "No significant difference"
        
        comparison_results.append({
            'keyword': keyword,
            'dd_freq': dd_freq,
            'uber_freq': uber_freq,
            'difference': diff,
            'pct_difference': pct_diff,
            'p_value': p_value,
            'significance': sig,
            'interpretation': interpretation
        })
        
        print(f"{keyword:20s} DD:{dd_freq:5.2f} Uber:{uber_freq:5.2f}  Δ:{diff:+5.2f} ({pct_diff:+5.1f}%)  p={p_value:.4f} {sig:3s}")
        
    except Exception as e:
        print(f"{keyword:20s} ERROR: {str(e)}")

comparison_df = pd.DataFrame(comparison_results)

# ============================================================================
# TEST 4: EFFECT SIZE (Cohen's d for 2023→2024 change)
# ============================================================================

print("\n" + "="*70)
print("TEST 4: EFFECT SIZE - Magnitude of change (2023→2024)")
print("="*70)
print("\nCohen's d interpretation: 0.2=small, 0.5=medium, 0.8=large\n")

def cohens_d(x1, x2, n1, n2):
    """Calculate Cohen's d effect size"""
    std1 = np.sqrt(x1) if x1 > 0 else 1
    std2 = np.sqrt(x2) if x2 > 0 else 1
    
    pooled_std = np.sqrt(((n1-1)*std1**2 + (n2-1)*std2**2) / (n1+n2-2))
    
    if pooled_std == 0:
        return 0
    
    return (x1 - x2) / pooled_std

effect_size_results = []

for keyword in keywords_to_test:
    data_2023 = dd[(dd['keyword'] == keyword) & (dd['year'] == 2023)]
    data_2024 = dd[(dd['keyword'] == keyword) & (dd['year'] == 2024)]
    
    if data_2023.empty or data_2024.empty:
        continue
    
    count_2023 = data_2023['count'].values[0]
    count_2024 = data_2024['count'].values[0]
    
    freq_2023 = data_2023['normalized_per_1000_words'].values[0]
    freq_2024 = data_2024['normalized_per_1000_words'].values[0]
    
    # Calculate effect size
    d = cohens_d(count_2024, count_2023, 1, 1)
    
    # Interpret
    if abs(d) >= 0.8:
        magnitude = "Large"
    elif abs(d) >= 0.5:
        magnitude = "Medium"
    elif abs(d) >= 0.2:
        magnitude = "Small"
    else:
        magnitude = "Negligible"
    
    effect_size_results.append({
        'keyword': keyword,
        'freq_2023': freq_2023,
        'freq_2024': freq_2024,
        'cohens_d': d,
        'magnitude': magnitude
    })
    
    print(f"{keyword:20s} d={d:+6.3f}  ({magnitude:10s})  2023:{freq_2023:.2f} → 2024:{freq_2024:.2f}")

effect_df = pd.DataFrame(effect_size_results)

# ============================================================================
# SUMMARY & EXPORT
# ============================================================================

print("\n" + "="*70)
print("🎯 SUMMARY OF SIGNIFICANT FINDINGS")
print("="*70)

# Significant chi-square results
if not chi_df.empty and 'p_value' in chi_df.columns:
    sig_chi = chi_df[chi_df['p_value'] < 0.05].sort_values('p_value')
    print(f"\n✓ {len(sig_chi)} keywords show significant change over time (p < 0.05):")
    for _, row in sig_chi.iterrows():
        print(f"  • {row['keyword']:20s} (p={row['p_value']:.4f}) {row['significance']}")
else:
    print("\n⚠️  No chi-square test results available")
    sig_chi = pd.DataFrame()

# Significant trends
if not trend_df.empty and 'p_value' in trend_df.columns:
    sig_trends = trend_df[trend_df['p_value'] < 0.05].sort_values('p_value')
    print(f"\n✓ {len(sig_trends)} keywords show significant trends:")
    for _, row in sig_trends.iterrows():
        print(f"  • {row['keyword']:20s} {row['trend']:15s} (p={row['p_value']:.4f})")
else:
    print("\n⚠️  No trend analysis results available")
    sig_trends = pd.DataFrame()

# Significant company differences
if not comparison_df.empty and 'p_value' in comparison_df.columns:
    sig_comp = comparison_df[comparison_df['p_value'] < 0.05].sort_values('p_value')
    print(f"\n✓ {len(sig_comp)} keywords differ significantly between DoorDash & Uber (2024):")
    for _, row in sig_comp.iterrows():
        print(f"  • {row['keyword']:20s} {row['interpretation']:25s} (p={row['p_value']:.4f})")
else:
    print("\n⚠️  No company comparison results (keywords may not match between companies)")
    print("   This is expected if DoorDash-specific keywords (like 'dasher') aren't in Uber data")
    sig_comp = pd.DataFrame()

# Large effect sizes
if not effect_df.empty and 'cohens_d' in effect_df.columns:
    large_effects = effect_df[effect_df['cohens_d'].abs() >= 0.5].sort_values('cohens_d', ascending=False)
    print(f"\n✓ {len(large_effects)} keywords show medium-to-large effect sizes:")
    for _, row in large_effects.iterrows():
        print(f"  • {row['keyword']:20s} d={row['cohens_d']:+.2f} ({row['magnitude']})")
else:
    print("\n⚠️  No effect size results available")
    large_effects = pd.DataFrame()

# ============================================================================
# EXPORT RESULTS
# ============================================================================

print("\n" + "="*70)
print("💾 EXPORTING RESULTS")
print("="*70)

# Only merge dataframes that aren't empty
master_results = chi_df.copy() if not chi_df.empty else pd.DataFrame()

if not master_results.empty:
    if not trend_df.empty:
        master_results = master_results.merge(
            trend_df[['keyword', 'correlation', 'trend']], 
            on='keyword', 
            how='left'
        )
    
    if not comparison_df.empty:
        master_results = master_results.merge(
            comparison_df[['keyword', 'dd_freq', 'uber_freq', 'difference']], 
            on='keyword', 
            how='left'
        )
    
    if not effect_df.empty:
        master_results = master_results.merge(
            effect_df[['keyword', 'cohens_d', 'magnitude']], 
            on='keyword', 
            how='left'
        )
    
    # Save master results
    master_results.to_csv('statistical_test_results.csv', index=False)
    print("\n✅ Master results saved to: statistical_test_results.csv")

# Save individual test results (only if not empty)
if not chi_df.empty:
    chi_df.to_csv('chi_square_tests.csv', index=False)
    print("✅ chi_square_tests.csv")

if not trend_df.empty:
    trend_df.to_csv('trend_analysis.csv', index=False)
    print("✅ trend_analysis.csv")

if not comparison_df.empty:
    comparison_df.to_csv('company_comparison.csv', index=False)
    print("✅ company_comparison.csv")
else:
    print("⚠️  company_comparison.csv - skipped (no matching keywords)")

if not effect_df.empty:
    effect_df.to_csv('effect_sizes.csv', index=False)
    print("✅ effect_sizes.csv")

# Download master file (for Colab)
if not master_results.empty:
    print("\n📥 Downloading statistical_test_results.csv...")
    files.download('statistical_test_results.csv')

print("\n" + "="*70)
print("✅ STATISTICAL ANALYSIS COMPLETE!")
print("="*70)

if not chi_df.empty:
    print(f"\nTested: {len(keywords_to_test)} keywords")
    print(f"Significant findings:")
    print(f"  • {len(sig_chi)} time-based changes (chi-square)")
    print(f"  • {len(sig_trends)} directional trends (correlation)")
    print(f"  • {len(sig_comp)} company differences (comparison)")
    print(f"  • {len(large_effects)} large effect sizes (Cohen's d)")
    print("\n🎉 You now have statistical backing for your visualizations!")
else:
    print("\n⚠️  No results generated. Check your data file.")
