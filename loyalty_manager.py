import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class LoyaltyManager:
    def __init__(self):
        self.loyalty_file = "data/loyalty.json"
        self.loyalty_data = self.load_loyalty_data()
    
    def load_loyalty_data(self) -> Dict:
        """Load loyalty program data from JSON file"""
        try:
            with open(self.loyalty_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("loyalty.json dosyası bulunamadı!")
            return {"loyalty_program": {}, "customer_segments": {}}
    
    async def get_customer_loyalty_info(self, user_id: int) -> Dict:
        """Get customer's loyalty information"""
        from customer_manager import CustomerManager
        customer_manager = CustomerManager()
        
        customer_file = os.path.join("customer-chat", f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return {
                "points": 0,
                "total_spent": 0,
                "visit_count": 0,
                "tier": "bronze",
                "next_tier_points": 100
            }
        
        with open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.load(f)
        
        loyalty_info = customer_data.get("loyalty", {})
        
        # Calculate tier
        points = loyalty_info.get("points", 0)
        tier = self.calculate_tier(points)
        loyalty_info["tier"] = tier
        loyalty_info["next_tier_points"] = self.get_next_tier_points(points)
        
        return loyalty_info
    
    def calculate_tier(self, points: int) -> str:
        """Calculate customer tier based on points"""
        if points >= 500:
            return "platinum"
        elif points >= 200:
            return "gold"
        elif points >= 100:
            return "silver"
        else:
            return "bronze"
    
    def get_next_tier_points(self, current_points: int) -> int:
        """Get points needed for next tier"""
        if current_points < 100:
            return 100 - current_points
        elif current_points < 200:
            return 200 - current_points
        elif current_points < 500:
            return 500 - current_points
        else:
            return 0  # Already at highest tier
    
    async def add_points(self, user_id: int, service_type: str, amount_spent: float):
        """Add loyalty points for a service"""
        customer_file = os.path.join("customer-chat", f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return
        
        with open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.load(f)
        
        loyalty_info = customer_data.get("loyalty", {})
        point_system = self.loyalty_data.get("loyalty_program", {}).get("point_system", {})
        
        # Calculate points based on service type
        points_to_add = 0
        if service_type in point_system:
            points_to_add = point_system[service_type]
        else:
            # Default: 1 point per 10 TL spent
            points_to_add = int(amount_spent / 10)
        
        # Update loyalty info
        loyalty_info["points"] = loyalty_info.get("points", 0) + points_to_add
        loyalty_info["total_spent"] = loyalty_info.get("total_spent", 0) + amount_spent
        loyalty_info["visit_count"] = loyalty_info.get("visit_count", 0) + 1
        loyalty_info["last_visit"] = datetime.now().isoformat()
        
        customer_data["loyalty"] = loyalty_info
        
        with open(customer_file, 'w', encoding='utf-8') as f:
            json.dump(customer_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Added {points_to_add} points to customer {user_id} for {service_type}")
        
        return points_to_add
    
    async def get_available_rewards(self, user_id: int) -> List[Dict]:
        """Get rewards that customer can claim"""
        loyalty_info = await self.get_customer_loyalty_info(user_id)
        customer_points = loyalty_info.get("points", 0)
        
        rewards = self.loyalty_data.get("loyalty_program", {}).get("rewards", [])
        available_rewards = []
        
        for reward in rewards:
            required_points = reward.get("required_points", 0)
            if customer_points >= required_points:
                available_rewards.append(reward)
        
        return available_rewards
    
    async def redeem_reward(self, user_id: int, reward_id: str) -> bool:
        """Redeem a loyalty reward"""
        customer_file = os.path.join("customer-chat", f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return False
        
        # Find reward
        rewards = self.loyalty_data.get("loyalty_program", {}).get("rewards", [])
        reward = None
        for r in rewards:
            if r.get("id") == reward_id:
                reward = r
                break
        
        if not reward:
            return False
        
        # Check if customer has enough points
        loyalty_info = await self.get_customer_loyalty_info(user_id)
        customer_points = loyalty_info.get("points", 0)
        required_points = reward.get("required_points", 0)
        
        if customer_points < required_points:
            return False
        
        # Deduct points
        with open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.load(f)
        
        customer_data["loyalty"]["points"] -= required_points
        
        # Add to redemption history
        if "redemption_history" not in customer_data["loyalty"]:
            customer_data["loyalty"]["redemption_history"] = []
        
        redemption = {
            "reward_id": reward_id,
            "reward_name": reward.get("name", ""),
            "points_used": required_points,
            "date": datetime.now().isoformat()
        }
        customer_data["loyalty"]["redemption_history"].append(redemption)
        
        with open(customer_file, 'w', encoding='utf-8') as f:
            json.dump(customer_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Customer {user_id} redeemed reward {reward_id}")
        return True
    
    def get_tier_benefits(self, tier: str) -> List[str]:
        """Get benefits for a specific tier"""
        benefits = {
            "bronze": [
                "Temel puan kazanma",
                "Özel günlerde %5 indirim"
            ],
            "silver": [
                "Temel puan kazanma",
                "Özel günlerde %10 indirim",
                "Ücretsiz saç yıkama (ayda 1)"
            ],
            "gold": [
                "1.5x puan kazanma",
                "Özel günlerde %15 indirim", 
                "Ücretsiz saç yıkama (ayda 2)",
                "Öncelikli randevu"
            ],
            "platinum": [
                "2x puan kazanma",
                "Özel günlerde %20 indirim",
                "Ücretsiz saç yıkama (sınırsız)",
                "Öncelikli randevu",
                "VIP cilt bakımı (3 ayda 1)"
            ]
        }
        return benefits.get(tier, [])
    
    async def get_points_summary_message(self, user_id: int) -> str:
        """Get formatted loyalty points summary"""
        loyalty_info = await self.get_customer_loyalty_info(user_id)
        available_rewards = await self.get_available_rewards(user_id)
        
        tier = loyalty_info.get("tier", "bronze")
        points = loyalty_info.get("points", 0)
        total_spent = loyalty_info.get("total_spent", 0)
        visit_count = loyalty_info.get("visit_count", 0)
        next_tier_points = loyalty_info.get("next_tier_points", 0)
        
        tier_emojis = {
            "bronze": "🥉",
            "silver": "🥈", 
            "gold": "🥇",
            "platinum": "💎"
        }
        
        message = f"""
⭐ **Berber VIP Club**

{tier_emojis.get(tier, "🥉")} **Seviyeniz:** {tier.title()}
🎯 **Mevcut Puanlarınız:** {points} puan
💰 **Toplam Harcamanız:** {total_spent} TL
🏆 **Ziyaret Sayısı:** {visit_count}

"""
        
        if next_tier_points > 0:
            message += f"🎯 **Bir sonraki seviye için:** {next_tier_points} puan\n\n"
        
        # Show tier benefits
        benefits = self.get_tier_benefits(tier)
        message += f"🎁 **{tier.title()} Avantajlarınız:**\n"
        for benefit in benefits:
            message += f"• {benefit}\n"
        
        message += "\n"
        
        # Show available rewards
        if available_rewards:
            message += "🏆 **Kullanabileceğiniz Ödüller:**\n"
            for reward in available_rewards[:3]:  # Show max 3 rewards
                message += f"• {reward['name']} ({reward['required_points']} puan)\n"
        else:
            message += "💡 Daha fazla puan toplayarak ödüller kazanabilirsiniz!\n"
        
        return message