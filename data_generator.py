import pandas as pd
import json
import os
from openai import OpenAI
from tqdm import tqdm  # For progress bars

# CONFIGURATION
import os
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

NUM_USERS = 10  # Start small for testing (change to 1000 for full run)
NUM_BRANDS = 10  # [cite: 149]


def generate_brands():
    """
    Creates 10 distinct brand personas as defined in the design doc.
    [cite: 154, 155, 156, 157, 158]
    """
    brands = [
        {"name": "Nike", "persona": "Performance, Athletics, 'Just Do It'",
         "catalog": ["Running Shoe", "Compression Gear"]},
        {"name": "Adidas", "persona": "Streetwear, Culture, Originals", "catalog": ["Superstar Sneaker", "Tracksuit"]},
        {"name": "Allbirds", "persona": "Sustainability, Comfort, Wool", "catalog": ["Wool Runner", "Tree Breezer"]},
        {"name": "Hoka", "persona": "Orthopedic, Maximalist Cushioning", "catalog": ["Bondi 8", "Recovery Slide"]},
        {"name": "Gucci", "persona": "Luxury, High Fashion, Status", "catalog": ["Ace Sneaker", "Leather Loafer"]},
        {"name": "Payless", "persona": "Budget, Family, Value", "catalog": ["Canvas Slip-on", "School Shoe"]},
        {"name": "Salomon", "persona": "Niche, Trail Running, Technical", "catalog": ["Speedcross", "Hiking Boot"]},
        {"name": "Vans", "persona": "Skateboarding, Youth, Canvas", "catalog": ["Old Skool", "Slip-On"]},
        {"name": "Puma", "persona": "Sportstyle, Speed, Motorsport", "catalog": ["Suede Classic", "RS-X"]},
        {"name": "Reebok", "persona": "Fitness, Crossfit, Retro", "catalog": ["Nano X3", "Club C"]}
    ]

    # Save to JSON
    with open('brands_data.json', 'w') as f:
        json.dump(brands, f, indent=4)
    print(f"✅ Generated {len(brands)} Brand Personas.")


def generate_users(num_users):
    """
    Uses GPT-4o to generate synthetic user profiles with 'Sequence' and 'Non-Sequence' features.
    [cite: 161, 162]
    """
    users = []
    print(f"Generating {num_users} User Profiles... (This may take time)")

    prompt = """
    Generate a JSON object representing a single e-commerce user.
    Fields required:
    1. 'id': Unique integer
    2. 'demographics': {age, gender, location, device} (Non-Sequence Features)
    3. 'history': List of 10 strings representing past search queries or actions showing a coherent story (e.g., training for a marathon, planning a wedding). (Sequence Features)
    4. 'current_query': A string representing their NEXT immediate search query related to shoes/footwear.

    Output ONLY valid JSON.
    """

    for i in range(num_users):
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8
            )
            user_data = json.loads(response.choices[0].message.content.replace("```json", "").replace("```", ""))
            user_data['id'] = i
            users.append(user_data)
        except Exception as e:
            print(f"Error generating user {i}: {e}")

    with open('users_data.json', 'w') as f:
        json.dump(users, f, indent=4)
    print(f"✅ Generated {len(users)} User Profiles.")


if __name__ == "__main__":
    generate_brands()
    generate_users(NUM_USERS)