import re
from ddgs import DDGS

class DigitalFootprint:
    def __init__(self):
        self.EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        self.IGNORE_DOMAINS = ['wix.com', 'sentry.io', 'example.com', 'domain.com', 'google.com', 'yoursite.com']

    def hunt_external_signal(self, business_name, city):
        """
        Directory Sniper: Uses search snippets to extract emails without visiting the sites.
        """
        found_emails = set()
        
        # VECTOR 1: The "Long OR" Directory Dork
        # We look for the business listing on major directories and check the snippet for email syntax
        # Query: "Business" "City" (site:yelp.com OR ...) "@"
        
        directories = [
            "site:yelp.com", 
            "site:yellowpages.com", 
            "site:bbb.org", 
            "site:facebook.com", 
            "site:mapquest.com",
            "site:nextdoor.com"
        ]
        
        dir_string = " OR ".join(directories)
        # We search for common email providers OR the word "email" inside these listings
        query = f'"{business_name}" "{city}" ({dir_string}) ("@gmail.com" OR "@yahoo.com" OR "@outlook.com" OR "email")'
        
        found_emails.update(self._run_dork(query))
        
        return list(found_emails)

    def _run_dork(self, query):
        extracted = set()
        try:
            # Search snippets (max 10 results to dig deeper)
            results = DDGS().text(query, max_results=10)
            if results:
                for r in results:
                    # Concatenate Title + Body to find the email in the preview text
                    blob = f"{r.get('title', '')} {r.get('body', '')}"
                    emails = self._parse_emails(blob)
                    extracted.update(emails)
        except:
            pass
        return extracted

    def _parse_emails(self, text):
        found = set()
        matches = re.findall(self.EMAIL_REGEX, text)
        for m in matches:
            clean = m.lower().strip().rstrip('.')
            if not any(x in clean for x in self.IGNORE_DOMAINS):
                # Filter images/assets
                if not any(clean.endswith(ext) for ext in ['.png', '.jpg', '.gif', '.js', '.css']):
                     found.add(clean)
        return found