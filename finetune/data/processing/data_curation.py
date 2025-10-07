import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import json
import hashlib
import os
from datetime import datetime

class ManimDocsScraper:
    """
    A scraper to crawl and extract code examples and text from the Manim documentation website.
    """
    def __init__(self, start_url, output_dir="data", max_pages=2000):
        """Initialize scraper.

        Args:
            start_url (str): Root URL to begin crawling.
            output_dir (str): Directory to save JSONL output.
            max_pages (int): Soft cap on the number of pages to process in one run (for faster testing).
        """
        self.start_url = start_url.rstrip("/") + "/"  # ensure trailing slash
        self.domain = urlparse(start_url).netloc
        self.to_visit = {self.start_url}
        self.visited = set()
        self.output_dir = output_dir
        self.max_pages = max_pages

        # Create output directory if it doesn't exist
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            
        # Prepare the output file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_filename = os.path.join(self.output_dir, f"scraped_data_{timestamp}.jsonl")
        self.output_file = open(self.output_filename, 'w', encoding='utf-8')

        # Maintain a single session to enable HTTP keep-alive
        self.session = requests.Session()

    def _get_page_content(self, url):
        """Fetches the content of a single page."""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()  # Will raise an HTTPError for bad responses (4xx or 5xx)
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None

    def _find_links(self, html_content, base_url):
        """Finds all valid, on-domain links on a page."""
        soup = BeautifulSoup(html_content, 'html.parser')
        links = set()
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Join relative URLs with the base URL
            full_url = urljoin(base_url, href)
            # Remove fragments and query parameters
            full_url = urlparse(full_url)._replace(query="", fragment="").geturl()
            
            # Check if the link is on the same domain
            if urlparse(full_url).netloc == self.domain:
                links.add(full_url)
        return links
    
    def _generate_hash(self, data_string):
        """Generates a SHA256 hash for a given string to create a unique ID."""
        return hashlib.sha256(data_string.encode('utf-8')).hexdigest()

    def parse_page(self, url, html_content):
        """Parses the HTML to extract code and text, then writes to file."""
        print(f"Parsing {url}...")
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find all major content blocks (e.g., divs with class 'body')
        # This helps to process content in sections.
        # Based on Sphinx themes, 'main' role or tag is common for main content.
        main_content = soup.find('main', id='main-content')
        if not main_content:
            main_content = soup.body # Fallback to body

        elements = main_content.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'div'], recursive=True)
        
        current_title = ""
        
        for element in elements:
            # Update title when a header is found
            if element.name in ['h1', 'h2', 'h3', 'h4']:
                current_title = element.get_text().strip()

            # Process paragraphs
            elif element.name == 'p':
                text = element.get_text().strip()
                if text:
                    record = {
                        "id": self._generate_hash(text),
                        "source_url": url,
                        "type": "text_block",
                        "title": current_title,
                        "content_text": text,
                        "code": None
                    }
                    self.output_file.write(json.dumps(record) + '\n')
            
            # Process code blocks
            elif element.name == 'div' and 'highlight-python' in element.get('class', []):
                code_pre = element.find('pre')
                if code_pre:
                    code = code_pre.get_text().strip()
                    
                    # Find associated text
                    # Simple heuristic: find previous paragraph
                    prev_p = element.find_previous_sibling('p')
                    content_text = prev_p.get_text().strip() if prev_p else ""

                    # Determine type based on URL
                    if '/examples/' in url:
                        record_type = 'gallery_example'
                    elif '/tutorials/' in url or '/guides/' in url:
                        record_type = 'tutorial_snippet'
                    elif '/reference/' in url:
                        record_type = 'reference_snippet'
                    else:
                        record_type = 'code_snippet'

                    record = {
                        "id": self._generate_hash(code),
                        "source_url": url,
                        "type": record_type,
                        "title": current_title,
                        "content_text": content_text,
                        "code": code
                    }
                    self.output_file.write(json.dumps(record) + '\n')
                    # Avoid double-counting by not processing children of this div
                    element.decompose() 


    def crawl(self):
        """Main crawling logic."""
        while self.to_visit:
            current_url = self.to_visit.pop()
            if "/_modules/" in current_url:
                # Skip autogen source pages—they contain the full Manim codebase and slow crawling.
                continue

            if current_url in self.visited:
                continue

            if len(self.visited) >= self.max_pages:
                print("Reached page limit — stopping crawl early for this run.")
                break

            print(f"Visiting: {current_url} (visited {len(self.visited)+1}/{self.max_pages})")
            html = self._get_page_content(current_url)
            self.visited.add(current_url)

            if html:
                # Find new links to visit
                new_links = self._find_links(html, current_url)
                self.to_visit.update(new_links - self.visited)
                
                # Parse the content of the page
                self.parse_page(current_url, html)

            # Be a polite crawler
            time.sleep(0.1)  # shorter delay; still polite but faster
        
        # Cleanup
        self.close()
        print(f"Crawling finished. Data saved to {self.output_filename}")

    def close(self):
        """Closes the output file."""
        self.output_file.close()


if __name__ == '__main__':
    scraper = ManimDocsScraper(start_url="https://docs.manim.community/en/stable/")
    scraper.crawl() 