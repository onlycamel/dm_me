from ddgs import DDGS
from urllib.parse import urlparse
from difflib import SequenceMatcher
from curl_cffi.requests import Session
import re

class TargetResolver:
    def __init__(self):
        self.ddgs = DDGS()
        self.BANNED_HOSTS = [
            "wikipedia.org", "en.wikipedia.org",
            "yelp.com", "mapquest.com", "yellowpages.com",
            "facebook.com", "instagram.com", "twitter.com", "linkedin.com",
            "youtube.com", "bbb.org", "chamberofcommerce.com",
            "raleighnc.gov", "google.com", "carfax.com", "nextdoor.com", 
            "groupon.com", "coasttocoastam.com", "iheart.com"
        ]

    def validate_target(self, business_name, url, city_context=""):
        # 1. Quick Filter: Is the provided URL valid?
        if self._is_valid_url(url):
            return self._clean_url(url)

        # 2. SERP Recon: If invalid, we hunt.
        potential_url = self._find_canonical_domain(business_name, city_context)
        
        # 3. THE BOUNCER (Relevance Check)
        if potential_url:
            if self._verify_relevance(potential_url, business_name):
                return potential_url
            else:
                # print(f"      [X] BOUNCER: Rejected {potential_url} (Title Mismatch)")
                return None
        
        return None

    def _is_valid_url(self, url):
        if not url or str(url).lower() == 'nan': return False
        if "googleusercontent" in url: return False 
        if "." not in url: return False
        domain = self._get_domain(url)
        if domain in self.BANNED_HOSTS: return False
        return True

    def _clean_url(self, url):
        if not url.startswith("http"): return f"http://{url}"
        return url

    def _get_domain(self, url):
        try:
            return urlparse(str(url)).netloc.replace("www.", "").lower()
        except: return ""

    def _find_canonical_domain(self, business_name, city):
        query = f"{business_name} {city} official site"
        try:
            results = self.ddgs.text(query, max_results=3)
            if results:
                for res in results:
                    found_url = res['href']
                    domain = self._get_domain(found_url)
                    if domain not in self.BANNED_HOSTS:
                        return found_url
        except: pass
        return None

    def _verify_relevance(self, url, business_name):
        """
        Fetches the site title and compares it to the business name.
        Prevents 'Spanish Auto' -> 'Raleigh Auto Care' drift.
        """
        try:
            with Session(impersonate="chrome120") as s:
                resp = s.get(url, timeout=5)
                if resp.status_code == 200:
                    # Extract Title
                    title_match = re.search(r'<title>(.*?)</title>', resp.text, re.IGNORECASE)
                    if title_match:
                        page_title = title_match.group(1).lower()
                        biz_name = business_name.lower()
                        
                        # Clean strings for comparison
                        clean_title = re.sub(r'[^a-z0-9]', '', page_title)
                        clean_biz = re.sub(r'[^a-z0-9]', '', biz_name)
                        
                        # LOGIC: Check Similarity
                        # 1. If Business Name (or significant part) is in Title -> PASS
                        # 2. If Fuzzy Match Ratio > 0.4 -> PASS
                        
                        # Remove generic words for stricter check
                        generics = ["auto", "repair", "service", "mechanic", "raleigh", "nc", "inc", "llc", "shop"]
                        core_biz = clean_biz
                        for g in generics: core_biz = core_biz.replace(g, "")
                        
                        # If the core name (e.g. "Spanish", "Precision") is in the title, we trust it.
                        if len(core_biz) > 3 and core_biz in clean_title:
                            return True

                        # Fuzzy Fallback
                        ratio = SequenceMatcher(None, clean_biz, clean_title).ratio()
                        if ratio > 0.35: # Low threshold but catches total mismatches
                            return True
                        
                        # print(f"      [Debug] Mismatch: '{business_name}' vs Title '{page_title}' ({ratio})")
                        return False
        except:
            # If we can't load the site to verify, we cautiously reject it to be safe
            return False
        
        return True