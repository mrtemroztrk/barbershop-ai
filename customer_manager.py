import os
import json
import aiofiles
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class CustomerManager:
    def __init__(self):
        self.customer_chat_dir = "customer-chat"
        self.ensure_directories()
    
    def ensure_directories(self):
        """Ensure required directories exist"""
        os.makedirs(self.customer_chat_dir, exist_ok=True)
        os.makedirs("data", exist_ok=True)
    
    async def register_customer(self, user_id: int, user_name: str):
        """Register a new customer or update existing one"""
        customer_file = os.path.join(self.customer_chat_dir, f"{user_id}.json")
        
        customer_data = {
            "user_id": user_id,
            "user_name": user_name,
            "first_interaction": datetime.now().isoformat(),
            "last_interaction": datetime.now().isoformat(),
            "chat_history": [],
            "preferences": {},
            "insights": {
                "hair_type": None,
                "skin_type": None,
                "preferred_services": [],
                "product_interests": [],
                "visit_frequency": None,
                "budget_range": None,
                "special_notes": []
            },
            "loyalty": {
                "points": 0,
                "total_spent": 0,
                "visit_count": 0,
                "last_visit": None,
                "tier": "bronze"
            }
        }
        
        # If customer exists, update only basic info
        if os.path.exists(customer_file):
            async with aiofiles.open(customer_file, 'r', encoding='utf-8') as f:
                existing_data = json.loads(await f.read())
                existing_data["user_name"] = user_name
                existing_data["last_interaction"] = datetime.now().isoformat()
                customer_data = existing_data
        
        async with aiofiles.open(customer_file, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(customer_data, ensure_ascii=False, indent=2))
        
        logger.info(f"Customer {user_id} ({user_name}) registered/updated")
    
    async def save_chat_message(self, user_id: int, message: str, sender: str):
        """Save a chat message for a customer"""
        customer_file = os.path.join(self.customer_chat_dir, f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            await self.register_customer(user_id, "Unknown User")
        
        async with aiofiles.open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.loads(await f.read())
        
        # Ensure chat_history exists
        if "chat_history" not in customer_data:
            customer_data["chat_history"] = []
        
        chat_entry = {
            "timestamp": datetime.now().isoformat(),
            "sender": sender,
            "message": message
        }
        
        customer_data["chat_history"].append(chat_entry)
        customer_data["last_interaction"] = datetime.now().isoformat()
        
        # Keep only last 100 messages to avoid file size issues
        if len(customer_data["chat_history"]) > 100:
            customer_data["chat_history"] = customer_data["chat_history"][-100:]
        
        async with aiofiles.open(customer_file, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(customer_data, ensure_ascii=False, indent=2))
    
    async def get_customer_context(self, user_id: int) -> Dict:
        """Get customer context for AI conversations"""
        customer_file = os.path.join(self.customer_chat_dir, f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return {"new_customer": True}
        
        async with aiofiles.open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.loads(await f.read())
        
        # Return relevant context (not full chat history to avoid token limits)
        context = {
            "user_name": customer_data.get("user_name", "Unknown"),
            "preferences": customer_data.get("preferences", {}),
            "insights": customer_data.get("insights", {}),
            "loyalty": customer_data.get("loyalty", {}),
            "recent_messages": customer_data.get("chat_history", [])[-10:]  # Last 10 messages
        }
        
        return context
    
    async def update_customer_insights(self, user_id: int, user_message: str, bot_response: str):
        """Update customer insights based on conversation"""
        customer_file = os.path.join(self.customer_chat_dir, f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return
        
        async with aiofiles.open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.loads(await f.read())
        
        insights = customer_data.get("insights", {})
        
        # Simple keyword-based insight extraction
        message_lower = user_message.lower()
        
        # Hair type detection
        if any(word in message_lower for word in ["yağlı saç", "yağlı saçım"]):
            insights["hair_type"] = "yağlı"
        elif any(word in message_lower for word in ["kuru saç", "kuru saçım"]):
            insights["hair_type"] = "kuru"
        elif any(word in message_lower for word in ["normal saç", "normal saçım"]):
            insights["hair_type"] = "normal"
        
        # Skin type detection
        if any(word in message_lower for word in ["hassas cilt", "hassas cilim"]):
            insights["skin_type"] = "hassas"
        elif any(word in message_lower for word in ["yağlı cilt", "yağlı cilim"]):
            insights["skin_type"] = "yağlı"
        elif any(word in message_lower for word in ["kuru cilt", "kuru cilim"]):
            insights["skin_type"] = "kuru"
        
        # Service interests
        services = ["saç kesim", "sakal", "cilt bakım", "gelin damat"]
        for service in services:
            if service in message_lower and service not in insights.get("preferred_services", []):
                if "preferred_services" not in insights:
                    insights["preferred_services"] = []
                insights["preferred_services"].append(service)
        
        # Product interests
        products = ["şampuan", "wax", "sakal yağı", "krem", "jel"]
        for product in products:
            if product in message_lower and product not in insights.get("product_interests", []):
                if "product_interests" not in insights:
                    insights["product_interests"] = []
                insights["product_interests"].append(product)
        
        # Special notes for marketing
        special_notes = insights.get("special_notes", [])
        
        if any(word in message_lower for word in ["pahalı", "ucuz", "fiyat"]):
            if "fiyat_hassas" not in special_notes:
                special_notes.append("fiyat_hassas")
        
        if any(word in message_lower for word in ["organik", "doğal"]):
            if "organik_ürün_tercihi" not in special_notes:
                special_notes.append("organik_ürün_tercihi")
        
        if any(word in message_lower for word in ["düğün", "nikah", "özel gün"]):
            if "özel_gün_ihtiyacı" not in special_notes:
                special_notes.append("özel_gün_ihtiyacı")
        
        insights["special_notes"] = special_notes
        customer_data["insights"] = insights
        
        async with aiofiles.open(customer_file, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(customer_data, ensure_ascii=False, indent=2))
    
    async def get_customer_segment(self, user_id: int) -> str:
        """Determine customer segment for targeted marketing"""
        customer_file = os.path.join(self.customer_chat_dir, f"{user_id}.json")
        
        if not os.path.exists(customer_file):
            return "yeni_musteri"
        
        async with aiofiles.open(customer_file, 'r', encoding='utf-8') as f:
            customer_data = json.loads(await f.read())
        
        loyalty = customer_data.get("loyalty", {})
        visit_count = loyalty.get("visit_count", 0)
        total_spent = loyalty.get("total_spent", 0)
        last_visit = loyalty.get("last_visit")
        
        # Calculate days since last visit
        days_since_visit = 999
        if last_visit:
            try:
                last_visit_date = datetime.fromisoformat(last_visit)
                days_since_visit = (datetime.now() - last_visit_date).days
            except:
                pass
        
        # Segment determination
        if visit_count <= 1:
            return "yeni_musteri"
        elif total_spent >= 1000 or loyalty.get("points", 0) >= 500:
            return "vip_musteri"
        elif visit_count >= 5 and days_since_visit <= 30:
            return "sadik_musteri"
        elif days_since_visit > 90 and visit_count >= 2:
            return "kayip_musteri"
        else:
            return "normal_musteri"
    
    async def get_all_customers_for_segment(self, segment: str) -> List[Dict]:
        """Get all customers in a specific segment for marketing campaigns"""
        customers = []
        
        if not os.path.exists(self.customer_chat_dir):
            return customers
        
        for filename in os.listdir(self.customer_chat_dir):
            if filename.endswith('.json'):
                user_id = int(filename.replace('.json', ''))
                customer_segment = await self.get_customer_segment(user_id)
                
                if customer_segment == segment:
                    async with aiofiles.open(
                        os.path.join(self.customer_chat_dir, filename), 'r', encoding='utf-8'
                    ) as f:
                        customer_data = json.loads(await f.read())
                        customers.append(customer_data)
        
        return customers