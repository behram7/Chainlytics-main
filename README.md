# ChainLytics

Natural language SQL query interface using LangChain and Groq AI (meta-llama/llama-4-scout-17b-16e-instruct) for product database analysis.

![Dashboard](dashboard.png)

## Project Structure

```
├── sql_agent.py          # Flask backend with LangChain SQL agent
├── templates/index.html  # Three-panel dashboard interface  
├── static/script.js      # Frontend JavaScript application
├── scrapper.py          # Outfitters.com.pk product scraper
├── save_to_sqlite.py    # CSV to SQLite conversion utility
├── outfitters_products.db    # SQLite product database
├── outfitters_products.csv  # Scraped product data
└── requirements.txt     # Python dependencies
```

## Components

### Web Application (sql_agent.py)
Flask server with three API endpoints:
- `POST /api/query` - Processes natural language queries using LangChain
- `GET /api/database/status` - Returns database connection status and record count
- `GET /api/database/schema` - Returns table structure and sample data

### Dashboard Interface 
Three-panel layout built with Tailwind CSS:
- Left panel: Query input with suggestion buttons and history
- Center panel: Results display with table formatting and export options
- Right panel: Database status, generated SQL queries, and schema info

### Data Scraper (scrapper.py)
Web scraper for Outfitters.com.pk with:
- 70+ product category URLs covering Men, Women, and Kids clothing
- Product extraction: name, price, category, subcategory, URL
- Output formats: CSV, JSON, SQLite database

### Database Schema
SQLite table `products`:
- `id` (TEXT) - Product variant ID
- `name` (TEXT) - Product name
- `price` (REAL) - Price in PKR
- `category` (TEXT) - Main category (Men/Women/Kids)
- `sub_category` (TEXT) - Product subcategory
- `scraped_date` (TEXT) - Date scraped

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file:
```
GROQ_API_KEY=your_groq_api_key
```

3. Run web application:
```bash
python sql_agent.py
```

4. Access dashboard at `http://localhost:5000`

## Data Collection

Scrape fresh product data:
```bash
python scrapper.py
```

Convert existing CSV to SQLite:
```bash
python save_to_sqlite.py
```

## Features

- Natural language to SQL conversion
- Real-time query processing with execution timing
- Table result formatting with alternating row colors
- CSV/JSON export functionality
- Query history stored in browser localStorage
- Database schema visualization
- Horizontal scrolling for long SQL queries
- Error handling with user-friendly messages

## Sample Queries

- "What's the average price by category?"
- "Show me the most expensive items" 
- "How many products are under PKR 2000?"
- "Find all products with cotton in the name"
- "Show me all men's shirts"

## Technology Stack

- Backend: Flask, LangChain, SQLite, Groq API (meta-llama/llama-4-scout-17b-16e-instruct)
- Frontend: Vanilla JavaScript, Tailwind CSS
- Data: BeautifulSoup, requests, sqlite3 