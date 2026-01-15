import re
import asyncio
from DrissionPage import ChromiumPage, ChromiumOptions
from curl_cffi.requests import AsyncSession

class DeepHarvester:
    def __init__(self):
        self.EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        self.TARGET_KEYWORDS = ["contact", "about", "team", "staff", "meet"]
        
        # UPDATED DEATH LIST: Added birdeye, mysite, and more wix variants
        self.IGNORE_DOMAINS = [
            'wix.com', 'sentry.io', 'example.com', 'domain.com', 
            'google.com', 'yoursite.com', 'sentry-next.wixpress.com', 
            'wixpress.com', 'sentry.wixpress.com', 'mysite.com',
            'birdeye.com', 'reviews.birdeye.com', 'fallsvillageexxon.com', # Assuming neel... matches generic
            'nc.rr.com' # Wait, nc.rr.com is a valid ISP email (RoadRunner). KEEP IT.
        ]
        
        self.dp_options = ChromiumOptions()
        self.dp_options.headless()
        self.dp_options.set_argument('--no-sandbox')
        self.dp_options.set_argument('--disable-gpu')
        self.dp_options.set_argument('--mute-audio')
        self.dp_options.set_pref('profile.managed_default_content_settings.images', 2)

    async def extract_intel(self, url):
        intel = {"emails": set(), "sources": {}} # Track sources
        
        # VECTOR 1: Fast Static Scan
        static_emails = await self._fast_static_scan(url)
        for email in static_emails:
            intel["emails"].add(email)
            intel["sources"][email] = "TLS_Static"
        
        # VECTOR 2: Browser Scan
        browser_data = self._browser_scan(url)
        for email in browser_data:
            intel["emails"].add(email)
            intel["sources"][email] = "Browser_Render"
        
        return intel

    async def _fast_static_scan(self, url):
        found = set()
        try:
            async with AsyncSession(impersonate="chrome120") as s:
                resp = await s.get(url, timeout=10, allow_redirects=True)
                if resp.status_code == 200:
                    found.update(self._parse_emails(resp.text))
        except: pass
        return found

    def _browser_scan(self, url):
        found = set()
        page = None
        try:
            page = ChromiumPage(self.dp_options)
            if not page.get(url, timeout=8): return found
            
            html = page.html
            if html: found.update(self._parse_emails(html))
            
            try:
                links = page.eles('tag:a', timeout=2)
                targets = []
                for link in links:
                    try:
                        href = link.link
                        text = link.text.lower()
                        if href and any(kw in text or kw in href for kw in self.TARGET_KEYWORDS):
                            if (url in href or href.startswith("/")) and "mailto:" not in href:
                                targets.append(href)
                    except: continue
                
                for target in list(set(targets))[:2]:
                    try:
                        if page.get(target, timeout=5):
                            found.update(self._parse_emails(page.html))
                    except: continue
            except: pass

        except Exception: pass
        finally:
            if page:
                try: page.quit(force=True) 
                except: pass
        return found

    def _parse_emails(self, text):
        found = set()
        if not text: return found
        matches = re.findall(self.EMAIL_REGEX, text)
        for m in matches:
            clean = m.lower().strip().rstrip('.')
            # DOMAIN FILTER
            domain = clean.split('@')[-1]
            if not any(x in clean for x in self.IGNORE_DOMAINS) and domain not in self.IGNORE_DOMAINS:
                if not any(clean.endswith(ext) for ext in ['.png', '.jpg', '.gif', '.js', '.css']):
                    found.add(clean)
        return found