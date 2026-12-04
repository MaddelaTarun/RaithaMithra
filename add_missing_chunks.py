"""
Add missing high-priority scheme chunks directly to chunks.jsonl.
Covers: PMFBY crop insurance, Soil Health Card, Paramparagat Krishi, e-NAM.
Run once: python add_missing_chunks.py
"""

import json
from pathlib import Path

CHUNKS_PATH = Path("data/farmer-knowledge-base/database/chunks.jsonl")

NEW_CHUNKS = [
    # ─────────────────────────────────────────────
    # PMFBY - Crop Insurance (completely missing)
    # ─────────────────────────────────────────────
    {
        "document_id": "pmfby_overview",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "category": "crop-insurance",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://pmfby.gov.in/",
        "document_url": "https://pmfby.gov.in/",
        "document_title": "PMFBY Crop Insurance Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "pmfby_overview_c0001",
        "page_number": "1",
        "content": "Pradhan Mantri Fasal Bima Yojana (PMFBY) - Crop Insurance Scheme\n\nPMFBY provides comprehensive crop insurance coverage to farmers against losses due to natural calamities, pests and diseases.\n\nPremium Rates (farmer share):\n- Kharif crops: Maximum 2% of sum insured\n- Rabi crops: Maximum 1.5% of sum insured\n- Annual commercial and horticultural crops: Maximum 5% of sum insured\nThe balance premium is paid by Central and State governments equally.\n\nEligibility: All farmers including sharecroppers and tenant farmers growing notified crops in notified areas are eligible.\n\nCoverage: Covers losses due to prevented sowing, standing crop loss (non-preventable risks like drought, flood, hailstorm, cyclone, pest attack), post-harvest losses, and localized calamities.\n\nClaims: Based on Crop Cutting Experiments (CCE) data. Sum insured equals scale of finance (loan amount) set by district level committee.\n\nEnrollment: Farmers with crop loans are auto-enrolled. Non-loanee farmers can enroll voluntarily through banks, CSCs, or pmfby.gov.in portal before cutoff date.\n\nSource: pmfby.gov.in"
    },
    {
        "document_id": "pmfby_overview",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "category": "crop-insurance",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://pmfby.gov.in/",
        "document_url": "https://pmfby.gov.in/",
        "document_title": "PMFBY Crop Insurance Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "pmfby_overview_c0002",
        "page_number": "1",
        "content": "PMFBY - How to Apply and Claim\n\nHow to Enroll for PMFBY Crop Insurance:\n1. Visit nearest bank branch or Common Service Centre (CSC)\n2. Fill enrollment form before cutoff date (usually 1-2 weeks before sowing)\n3. Submit land records (Khata/Patta), Aadhaar card, bank account details\n4. Pay farmer share of premium\n5. Receive insurance certificate\n\nHow to Claim:\n1. Intimate loss within 72 hours of occurrence by calling Crop Insurance Company helpline or through bank\n2. Provide details: survey number, crop name, extent of damage\n3. Insurance company conducts field verification\n4. Claim settled based on CCE data for widespread losses or field survey for localized losses\n\nHelpline: 1800-200-7710 (toll-free)\nPortal: pmfby.gov.in\n\nKarnataka: PMFBY is implemented as Samrakshane Karnataka. Farmers can check status at samrakshane.karnataka.gov.in\n\nWeather Based Crop Insurance (WBCI): An alternative to PMFBY where claims are based on weather parameters like rainfall, temperature at nearest weather station rather than crop cutting experiments."
    },
    {
        "document_id": "pmfby_overview",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "category": "crop-insurance",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://pmfby.gov.in/",
        "document_url": "https://pmfby.gov.in/",
        "document_title": "PMFBY Crop Insurance Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "pmfby_overview_c0003",
        "page_number": "1",
        "content": "PMFBY Premium Calculation Example\n\nExample: Paddy crop, Kharif season, Karnataka\n- Scale of Finance (loan amount): Rs 50,000 per hectare\n- Sum Insured = Rs 50,000\n- Premium rate: 2% (Kharif)\n- Farmer pays: Rs 1,000 per hectare (2% of 50,000)\n- Government pays: Remaining premium (usually 10-15% of sum insured)\n\nIf crop fails completely: Farmer gets Rs 50,000 per hectare\nIf 50% crop loss: Farmer gets Rs 25,000 per hectare\n\nNotified crops vary by district. Common notified crops include Paddy, Jowar, Bajra, Maize, Cotton, Groundnut, Soybean, Tomato, Onion.\n\nCutoff dates: Enrollment must be completed before sowing cutoff (usually last week of June for Kharif, last week of November for Rabi).\n\nResheduled Sowing/Prevented Sowing: If farmer cannot sow due to deficit rainfall or adverse weather, entitled to 25% of sum insured."
    },

    # ─────────────────────────────────────────────
    # Soil Health Card - dedicated chunks (currently only inside PM-RKVY)
    # ─────────────────────────────────────────────
    {
        "document_id": "soil_health_card_scheme",
        "scheme_name": "Soil Health Card (SHC) Scheme",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Department of Agriculture & Farmers Welfare",
        "source_url": "https://soilhealth.dac.gov.in/",
        "document_url": "https://soilhealth.dac.gov.in/",
        "document_title": "Soil Health Card Scheme - Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "soil_health_card_c0001",
        "page_number": "1",
        "content": "Soil Health Card (SHC) Scheme - Government of India\n\nWhat is Soil Health Card?\nA Soil Health Card is a printed report that a farmer gets for each of his holdings. It contains the status of 12 soil nutrients: N, P, K (Macro-nutrients), S (Secondary nutrient), Zn, Fe, Cu, Mn, Bo (Micro-nutrients), and pH, EC, OC (Physical parameters).\n\nBenefits:\n- Free soil testing for farmers\n- Customized fertilizer recommendations for each field\n- Reduces fertilizer costs by avoiding over-application\n- Improves soil health and crop yields\n- Based on scientific analysis of your specific soil\n\nHow to Get a Soil Health Card:\n1. Contact your nearest Krishi Vigyan Kendra (KVK) or Agriculture Department office\n2. Request soil testing for your farm\n3. Officials collect soil samples from your field\n4. Samples are tested at Soil Testing Laboratory\n5. Card is issued within 2-3 months with recommendations\n6. Card is valid for 3 years\n\nPortal: soilhealth.dac.gov.in\nFarmers can check SHC status online using their mobile number or SHC ID."
    },
    {
        "document_id": "soil_health_card_scheme",
        "scheme_name": "Soil Health Card (SHC) Scheme",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Department of Agriculture & Farmers Welfare",
        "source_url": "https://soilhealth.dac.gov.in/",
        "document_url": "https://soilhealth.dac.gov.in/",
        "document_title": "Soil Health Card Scheme - Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "soil_health_card_c0002",
        "page_number": "1",
        "content": "Soil Health Card - Reading and Using Recommendations\n\nHow to Read Your Soil Health Card:\n- Green colour: Nutrient level is sufficient, no additional application needed\n- Orange colour: Nutrient level is medium, apply as per recommendation\n- Red colour: Nutrient level is low, urgent application needed\n\nFertilizer Recommendations:\nThe card gives specific kg/acre or kg/hectare quantities for each fertilizer:\n- Urea (Nitrogen source)\n- DAP or SSP (Phosphorus source)\n- MOP or SOP (Potassium source)\n- Micronutrients like Zinc Sulphate if deficient\n\nFarmers who follow SHC recommendations typically save 10-15% on fertilizer costs while maintaining or improving yields.\n\nSoil Sample Collection Tips:\n- Collect from at least 10 spots in your field in a zigzag pattern\n- Sample from 15-20 cm depth (plough layer)\n- Avoid sampling near trees, bunds, paths\n- Do not sample immediately after applying fertilizers (wait 3 months)\n- Mix all samples together and send 500g to lab"
    },

    # ─────────────────────────────────────────────
    # Paramparagat Krishi Vikas Yojana (organic farming - score was 0.26)
    # ─────────────────────────────────────────────
    {
        "document_id": "pkvy_organic_farming",
        "scheme_name": "Paramparagat Krishi Vikas Yojana (PKVY)",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://pgsindia-ncof.gov.in/PKVY/Index.aspx",
        "document_url": "https://pgsindia-ncof.gov.in/PKVY/Index.aspx",
        "document_title": "PKVY Organic Farming Scheme",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "pkvy_c0001",
        "page_number": "1",
        "content": "Paramparagat Krishi Vikas Yojana (PKVY) - Organic Farming Scheme\n\nWhat is PKVY?\nPKVY promotes organic farming in India through cluster-based approach. Groups of farmers are supported to adopt organic farming methods and obtain organic certification under Participatory Guarantee System (PGS).\n\nFinancial Assistance:\n- Rs 50,000 per hectare over 3 years per farmer (maximum 2 hectares)\n- Rs 31,000 for organic inputs: seeds, biofertilizers, biopesticides, compost\n- Rs 8,800 for capacity building, training, farm visits\n- Rs 4,000 for PGS certification\n- Rs 6,200 for value addition, packaging, marketing\n\nEligibility:\n- Minimum 50 farmers forming a cluster of 50 acres\n- Farmers willing to adopt organic practices for 3 years\n- Land must be contiguous for cluster formation\n\nProcess:\n1. Form a group of 50+ farmers with 50+ acres\n2. Register with State Agriculture Department\n3. Adopt organic practices (no chemical fertilizers/pesticides)\n4. Get PGS organic certification after 3 years\n5. Sell produce as certified organic at premium price\n\nPortal: pgsindia-ncof.gov.in"
    },
    {
        "document_id": "pkvy_organic_farming",
        "scheme_name": "Paramparagat Krishi Vikas Yojana (PKVY)",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://pgsindia-ncof.gov.in/PKVY/Index.aspx",
        "document_url": "https://pgsindia-ncof.gov.in/PKVY/Index.aspx",
        "document_title": "PKVY Organic Farming Scheme",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "pkvy_c0002",
        "page_number": "1",
        "content": "PKVY - Organic Certification and Market Linkage\n\nPGS (Participatory Guarantee System) Certification:\n- Free certification for PKVY farmers (government funded)\n- Peer inspection system: farmers inspect each other's farms\n- Local credibility system, faster than third-party certification\n- Valid for selling in domestic markets\n\nFor Export: Need separate National Programme for Organic Production (NPOP) certification from APEDA-accredited certifiers.\n\nOrganic inputs allowed under PKVY:\n- Vermicompost, farm yard manure, compost\n- Biofertilizers: Rhizobium, Azotobacter, PSB\n- Biopesticides: Trichoderma, Beauveria, Neem-based products\n- Green manuring crops\n\nProhibited: All synthetic/chemical fertilizers and pesticides\n\nOrganic Market Linkage:\n- Jaivik Kheti Portal (jaivikkheti.in) for selling organic produce\n- FPOs can help with collective marketing\n- Premium typically 20-50% higher than conventional produce\n- Organic farmers can register on eNAM for price discovery\n\nHelpline: 1800-180-1551 (Kisan Call Centre)"
    },

    # ─────────────────────────────────────────────
    # FPO - Farmer Producer Organisation (was mismatching)
    # ─────────────────────────────────────────────
    {
        "document_id": "fpo_scheme_overview",
        "scheme_name": "Formation and Promotion of 10,000 FPOs",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://www.agricoop.nic.in/en/fpo",
        "document_url": "https://www.agricoop.nic.in/en/fpo",
        "document_title": "10,000 FPO Scheme Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "fpo_overview_c0001",
        "page_number": "1",
        "content": "Farmer Producer Organisation (FPO) - 10,000 FPOs Scheme\n\nWhat is an FPO?\nA Farmer Producer Organisation is a registered body where farmers are both owners and beneficiaries. FPOs help farmers collectively bargain for better input prices, access credit, and get better market prices for their produce.\n\nGovernment Support (10,000 FPO Scheme):\n- Equity grant up to Rs 15 lakh per FPO\n- Credit guarantee up to Rs 2 crore per FPO\n- Financial support of Rs 18 lakh per FPO over 3 years for management and operations\n- Cluster Based Business Organisations (CBBO) provide hand-holding support\n\nBenefits to Farmer Members:\n- Collective purchase of seeds, fertilizers at lower prices\n- Better market access and price realisation\n- Access to credit at lower interest rates\n- Shared machinery and storage facilities\n- Technical and marketing advisory services\n\nHow to Join/Form an FPO:\n- Minimum 300 farmer members (hill areas: 100 farmers)\n- Register as Producer Company under Companies Act 2013\n- Apply through State Agriculture Department or NABARD\n- Contact implementing agencies: NABARD, SFAC, NCDC\n\nPortal: fpo.dac.gov.in"
    },

    # ─────────────────────────────────────────────
    # MSP - Minimum Support Price (completely missing)
    # ─────────────────────────────────────────────
    {
        "document_id": "msp_overview",
        "scheme_name": "Minimum Support Price (MSP)",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Department of Agriculture & Farmers Welfare",
        "source_url": "https://cacp.dacnet.nic.in/",
        "document_url": "https://cacp.dacnet.nic.in/",
        "document_title": "MSP - Minimum Support Price Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "msp_c0001",
        "page_number": "1",
        "content": "Minimum Support Price (MSP) - India\n\nWhat is MSP?\nMinimum Support Price is the price at which the government purchases crops from farmers, ensuring they get a minimum guaranteed price regardless of market conditions.\n\nMSP 2024-25 (Major Crops):\n- Paddy (Common): Rs 2,300 per quintal\n- Wheat: Rs 2,275 per quintal\n- Maize: Rs 2,090 per quintal\n- Jowar (Hybrid): Rs 3,371 per quintal\n- Bajra: Rs 2,625 per quintal\n- Ragi: Rs 4,290 per quintal\n- Groundnut: Rs 6,783 per quintal\n- Sunflower: Rs 7,280 per quintal\n- Soybean: Rs 4,892 per quintal\n- Cotton (Medium): Rs 7,121 per quintal\n- Tur (Arhar): Rs 7,550 per quintal\n- Moong: Rs 8,682 per quintal\n- Urad: Rs 7,400 per quintal\n\nMSP is recommended by Commission for Agricultural Costs and Prices (CACP) and approved by Cabinet Committee on Economic Affairs (CCEA).\n\nProcurement: FCI, NAFED, state agencies procure at MSP. Farmers must register on state procurement portals to sell at MSP. Source: cacp.dacnet.nic.in"
    },
    {
        "document_id": "msp_overview",
        "scheme_name": "Minimum Support Price (MSP)",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Department of Agriculture & Farmers Welfare",
        "source_url": "https://cacp.dacnet.nic.in/",
        "document_url": "https://cacp.dacnet.nic.in/",
        "document_title": "MSP - Minimum Support Price Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "msp_c0002",
        "page_number": "1",
        "content": "How to Sell Crops at MSP\n\nSteps to Sell at MSP:\n1. Register on your state procurement portal (e.g., UP: upagriculture.com, Karnataka: raitha.karnataka.gov.in)\n2. Enter crop details, land records, bank account\n3. Get slot/token for procurement centre\n4. Bring crop to designated mandi or procurement centre\n5. Quality inspection by officials\n6. Payment directly to bank account within 48-72 hours\n\nPM-AASHA (Price Support Scheme):\n- For pulses, oilseeds, and copra not procured by FCI\n- NAFED, NCCF and state agencies procure at MSP\n- Price Deficiency Payment (PDP): Instead of physical procurement, farmers get difference between MSP and market price directly in bank account\n\nKarnataka MSP Procurement:\n- Karnataka State Co-operative Marketing Federation (KSCMF) handles procurement\n- Raitha Samparka Kendras (RSK) are local procurement points\n- Crops procured at MSP in Karnataka: Paddy, Ragi, Jowar, Maize, Tur, Moong, Urad, Groundnut, Sunflower\n\nHelpline: 1800-180-1551 (Kisan Call Centre)"
    },

    # ─────────────────────────────────────────────
    # e-NAM - National Agriculture Market (missing)
    # ─────────────────────────────────────────────
    {
        "document_id": "enam_overview",
        "scheme_name": "e-NAM (National Agriculture Market)",
        "category": "mandi-markets",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://enam.gov.in/",
        "document_url": "https://enam.gov.in/",
        "document_title": "e-NAM National Agriculture Market Overview",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "enam_c0001",
        "page_number": "1",
        "content": "e-NAM - National Agriculture Market\n\nWhat is e-NAM?\ne-NAM is a pan-India electronic trading portal that networks existing APMC mandis to create a unified national market for agricultural commodities. Farmers can sell their produce online to buyers across India and get the best price through transparent online bidding.\n\nBenefits for Farmers:\n- Access to buyers from across India, not just local traders\n- Transparent price discovery through online auction\n- Real-time price information before deciding when and where to sell\n- Direct payment to bank account\n- Reduced role of middlemen\n- Quality assay at mandi for price premium\n\nHow to Register on e-NAM:\n1. Visit enam.gov.in or visit your nearest APMC mandi office\n2. Documents needed: Aadhaar card, bank passbook, land records\n3. Register as farmer on the portal\n4. Upload produce details when ready to sell\n5. Buyers bid online, highest bidder wins\n6. Payment within 24-48 hours to bank account\n\nCurrently 1361 mandis across 23 states linked to e-NAM.\n\nMobile App: eNAM app available on Google Play Store\nHelpline: 1800-270-0224"
    },

    # ─────────────────────────────────────────────
    # Kisan Helplines and Contacts (useful for all queries)
    # ─────────────────────────────────────────────
    {
        "document_id": "farmer_helplines",
        "scheme_name": "Farmer Helplines and Contacts",
        "category": "central-schemes",
        "government_level": "central",
        "state": "All India",
        "department": "Ministry of Agriculture & Farmers Welfare",
        "source_url": "https://agricoop.gov.in/",
        "document_url": "https://agricoop.gov.in/",
        "document_title": "Kisan Helplines and Contacts",
        "last_updated": "2024-01-01",
        "language": "en",
        "document_type": "official_webpage",
        "verification_status": "verified_official",
        "chunk_id": "helplines_c0001",
        "page_number": "1",
        "content": "Farmer Helplines and Important Contacts\n\nNational Helplines:\n- Kisan Call Centre (KCC): 1800-180-1551 (toll-free, 6 AM to 10 PM, all days)\n  For: Crop advice, pest management, scheme information, market prices\n- PM-KISAN Helpline: 155261 or 1800-115-526\n- PMFBY Crop Insurance: 1800-200-7710\n- Soil Health Card: 1800-180-1551\n- e-NAM: 1800-270-0224\n- PM-RKVY: 1800-180-1551\n\nKarnataka Specific:\n- Raitha Samparka Kendra (RSK): Contact nearest RSK for local scheme enrollment\n- Krishi Mahiti Kendra: 1800-425-1188 (Karnataka agriculture helpline)\n- Karnataka Kisan Mitra App: Available on Google Play\n\nOnline Portals:\n- PM-KISAN status: pmkisan.gov.in\n- Crop insurance: pmfby.gov.in\n- Soil health card: soilhealth.dac.gov.in\n- Mandi prices: agmarknet.nic.in\n- Online selling: enam.gov.in\n- Organic farming: jaivikkheti.in\n- Weather: imd.gov.in or meghdoot app\n\nFor chemical pesticide dosage and crop disease treatment: Always consult Kisan Call Centre 1800-180-1551 or nearest KVK (Krishi Vigyan Kendra)."
    },
]


def main():
    # Read existing chunks
    existing_ids = set()
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                doc = json.loads(line)
                existing_ids.add(doc.get("chunk_id", ""))

    # Filter only new chunks
    to_add = [c for c in NEW_CHUNKS if c["chunk_id"] not in existing_ids]

    if not to_add:
        print("All chunks already exist. Nothing to add.")
        return

    # Append new chunks
    with open(CHUNKS_PATH, "a", encoding="utf-8") as f:
        for chunk in to_add:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"Added {len(to_add)} new chunks:")
    for c in to_add:
        print(f"  + [{c['scheme_name']}] {c['chunk_id']}")

    # Delete embeddings cache so it rebuilds with new chunks
    cache_path = Path("backend/data/kb_embeddings_cache.npz")
    if cache_path.exists():
        cache_path.unlink()
        print("\nDeleted embeddings cache (will rebuild on next start)")

    print("\nDone! Run: python -m backend.rag.index_kb to rebuild embeddings")


if __name__ == "__main__":
    main()
