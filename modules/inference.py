from nameparser import HumanName

class InferenceEngine:
    def __init__(self):
        pass

    def generate_permutations(self, full_name, domain):
        """
        Returns a list of probable emails based on name + domain.
        Input: "John Doe", "mechanic.com"
        Output: ["john@mechanic.com", "jdoe@...", "john.doe@..."]
        """
        if not full_name or not domain: return []
        
        # Strip www.
        domain = domain.replace("www.", "").replace("http://", "").replace("https://", "").split("/")[0]
        
        name = HumanName(full_name)
        f = name.first.lower()
        l = name.last.lower()
        
        if not f or not l: return []

        perms = [
            f"{f}@{domain}",              # john@domain.com
            f"{f}{l}@{domain}",           # johndoe@domain.com
            f"{f}.{l}@{domain}",          # john.doe@domain.com
            f"{f[0]}{l}@{domain}",        # jdoe@domain.com
        ]
        return perms