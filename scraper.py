import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

async def scrape_web(query: str):
    """Simple web scraping using Playwright and DuckDuckGo search."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # Search on DuckDuckGo (easier to scrape than Google)
        search_url = f"https://duckduckgo.com/html/?q={query}"
        await page.goto(search_url)
        
        content = await page.content()
        soup = BeautifulSoup(content, 'html.parser')
        
        results = []
        for result in soup.find_all('div', class_='result__body', limit=3):
            snippet = result.find('a', class_='result__snippet')
            if snippet:
                results.append(snippet.get_text().strip())
        
        await browser.close()
        return "\n".join(results) if results else "No information found on the web."

if __name__ == "__main__":
    # Test scraping
    print(asyncio.run(scrape_web("Latest B.Tech subjects 2024")))
