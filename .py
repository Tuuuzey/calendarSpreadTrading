#!/usr/bin/env python3
"""
NASDAQ Earnings Calendar Scraper
Scrapes earnings information for this week and next week from NASDAQ.com
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime, timedelta
import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class NasdaqEarningsScraper:
    def __init__(self):
        self.base_url = "https://www.nasdaq.com/market-activity/earnings"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
    def setup_driver(self):
        """Setup Chrome driver with options"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    
    def get_week_dates(self):
        """Get date ranges for this week and next week"""
        today = datetime.now()
        
        # This week (Monday to Friday)
        days_since_monday = today.weekday()
        this_monday = today - timedelta(days=days_since_monday)
        this_friday = this_monday + timedelta(days=4)
        
        # Next week
        next_monday = this_monday + timedelta(days=7)
        next_friday = next_monday + timedelta(days=4)
        
        return {
            'this_week': (this_monday, this_friday),
            'next_week': (next_monday, next_friday)
        }
    
    def scrape_with_selenium(self):
        """Scrape earnings data using Selenium for JavaScript-heavy content"""
        driver = self.setup_driver()
        earnings_data = []
        
        try:
            print("Loading NASDAQ earnings page...")
            driver.get(self.base_url)
            
            # Wait for the page to load
            time.sleep(5)
            
            # Try to find earnings calendar table or data
            try:
                # Wait for earnings data to load
                wait = WebDriverWait(driver, 10)
                
                # Look for common earnings calendar selectors
                earnings_containers = driver.find_elements(By.CSS_SELECTOR, 
                    "div[class*='earnings'], table[class*='earnings'], div[class*='calendar']")
                
                if not earnings_containers:
                    # Try alternative selectors
                    earnings_containers = driver.find_elements(By.CSS_SELECTOR, 
                        "tbody tr, div[data-module*='earnings']")
                
                print(f"Found {len(earnings_containers)} potential earnings containers")
                
                # Extract earnings data
                for container in earnings_containers[:50]:  # Limit to first 50 items
                    try:
                        # Try to extract company name, date, and time
                        text_content = container.text.strip()
                        if text_content and any(keyword in text_content.lower() 
                                             for keyword in ['amc', 'bmc', 'before', 'after', 'market']):
                            earnings_data.append({
                                'raw_text': text_content,
                                'html': container.get_attribute('outerHTML')[:500]  # First 500 chars
                            })
                    except Exception as e:
                        continue
                        
            except Exception as e:
                print(f"Error finding earnings data: {e}")
                
            # Alternative: try to find API endpoints or JSON data
            try:
                # Look for script tags that might contain earnings data
                scripts = driver.find_elements(By.TAG_NAME, "script")
                for script in scripts:
                    script_content = script.get_attribute('innerHTML')
                    if script_content and ('earnings' in script_content.lower() or 
                                         'calendar' in script_content.lower()):
                        print("Found potential earnings data in script tag")
                        # Extract JSON-like data if present
                        lines = script_content.split('\n')
                        for line in lines[:10]:  # Check first 10 lines
                            if 'earnings' in line.lower():
                                earnings_data.append({
                                    'source': 'script',
                                    'data': line.strip()[:200]
                                })
                                break
            except Exception as e:
                print(f"Error checking scripts: {e}")
                
        finally:
            driver.quit()
            
        return earnings_data
    
    def scrape_with_requests(self):
        """Backup method using requests (may not work for JS-heavy content)"""
        try:
            response = requests.get(self.base_url, headers=self.headers)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for earnings data in various possible locations
            earnings_data = []
            
            # Check for tables
            tables = soup.find_all('table')
            for table in tables:
                if 'earnings' in str(table).lower() or 'calendar' in str(table).lower():
                    rows = table.find_all('tr')
                    for row in rows:
                        text = row.get_text(strip=True)
                        if text and any(keyword in text.lower() 
                                      for keyword in ['amc', 'bmc', 'before', 'after']):
                            earnings_data.append({
                                'type': 'table_row',
                                'text': text
                            })
            
            # Check for divs that might contain earnings info
            divs = soup.find_all('div', class_=lambda x: x and 
                                ('earnings' in x.lower() or 'calendar' in x.lower()))
            
            for div in divs:
                text = div.get_text(strip=True)
                if text:
                    earnings_data.append({
                        'type': 'div',
                        'text': text[:200]  # First 200 chars
                    })
                    
            return earnings_data
            
        except Exception as e:
            print(f"Error with requests method: {e}")
            return []
    
    def parse_earnings_data(self, raw_data):
        """Parse and structure the scraped earnings data"""
        structured_data = []
        
        for item in raw_data:
            try:
                text = item.get('raw_text', item.get('text', ''))
                if not text:
                    continue
                    
                # Basic parsing - you may need to adjust based on actual data structure
                lines = text.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and any(keyword in line.lower() 
                                  for keyword in ['amc', 'bmc', 'before', 'after', 'market']):
                        structured_data.append({
                            'raw_line': line,
                            'parsed_date': self.extract_date(line),
                            'company': self.extract_company(line),
                            'time': self.extract_time(line)
                        })
                        
            except Exception as e:
                continue
                
        return structured_data
    
    def extract_date(self, text):
        """Extract date from text"""
        # This is a basic implementation - adjust based on actual format
        import re
        date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{4}',
            r'\d{4}-\d{2}-\d{2}',
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group()
        return None
    
    def extract_company(self, text):
        """Extract company name/ticker from text"""
        # Look for ticker symbols (usually 2-5 uppercase letters)
        import re
        ticker_match = re.search(r'\b([A-Z]{2,5})\b', text)
        if ticker_match:
            return ticker_match.group(1)
        
        # If no ticker found, try to get company name
        words = text.split()
        for word in words:
            if word.isalpha() and len(word) > 3:
                return word
        return None
    
    def extract_time(self, text):
        """Extract earnings time (BMC/AMC/Before Market/After Market)"""
        text_lower = text.lower()
        if 'bmc' in text_lower or 'before market' in text_lower:
            return 'Before Market'
        elif 'amc' in text_lower or 'after market' in text_lower:
            return 'After Market'
        elif 'during market' in text_lower:
            return 'During Market'
        return 'Unknown'
    
    def run_scraper(self):
        """Main method to run the scraper"""
        print("Starting NASDAQ Earnings Scraper...")
        print(f"Target URL: {self.base_url}")
        
        week_dates = self.get_week_dates()
        print(f"This week: {week_dates['this_week'][0].strftime('%Y-%m-%d')} to {week_dates['this_week'][1].strftime('%Y-%m-%d')}")
        print(f"Next week: {week_dates['next_week'][0].strftime('%Y-%m-%d')} to {week_dates['next_week'][1].strftime('%Y-%m-%d')}")
        
        # Try Selenium first (better for JS content)
        print("\n--- Trying Selenium method ---")
        selenium_data = self.scrape_with_selenium()
        
        # Try requests as backup
        print("\n--- Trying requests method ---")
        requests_data = self.scrape_with_requests()
        
        # Combine and parse data
        all_data = selenium_data + requests_data
        structured_data = self.parse_earnings_data(all_data)
        
        # Display results
        self.display_results(structured_data)
        
        return structured_data
    
    def display_results(self, data):
        """Display the scraped earnings data"""
        print("\n" + "="*60)
        print("EARNINGS CALENDAR RESULTS")
        print("="*60)
        
        if not data:
            print("No earnings data found. The page might use heavy JavaScript or require authentication.")
            print("\nTry these alternatives:")
            print("1. Check the page manually in a browser")
            print("2. Look for API endpoints in browser developer tools")
            print("3. Use alternative financial data sources like:")
            print("   - Yahoo Finance: https://finance.yahoo.com/calendar/earnings")
            print("   - MarketWatch: https://www.marketwatch.com/tools/earnings-calendar")
            print("   - Alpha APIs or financial data providers")
            return
        
        for i, item in enumerate(data, 1):
            print(f"\n{i}. Company: {item.get('company', 'Unknown')}")
            print(f"   Date: {item.get('parsed_date', 'Unknown')}")
            print(f"   Time: {item.get('time', 'Unknown')}")
            print(f"   Raw: {item.get('raw_line', '')[:100]}...")
    
    def save_to_csv(self, data, filename="nasdaq_earnings.csv"):
        """Save results to CSV file"""
        if data:
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False)
            print(f"\nData saved to {filename}")
        else:
            print("No data to save")

# Alternative API-based approach
def get_earnings_alternative():
    """
    Alternative approach using financial APIs
    Note: You may need API keys for some services
    """
    print("\n" + "="*60)
    print("ALTERNATIVE METHODS FOR EARNINGS DATA")
    print("="*60)
    
    print("""
    If the web scraping doesn't work, try these alternatives:

    1. Yahoo Finance API (Free):
    ```python
    import yfinance as yf
    # Get earnings calendar for specific tickers
    ticker = yf.Ticker("AAPL")
    earnings = ticker.calendar
    ```

    2. Alpha Vantage API (Free tier available):
    ```python
    import requests
    api_key = "YOUR_API_KEY"
    url = f"https://www.alphavantage.co/query?function=EARNINGS_CALENDAR&horizon=3month&apikey={api_key}"
    ```

    3. Financial Modeling Prep API:
    ```python
    import requests
    api_key = "YOUR_API_KEY"
    url = f"https://financialmodelingprep.com/api/v3/earning_calendar?apikey={api_key}"
    ```

    4. Manual parsing from Yahoo Finance:
    - Visit: https://finance.yahoo.com/calendar/earnings
    - Use similar scraping techniques
    """)

if __name__ == "__main__":
    # Run the scraper
    scraper = NasdaqEarningsScraper()
    results = scraper.run_scraper()
    
    # Save results if any found
    if results:
        scraper.save_to_csv(results)
    
    # Show alternative methods
    get_earnings_alternative()
    
    print(f"\nScraping completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")