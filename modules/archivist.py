import httpx
import re
import asyncio

class TheArchivist:
    def __init__(self):
        self.CDX_API = "http://web.archive.org/cdx/search/cdx"
        self.EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        # Filter out template emails
        self.IGNORE = ['sentry', 'wix', 'png', 'jpg', 'example', 'domain', 'sentry', 'wixpress', 'email', 'company', 'yoursite', 'name']

    async def recover_ghost_data(self, url):
        """
        Deep Temporal Scan: 2015-2024.
        Returns a list of emails ordered by RECENCY (Newest snapshot first).
        """
        if not url: return []
        
        # Clean URL for the API
        clean_url = url.split("?")[0].rstrip("/")
        
        # 1. Get Snapshot List (Aggressive: up to 15 snapshots)
        params = {
            'url': clean_url,
            'output': 'json',
            'limit': 15,          # Aggressive depth
            'from': '2015',       # Wide historical range
            'to': '2024',
            'filter': 'mimetype:text/html',
            'collapse': 'digest'  # Skip duplicate versions of the page
        }
        
        found_emails_ordered = []
        seen_emails = set()
        
        try:
            async with httpx.AsyncClient() as client:
                # 20s timeout because Archive.org can be slow
                resp = await client.get(self.CDX_API, params=params, timeout=20)
                if resp.status_code != 200: return []
                
                data = resp.json()
                if not data or len(data) < 2: return []
                
                # data[0] is headers. Rows are data[1:]
                # Row format: [urlkey, timestamp, original, mimetype, statuscode, digest, length]
                snapshots = data[1:]
                
                # SORT: Newest timestamps first (Descending)
                snapshots.sort(key=lambda x: x[1], reverse=True)
                
                # 2. Visit the Past (Concurrently)
                tasks = []
                for snap in snapshots:
                    timestamp = snap[1]
                    original_url = snap[2]
                    wayback_url = f"http://web.archive.org/web/{timestamp}/{original_url}"
                    tasks.append(self._scrape_snapshot(client, wayback_url))
                
                # Run the scraping
                results = await asyncio.gather(*tasks)
                
                # Process results in order (Newest first) to maintain recency
                for batch in results:
                    for email in batch:
                        if email not in seen_emails:
                            seen_emails.add(email)
                            found_emails_ordered.append(email)

        except Exception:
            pass
            
        return found_emails_ordered

    async def _scrape_snapshot(self, client, archive_url):
        try:
            resp = await client.get(archive_url, timeout=25)
            if resp.status_code == 200:
                text = resp.text
                matches = re.findall(self.EMAIL_REGEX, text)
                clean_set = set()
                for m in matches:
                    clean = m.lower().strip().rstrip('.')
                    if not any(x in clean for x in self.IGNORE):
                         if not any(clean.endswith(ext) for ext in ['.png', '.jpg', '.js', '.css', '.gif']):
                            clean_set.add(clean)
                return clean_set
        except:
            pass
        return set()