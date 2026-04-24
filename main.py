import json
import pandas as pd
from agents import UserAgent, BrandAgent, PublisherAgent
from tqdm import tqdm

# LOAD DATA
with open('users_data.json', 'r') as f:
    users_data = json.load(f)
with open('brands_data.json', 'r') as f:
    brands_data = json.load(f)

# INITIALIZE AGENTS
brands = [BrandAgent(b) for b in brands_data]
publisher = PublisherAgent()

results = []

print(f"Starting Simulation with {len(users_data)} Users and {len(brands)} Brands...")

for user_profile in tqdm(users_data):
    user = UserAgent(user_profile)
    query = user.current_query

    # --- AUCTION 1: STATIC BASELINE [cite: 165] ---
    static_bids = []
    for brand in brands:
        ad = brand.select_static_ad(query)
        # In baseline, 'Quality Score' is generic. Let's simulate a bid of $1.00
        # We define Static Quality Score as lower because it lacks personalization
        pctr = user.evaluate_ad(ad)
        ad_rank = publisher.calculate_rank(bid=1.0, quality_score=pctr)

        static_bids.append({
            "brand": brand.name,
            "ad": ad,
            "pctr": pctr,
            "rank": ad_rank
        })

    # Pick Winner for Static
    static_winner = max(static_bids, key=lambda x: x['rank'])

    # --- AUCTION 2: GENERATIVE NEGOTIATION [cite: 170] ---
    gen_bids = []
    for brand in brands:
        # Pass user history to the brand [cite: 176]
        # NOTE: set use_dalle=False for speed/cost, True for full demo
        ad = brand.generate_dynamic_ad(query, user.history, use_dalle=False)

        # User evaluates the HIGHLY personalized ad
        pctr = user.evaluate_ad(ad)
        # Even with same $1.00 bid, Quality Score (pCTR) should be higher
        ad_rank = publisher.calculate_rank(bid=1.0, quality_score=pctr)

        gen_bids.append({
            "brand": brand.name,
            "ad": ad,
            "pctr": pctr,
            "rank": ad_rank
        })

    # Pick Winner for Generative
    gen_winner = max(gen_bids, key=lambda x: x['rank'])

    # RECORD RESULTS
    results.append({
        "user_id": user.profile['id'],
        "query": query,
        "static_winner_brand": static_winner['brand'],
        "static_winner_pctr": static_winner['pctr'],
        "gen_winner_brand": gen_winner['brand'],
        "gen_winner_pctr": gen_winner['pctr'],
        "lift": gen_winner['pctr'] - static_winner['pctr']
    })

# OUTPUT RESULTS
df = pd.DataFrame(results)
print("\n--- SIMULATION RESULTS ---")
print(f"Average Static pCTR: {df['static_winner_pctr'].mean():.4f}")
print(f"Average Generative pCTR: {df['gen_winner_pctr'].mean():.4f}")
print(f"Average Lift: {df['lift'].mean():.4f}")

# Save to CSV for your paper [cite: 207]
df.to_csv("simulation_results.csv", index=False)
print("Results saved to simulation_results.csv")