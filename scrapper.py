import requests
from bs4 import BeautifulSoup
import csv
import json
import time
import logging
from urllib.parse import urljoin, urlparse
import re
from datetime import datetime
import sqlite3
from urllib.parse import parse_qs

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OutfittersScraper:
    def __init__(self):
        self.base_url = "https://outfitters.com.pk"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        self.scraped_data = []
        
        # URL categories mapping
        self.url_categories = {
            # Men's Categories
            "https://outfitters.com.pk/collections/men-shirts": ("Men", "Shirts"),
            "https://outfitters.com.pk/collections/men-t-shirts": ("Men", "T-Shirts"),
            "https://outfitters.com.pk/collections/men-polo-shirts": ("Men", "Polo Shirts"),
            "https://outfitters.com.pk/collections/men-fragrances": ("Men", "Fragrances"),
            "https://outfitters.com.pk/collections/men-footwear": ("Men", "Footwear"),
            "https://outfitters.com.pk/collections/men-underwears": ("Men", "Underwear"),
            "https://outfitters.com.pk/collections/men-denim-collection": ("Men", "Denim"),
            "https://outfitters.com.pk/collections/men-trousers": ("Men", "Trousers"),
            "https://outfitters.com.pk/collections/men-shorts": ("Men", "Shorts"),
            "https://outfitters.com.pk/collections/men-activewear": ("Men", "Activewear"),
            
            # Women's Categories
            "https://outfitters.com.pk/collections/accessories-women": ("Women", "Accessories"),
            "https://outfitters.com.pk/collections/women-fragrances": ("Women", "Fragrances"),
            "https://outfitters.com.pk/collections/women-underwears": ("Women", "Underwear"),
            "https://outfitters.com.pk/collections/women-activewear": ("Women", "Activewear"),
            "https://outfitters.com.pk/collections/women-trouser": ("Women", "Trousers"),
            "https://outfitters.com.pk/collections/women-footwear": ("Women", "Footwear"),
            "https://outfitters.com.pk/collections/women-denim-collection": ("Women", "Denim"),
            "https://outfitters.com.pk/collections/women-skirts-and-shorts": ("Women", "Skirts & Shorts"),
            "https://outfitters.com.pk/collections/women-co-ord-sets": ("Women", "Co-ord Sets"),
            "https://outfitters.com.pk/collections/women-dresses-and-jumpsuit": ("Women", "Dresses & Jumpsuits"),
            "https://outfitters.com.pk/collections/women-polos": ("Women", "Polo Shirts"),
            "https://outfitters.com.pk/collections/women-t-shirts": ("Women", "T-Shirts"),
            "https://outfitters.com.pk/collections/women-shirts": ("Women", "Shirts"),
            
            # Baby Girls (6M-5yo)
            "https://outfitters.com.pk/collections/baby-girls-shoes": ("Kids", "Baby Girls Shoes"),
            "https://outfitters.com.pk/collections/baby-girls-jeans": ("Kids", "Baby Girls Jeans"),
            "https://outfitters.com.pk/collections/baby-girls-trousers": ("Kids", "Baby Girls Trousers"),
            "https://outfitters.com.pk/collections/baby-girls-skirts-and-shorts": ("Kids", "Baby Girls Skirts & Shorts"),
            "https://outfitters.com.pk/collections/baby-girls-suit": ("Kids", "Baby Girls Suits"),
            "https://outfitters.com.pk/collections/baby-girls-dresses": ("Kids", "Baby Girls Dresses"),
            "https://outfitters.com.pk/collections/baby-girls-t-shirts": ("Kids", "Baby Girls T-Shirts"),
            "https://outfitters.com.pk/collections/baby-girls-shirts": ("Kids", "Baby Girls Shirts"),
            "https://outfitters.com.pk/collections/toddler-girl-accessories": ("Kids", "Toddler Girl Accessories"),
            
            # Girls (6-14yo)
            "https://outfitters.com.pk/collections/girls-t-shirts": ("Kids", "Girls T-Shirts"),
            "https://outfitters.com.pk/collections/accessories-girl-4-years-14-years": ("Kids", "Girls Accessories"),
            "https://outfitters.com.pk/collections/z-girls-shoes": ("Kids", "Girls Shoes"),
            "https://outfitters.com.pk/collections/junior-girls-fragrances": ("Kids", "Girls Fragrances"),
            "https://outfitters.com.pk/collections/z-girls-jeans": ("Kids", "Girls Jeans"),
            "https://outfitters.com.pk/collections/z-girls-trousers": ("Kids", "Girls Trousers"),
            "https://outfitters.com.pk/collections/girls-skirts": ("Kids", "Girls Skirts"),
            "https://outfitters.com.pk/collections/z-girls-suits": ("Kids", "Girls Suits"),
            "https://outfitters.com.pk/collections/girls-shirts": ("Kids", "Girls Shirts"),
            
            # Baby Boys (6M-5yo)
            "https://outfitters.com.pk/collections/toddler-boy-accessories": ("Kids", "Toddler Boy Accessories"),
            "https://outfitters.com.pk/collections/baby-boy-shoes": ("Kids", "Baby Boy Shoes"),
            "https://outfitters.com.pk/collections/baby-boy-jeans": ("Kids", "Baby Boy Jeans"),
            "https://outfitters.com.pk/collections/baby-boy-trousers-1": ("Kids", "Baby Boy Trousers"),
            "https://outfitters.com.pk/collections/toddler-boys-shorts": ("Kids", "Toddler Boys Shorts"),
            "https://outfitters.com.pk/collections/baby-boy-dungaree-1": ("Kids", "Baby Boy Dungarees"),
            "https://outfitters.com.pk/collections/baby-boys-suits": ("Kids", "Baby Boys Suits"),
            "https://outfitters.com.pk/collections/baby-boy-t-shirt": ("Kids", "Baby Boy T-Shirts"),
            "https://outfitters.com.pk/collections/baby-boy-shirt": ("Kids", "Baby Boy Shirts"),
            
            # Boys (6-14yo)
            "https://outfitters.com.pk/collections/junior-boys-accessories": ("Kids", "Junior Boys Accessories"),
            "https://outfitters.com.pk/collections/junior-boy-shoes": ("Kids", "Junior Boy Shoes"),
            "https://outfitters.com.pk/collections/junior-boys-fragrances": ("Kids", "Junior Boys Fragrances"),
            "https://outfitters.com.pk/collections/juniors-boy-jeans": ("Kids", "Junior Boys Jeans"),
            "https://outfitters.com.pk/collections/junior-boys-trousers": ("Kids", "Junior Boys Trousers"),
            "https://outfitters.com.pk/collections/junior-boy-shorts": ("Kids", "Junior Boy Shorts"),
            "https://outfitters.com.pk/collections/juniors-boy-co-ord-sets": ("Kids", "Junior Boys Co-ord Sets"),
            "https://outfitters.com.pk/collections/juniors-boy-t-shirts": ("Kids", "Junior Boys T-Shirts"),
            "https://outfitters.com.pk/collections/juniors-boy-shirts": ("Kids", "Junior Boys Shirts")
        }

    def clean_price(self, price_text):
        """Clean and extract price from text"""
        if not price_text:
            return None
        
        # Remove PKR and any extra whitespace
        price_clean = re.sub(r'PKR\s*', '', price_text.strip())
        # Remove commas and any non-numeric characters except decimal point
        price_clean = re.sub(r'[^\d.]', '', price_clean)
        
        # Handle cases where there might be multiple numbers, take the first valid one
        if price_clean:
            try:
                return float(price_clean)
            except ValueError:
                # Try to extract first number if there are multiple
                numbers = re.findall(r'\d+\.?\d*', price_text)
                if numbers:
                    try:
                        return float(numbers[0])
                    except ValueError:
                        pass
        
        logger.warning(f"Could not parse price: {price_text}")
        return None

    def extract_product_info(self, soup, category, subcategory, page_url):
        """Extract product information from a page"""
        products = []
        
        # Find all product containers - look for card__information which contains the product data
        product_containers = soup.find_all('div', class_='card__information')
        
        if not product_containers:
            # Fallback to other selectors
            product_containers = soup.find_all('div', class_='card-wrapper')
            
        if not product_containers:
            product_containers = soup.find_all('article', class_='card-wrapper')

        logger.info(f"Found {len(product_containers)} products on {page_url}")

        for container in product_containers:
            try:
                # Extract product name from aria-label in the product link
                product_name = None
                name_link = None
                
                # Look for the product link with aria-label
                name_link = container.find('a', class_='product-link-main')
                
                if name_link:
                    # Get aria-label which should be clean
                    product_name = name_link.get('aria-label')
                    
                    # If no aria-label, get text content but clean it heavily
                    if not product_name:
                        raw_text = name_link.get_text(strip=True)
                        # Take only the first part before any additional text
                        product_name = raw_text.split('Select')[0].strip()
                
                # Try alternative approach if still no name
                if not product_name:
                    # Look in h3 card__heading
                    heading = container.find('h3', class_='card__heading')
                    if heading:
                        link = heading.find('a', class_='product-link-main')
                        if link:
                            product_name = link.get('aria-label') or link.get_text(strip=True)
                            name_link = link

                # Clean and limit product name to max 5 words
                if product_name:
                    # Remove any size info, price info, etc.
                    product_name = re.sub(r'(Select|Regular|Sale|Price|PKR|[\d,]+)', '', product_name)
                    # Clean extra whitespace
                    product_name = re.sub(r'\s+', ' ', product_name).strip()
                    # Limit to first 5 words
                    words = product_name.split()[:5]
                    product_name = ' '.join(words)

                # Extract ONLY regular price from price__regular section
                price = None
                
                # Look specifically for price__container
                price_container = container.find('div', class_='price__container')
                if price_container:
                    # Get ONLY the regular price from price__regular div
                    regular_price_div = price_container.find('div', class_='price__regular')
                    if regular_price_div:
                        # Find the money span within price-item--regular
                        regular_span = regular_price_div.find('span', class_='price-item--regular')
                        if regular_span:
                            money_span = regular_span.find('span', class_='money')
                            if money_span:
                                price = self.clean_price(money_span.get_text(strip=True))

                # Fallback: if no price__container, look for general price div
                if price is None:
                    price_div = container.find('div', class_='price')
                    if price_div:
                        # Still prioritize regular price
                        regular_span = price_div.find('span', class_='price-item--regular')
                        if regular_span:
                            money_span = regular_span.find('span', class_='money')
                            if money_span:
                                price = self.clean_price(money_span.get_text(strip=True))

                # Extract product URL
                product_url = None
                product_id = None
                if name_link and name_link.get('href'):
                    product_url = urljoin(self.base_url, name_link['href'])
                    # Extract variant from URL as product_id
                    try:
                        variant = None
                        url_parts = name_link['href'].split('?')
                        if len(url_parts) > 1:
                            qs = parse_qs(url_parts[1])
                            variant_list = qs.get('variant')
                            if variant_list:
                                variant = variant_list[0]
                        if variant:
                            product_id = variant
                    except Exception:
                        product_id = None

                # Only add if we have a valid name (at least 2 characters)
                if product_name and len(product_name.strip()) >= 2 and product_id:
                    product_data = {
                        'id': product_id,
                        'product_name': product_name,
                        'price': price,
                        'category': category,
                        'subcategory': subcategory,
                        'url': product_url,
                        'scraped_from': page_url
                    }
                    products.append(product_data)
                    logger.debug(f"Extracted: {product_name} - PKR {price}")

            except Exception as e:
                logger.warning(f"Error extracting product info: {e}")
                continue

        return products

    def scrape_category_page(self, url, delay=2):
        """Scrape a single category page"""
        try:
            logger.info(f"Scraping: {url}")
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Get category and subcategory from URL mapping
            category, subcategory = self.url_categories.get(url, ("Unknown", "Unknown"))
            
            products = self.extract_product_info(soup, category, subcategory, url)
            
            logger.info(f"Extracted {len(products)} products from {url}")
            
            # Add delay to be respectful
            time.sleep(delay)
            
            return products
            
        except requests.RequestException as e:
            logger.error(f"Network error scraping {url}: {e}")
            return []
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return []

    def scrape_all_categories(self):
        """Scrape all category URLs"""
        logger.info("Starting scraping of all categories...")
        
        total_urls = len(self.url_categories)
        current_url = 0
        
        for url in self.url_categories.keys():
            current_url += 1
            logger.info(f"Progress: {current_url}/{total_urls} - {url}")
            
            products = self.scrape_category_page(url)
            self.scraped_data.extend(products)
            
            # Longer delay every 10 requests
            if current_url % 10 == 0:
                logger.info("Taking a longer break...")
                time.sleep(5)
        
        logger.info(f"Scraping completed. Total products: {len(self.scraped_data)}")

    def save_to_csv(self, filename='outfitters_products.csv'):
        """Save scraped data to CSV"""
        if not self.scraped_data:
            logger.warning("No data to save")
            return
        
        fieldnames = ['product_name', 'price', 'category', 'subcategory', 'url', 'scraped_from']
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.scraped_data)
        
        logger.info(f"Data saved to {filename}")

    def save_to_json(self, filename='outfitters_products.json'):
        """Save scraped data to JSON"""
        if not self.scraped_data:
            logger.warning("No data to save")
            return
        
        # Add metadata
        output_data = {
            'metadata': {
                'scraped_at': datetime.now().isoformat(),
                'total_products': len(self.scraped_data),
                'categories_scraped': len(self.url_categories)
            },
            'products': self.scraped_data
        }
        
        with open(filename, 'w', encoding='utf-8') as jsonfile:
            json.dump(output_data, jsonfile, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to {filename}")

    def save_to_sqlite(self, db_name='outfitters_products.db'):
        """Save scraped data to a SQLite database"""
        if not self.scraped_data:
            logger.warning("No data to save to SQLite")
            return
        
        conn = sqlite3.connect(db_name)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT,
                price REAL,
                category TEXT,
                sub_category TEXT,
                scraped_date TEXT
            )
        ''')
        scraped_date = datetime.now().strftime('%Y-%m-%d')
        for p in self.scraped_data:
            try:
                c.execute('''
                    INSERT OR REPLACE INTO products (id, name, price, category, sub_category, scraped_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    p['id'],
                    p['product_name'],
                    p['price'],
                    p['category'],
                    p['subcategory'],
                    scraped_date
                ))
            except Exception as e:
                logger.warning(f"Failed to insert product {p.get('id')}: {e}")
        conn.commit()
        conn.close()
        logger.info(f"Data saved to SQLite database: {db_name}")

    def get_summary(self):
        """Get summary statistics of scraped data"""
        if not self.scraped_data:
            return "No data scraped"
        
        total_products = len(self.scraped_data)
        categories = {}
        
        for product in self.scraped_data:
            category = product['category']
            if category not in categories:
                categories[category] = 0
            categories[category] += 1
        
        summary = f"\nScraping Summary:\n"
        summary += f"Total products: {total_products}\n"
        summary += f"Categories breakdown:\n"
        
        for category, count in categories.items():
            summary += f"  {category}: {count} products\n"
        
        # Price statistics
        prices = [p['price'] for p in self.scraped_data if p['price'] is not None]
        if prices:
            summary += f"\nPrice Statistics:\n"
            summary += f"  Products with prices: {len(prices)}\n"
            summary += f"  Min price: PKR {min(prices):,.2f}\n"
            summary += f"  Max price: PKR {max(prices):,.2f}\n"
            summary += f"  Average price: PKR {sum(prices)/len(prices):,.2f}\n"
        
        return summary

def main():
    """Main function to run the scraper"""
    scraper = OutfittersScraper()
    
    try:
        # Scrape all categories
        scraper.scrape_all_categories()
        
        # Save results
        scraper.save_to_csv()
        scraper.save_to_json()
        scraper.save_to_sqlite()
        
        # Print summary
        print(scraper.get_summary())
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        print(f"\nScraping interrupted. Partial data: {len(scraper.scraped_data)} products")
        
        if scraper.scraped_data:
            save_partial = input("Save partial data? (y/n): ").lower().strip()
            if save_partial == 'y':
                scraper.save_to_csv('outfitters_products_partial.csv')
                scraper.save_to_json('outfitters_products_partial.json')
                print("Partial data saved.")
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        
        if scraper.scraped_data:
            logger.info("Saving partial data due to error...")
            scraper.save_to_csv('outfitters_products_error.csv')
            scraper.save_to_json('outfitters_products_error.json')

if __name__ == "__main__":
    main()
