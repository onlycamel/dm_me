import httpx
import re

class CMSHunter:
    def __init__(self):
        self.WP_API_ENDPOINT = "/wp-json/wp/v2/users"
        self.EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'

    async def extract_users(self, base_url):
        intel = {"usernames": set(), "emails": set()}
        if not base_url.startswith("http"): return intel
        
        # 1. WordPress User Enum
        wp_url = base_url.rstrip("/") + self.WP_API_ENDPOINT
        try:
            async with httpx.AsyncClient(verify=False) as client:
                resp = await client.get(wp_url, timeout=5)
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, list):
                        for user in data:
                            if 'slug' in user: intel['usernames'].add(user['slug'])
        except: pass

        # 2. Sitemap Scan (New Vector)
        # Checks sitemap.xml for hidden contact pages or raw emails
        sitemap_url = base_url.rstrip("/") + "/sitemap.xml"
        try:
            async with httpx.AsyncClient(verify=False) as client:
                resp = await client.get(sitemap_url, timeout=6)
                if resp.status_code == 200:
                    # Look for emails directly in the XML (rare but happens)
                    matches = re.findall(self.EMAIL_REGEX, resp.text)
                    for m in matches:
                        if "schema" not in m and "w3.org" not in m: # Filter XML schema junk
                            intel['emails'].add(m)
        except: pass
            
        return intel

    def construct_emails(self, slugs, domain):
        generated = set()
        clean_domain = domain.replace("www.", "").replace("http://", "").replace("https://", "").split("/")[0]
        for slug in slugs:
            generated.add(f"{slug}@{clean_domain}")
            if "." in slug or "_" in slug:
                generated.add(f"{slug}@{clean_domain}")
        return list(generated)