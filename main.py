import sys
import asyncio
import warnings
import pandas as pd
import os

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

warnings.filterwarnings("ignore")

from modules.resolver import TargetResolver
from modules.harvester import DeepHarvester
from modules.footprint import DigitalFootprint
from modules.archivist import TheArchivist
from modules.cms_hunter import CMSHunter
from modules.ranking import ConfidenceEngine

# CONFIG: Auto-detect input file if needed, or hardcode
INPUT_FILE = "input/raleigh-mechanic-20260115.csv"
OUTPUT_DIR = "output"

async def engage_vantage_node():
    print("/// VANTAGE NODE v4.3 :: FINAL PRODUCTION ///")
    
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"[!] Input file {INPUT_FILE} not found.")
        return

    # INIT MODULES
    resolver = TargetResolver()
    harvester = DeepHarvester()
    footprint = DigitalFootprint()
    archivist = TheArchivist()
    cms_hunter = CMSHunter()
    judge = ConfidenceEngine()

    results = []
    total_targets = len(df)
    
    print(f"[*] Processing {total_targets} targets via Greedy Protocol...")

    for index, row in df.iterrows():
        business_name = row.get('BusinessName', 'Unknown')
        raw_url = row.get('WebsiteURL', '')
        if pd.isna(raw_url): raw_url = ""
        city = "Raleigh"
        
        print(f"\n[{index+1}/{total_targets}] Targeting: {business_name}")

        raw_intelligence = [] 
        
        # --- PHASE 1: RESOLVE ---
        working_url = raw_url
        is_junk = "googleusercontent" in str(working_url) or not str(working_url).strip() or str(working_url).lower() == 'nan'
        
        if is_junk:
            resolved = resolver.validate_target(business_name, working_url, city)
            working_url = resolved if resolved else None

        # --- PHASE 2: GREEDY HARVEST ---
        if working_url and "googleusercontent" not in working_url:
            # A. Direct Site
            try:
                intel = await harvester.extract_intel(working_url)
                for email in intel['emails']:
                    raw_intelligence.append({'email': email, 'source': f"Site({working_url})"})
            except: pass

            # B. CMS API
            try:
                cms_intel = await cms_hunter.extract_users(working_url)
                if cms_intel['usernames']:
                    cms_emails = cms_hunter.construct_emails(cms_intel['usernames'], working_url)
                    for email in cms_emails:
                        raw_intelligence.append({'email': email, 'source': "WordPress_API"})
            except: pass

            # C. Archive (Deep Scan)
            try:
                ghost_emails = await archivist.recover_ghost_data(working_url)
                for email in ghost_emails:
                    raw_intelligence.append({'email': email, 'source': "Wayback_Archive"})
            except: pass

        # --- PHASE 3: FOOTPRINT ---
        try:
            external_emails = footprint.hunt_external_signal(business_name, city)
            for email in external_emails:
                raw_intelligence.append({'email': email, 'source': "Ext_Footprint"})
        except: pass

        # --- PHASE 4: RANKING ---
        scored_intel = judge.assess_intel(raw_intelligence, business_name, working_url)
        
        final_str = ""
        sources_str = ""
        
        if scored_intel:
            best_emails = [x['email'] for x in scored_intel]
            
            # Console Feedback
            for item in scored_intel:
                print(f"      [+] HIT: {item['email']:<35} | Score: {item['score']} | Src: {item['source']}")
            
            final_str = ", ".join(best_emails)
            sources_str = " | ".join([f"{x['source']}({x['score']})" for x in scored_intel])
        else:
            print("      [-] Signal Silence.")

        # --- STRUCTURE OUTPUT ---
        result_row = row.to_dict()
        
        # 1. Update the Main Columns
        result_row['Email'] = final_str
        if working_url:
            result_row['WebsiteURL'] = working_url 
            
        # 2. Add Audit Trail (RENAMED)
        result_row['Sources'] = sources_str
        
        # 3. Clean up Developer Columns
        for col in ['Vantage_Email', 'Vantage_Confidence', 'Linked_Entities', 'Vantage_Sources']:
            result_row.pop(col, None)
            
        results.append(result_row)

    # SAVE
    output_df = pd.DataFrame(results)
    if not os.path.exists(OUTPUT_DIR): os.makedirs(OUTPUT_DIR)
    
    base_name = os.path.splitext(os.path.basename(INPUT_FILE))[0]
    out_file = os.path.join(OUTPUT_DIR, f"{base_name}_emails.csv")
    
    output_df.to_csv(out_file, index=False)
    print(f"\n/// MISSION COMPLETE. Output saved to: {out_file} ///")

if __name__ == "__main__":
    asyncio.run(engage_vantage_node())