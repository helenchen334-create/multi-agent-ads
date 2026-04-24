import json
from openai import OpenAI
import random

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class UserAgent:
    """
    Simulates the User.
    Role: Holds history and evaluates ads (LLM-as-a-Judge). [cite: 125, 129]
    """

    def __init__(self, profile_data):
        self.profile = profile_data
        self.history = profile_data['history']  # Sequence Features [cite: 127]
        self.context = profile_data['demographics']  # Non-Sequence Features [cite: 128]
        self.current_query = profile_data['current_query']

    def evaluate_ad(self, ad_content):
        """
        Uses GPT-4o to predict Probability of Click (pCTR). [cite: 191, 192]
        """
        prompt = f"""
        Roleplay: You are a user with this history: {self.history} and demographics: {self.context}.
        Your current intent (search) is: "{self.current_query}".

        You are shown this Ad:
        Headline: {ad_content['headline']}
        Image Description: {ad_content['image_desc']}

        Task: On a scale of 0.0 to 1.0, how likely are you to click this ad?
        Output ONLY the float number.
        """
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0
            )
            return float(response.choices[0].message.content.strip())
        except:
            return 0.0


class BrandAgent:
    """
    Simulates the Advertiser (Nike, Adidas, etc.).
    Capabilities: Static Retrieval vs. Generative Creation. [cite: 130]
    """

    def __init__(self, brand_data):
        self.name = brand_data['name']
        self.persona = brand_data['persona']
        self.catalog = brand_data['catalog']

    def select_static_ad(self, query):
        """
        Strategy A: Baseline. Picks a generic asset from catalog. [cite: 165]
        """
        # Simple logic: Pick random item from catalog + Generic Headline
        product = random.choice(self.catalog)
        return {
            "type": "Static",
            "brand": self.name,
            "headline": f"{self.name} {product} - Buy Now",
            "image_desc": f"A standard white-background photo of a {self.name} {product}."
        }

    def generate_dynamic_ad(self, query, user_history, use_dalle=False):
        """
        Strategy B: Generative Negotiation (The GEM Step). [cite: 170]
        Uses GPT-4o to rewrite copy and DALL-E 3 (optional) for image.
        """
        # 1. Intent Extraction & Content Generation [cite: 171, 175]
        prompt = f"""
        You are the Ad Agent for {self.name} ({self.persona}).
        User Query: "{query}"
        User History (Context): {user_history}

        Task: Generate a customized ad.
        1. Headline: Rewrite a product name to match their hidden intent/history.
        2. Image Description: Describe a background/scene that fits their context (e.g., muddy trail, city street).

        Output JSON: {{"headline": "...", "image_desc": "..."}}
        """

        response = client.chat.completions.create(
            model="gpt-4o",  # [cite: 197]
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        content = json.loads(response.choices[0].message.content)

        # 2. Image Generation (Optional flag to save cost/time) [cite: 198]
        image_url = "Simulated_Image_URL"
        if use_dalle:
            try:
                img_response = client.images.generate(
                    model="dall-e-3",
                    prompt=f"{content['image_desc']} featuring {self.name} footwear. High quality product photography.",
                    size="1024x1024",
                    quality="standard",
                    n=1,
                )
                image_url = img_response.data[0].url
            except Exception as e:
                print(f"DALL-E Error: {e}")

        return {
            "type": "Generative",
            "brand": self.name,
            "headline": content['headline'],
            "image_desc": content['image_desc'],
            "image_url": image_url
        }


class PublisherAgent:
    """
    Simulates Google Ads Auction.
    Calculates Quality Score and Ad Rank. [cite: 138]
    """

    def calculate_rank(self, bid, quality_score):
        # AdRank = Bid * Quality Score [cite: 108]
        return bid * quality_score