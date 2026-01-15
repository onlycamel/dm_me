from difflib import SequenceMatcher
from urllib.parse import urlparse

class ConfidenceEngine:
    def __init__(self):
        # Trusted Free Providers
        self.FREE_PROVIDERS = ['gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com', 'aol.com', 'icloud.com', 'msn.com', 'protonmail.com']
        
        # EXPANDED BLACKLIST (Merged from v4.0 to catch Birdeye/Wix/Sentry)
        self.BLACKLIST = [
            'sentry', 'wixpress', 'noreply', 'no-reply', 'donotreply', 
            'domain.com', 'example.com', 'yoursite.com', 'mysite.com',
            'birdeye.com', 'reviews.birdeye.com', 'wordpress.com', 'u0026',
            'guard', 'protect', 'privacy', 'registrar', 'hostmaster', 
            'googlevideo', 'googleusercontent', 'sentry-next', 'hunter'
        ]
        
        # Directory keywords to punish (e.g. Falls Village Committee)
        self.DIR_KEYWORDS = ['committee', 'chamber', 'events', 'weblisting', 'directory']

    def assess_intel(self, candidate_list, business_name, website_url):
        """
        Input: List of dicts [{'email': '...', 'source': '...'}]
        Output: Sorted List of Best Emails
        """
        scored_candidates = []
        
        # Clean inputs (Using your preferred cleaning logic)
        clean_biz = str(business_name).lower().replace("inc", "").replace("llc", "").strip()
        site_domain = self._get_domain(website_url)

        for item in candidate_list:
            email = item['email'].lower()
            source = item['source']
            score = 0
            
            # 1. HARD BLACKLIST
            if any(b in email for b in self.BLACKLIST): continue
            
            # 2. SYNTAX CHECK
            if len(email) < 5 or len(email) > 60: continue
            if "@" not in email or "." not in email: continue
            
            email_user, email_domain = email.split('@')
            
            # --- SCORING LOGIC ---

            # A. SOURCE TRUST (The "Franchise Fix")
            # If we found it on the actual website/API, we trust it highly.
            # This allows @ptautocare.com to pass even if domain is precisiontune.com
            if "Site" in source: score += 35
            elif "WordPress_API" in source: score += 40
            elif "Archive" in source: score += 10
            elif "Ext_Footprint" in source: score += 0 # Footprint is risky, needs validation below
            
            # B. DOMAIN MATCH (The Gold Standard)
            # Exact Match (info@raleighmechanic.com vs raleighmechanic.com)
            if site_domain and site_domain in email_domain:
                score += 40
            # Partial Match (meineke.net vs meineke.com)
            elif site_domain and site_domain.split('.')[0] in email_domain:
                score += 20

            # C. SPECIFIC USER BONUS
            # "steve@" is better than "info@"
            if "info" not in email_user and "contact" not in email_user and "admin" not in email_user:
                score += 10

            # D. GMAIL / BUSINESS NAME MATCH (Your Logic)
            is_free_provider = any(prov in email_domain for prov in self.FREE_PROVIDERS)
            
            if is_free_provider:
                # Calculate similarity between "proficientauto" and "Proficient Auto"
                ratio = SequenceMatcher(None, clean_biz.replace(" ", ""), email_user.replace(".","").replace("-","")).ratio()
                
                if ratio > 0.5: # Strong match
                    score += 30
                else:
                    # Generic gmail (randomguy@gmail.com) gets penalized
                    score -= 10 

            # E. NEGATIVE SCORING (Noise Reduction)
            if any(k in email for k in self.DIR_KEYWORDS):
                score -= 40 
            
            # Extension cleanup
            if any(email.endswith(x) for x in ['.png', '.jpg', '.js', '.css']):
                continue

            item['score'] = score
            
            # THRESHOLD: > 10
            # This allows a "Site" source (+35) to pass easily.
            # This allows a "Footprint" source (0) to pass ONLY if it matches the domain (+40) or name (+30).
            if score > 10: 
                scored_candidates.append(item)

        # Remove duplicates (keep highest score)
        unique_map = {}
        for item in scored_candidates:
            if item['email'] not in unique_map or item['score'] > unique_map[item['email']]['score']:
                unique_map[item['email']] = item
        
        final_list = list(unique_map.values())
        return sorted(final_list, key=lambda x: x['score'], reverse=True)

    def _get_domain(self, url):
        try:
            return urlparse(str(url)).netloc.replace("www.", "")
        except: return ""