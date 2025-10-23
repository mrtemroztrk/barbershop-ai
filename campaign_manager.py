import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class CampaignManager:
    def __init__(self):
        self.campaigns_file = "data/campaigns.json"
        self.shop_info_file = "data/shop_info.json"
        self.ensure_files()
        self.load_shop_info()
    
    def ensure_files(self):
        """Ensure campaign files exist"""
        if not os.path.exists(self.campaigns_file):
            # Load shop info for default campaigns
            try:
                with open(self.shop_info_file, 'r', encoding='utf-8') as f:
                    shop_data = json.load(f)
                shop_info = shop_data.get('shop_info', {})
                appointment_link = shop_info.get('appointment_link', 'https://berber-salonu.com/randevu')
                phone = shop_info.get('phone', '+90 555 123 45 67')
                website = shop_info.get('website', 'https://berber-salonu.com')
            except:
                appointment_link = 'https://berber-salonu.com/randevu'
                phone = '+90 555 123 45 67'
                website = 'https://berber-salonu.com'
            
            default_campaigns = {
                "campaigns": [
                    {
                        "id": "welcome_new",
                        "name": "Yeni Müşteri Karşılama",
                        "target_segment": "yeni_musteri",
                        "message": f"""
🎉 **Hoş Geldiniz!**

İlk ziyaretiniz için teşekkürler! Size özel %15 indirim kuponu:

🎁 **İNDİRİM15**

Bu kuponu bir sonraki randevunuzda kullanabilirsiniz.

📅 Randevu almak için: {appointment_link}
                        """,
                        "active": True,
                        "trigger_days": 1,
                        "max_sends": 1
                    },
                    {
                        "id": "comeback_offer",
                        "name": "Geri Dönüş Teklifi",
                        "target_segment": "kayip_musteri",
                        "message": f"""
😔 **Sizi özledik!**

Uzun zamandır görmediğimiz değerli müşterimiz, size özel %20 indirim!

🎁 **GERİDÖN20**

✨ **Sadece bu ay geçerli!**

📅 Hemen randevu alın: {appointment_link}
                        """,
                        "active": True,
                        "trigger_days": 90,
                        "max_sends": 2
                    },
                    {
                        "id": "loyalty_upgrade",
                        "name": "Sadakat Seviye Yükseltme",
                        "target_segment": "sadik_musteri",
                        "message": f"""
🏆 **VIP Müşterimiz!**

Sadık müşterimiz olduğunuz için özel VIP avantajlar:

💎 Öncelikli randevu
🎁 Her 5. hizmet ücretsiz
💇‍♂️ Ücretsiz cilt bakımı

📞 Bizi arayın: {phone}
                        """,
                        "active": True,
                        "trigger_days": 30,
                        "max_sends": 1
                    },
                    {
                        "id": "product_recommendation",
                        "name": "Ürün Önerisi",
                        "target_segment": "all",
                        "message": f"""
🧴 **Size Özel Ürün Önerileri**

Saç tipinize uygun profesyonel ürünler:

{{product_recommendations}}

🛒 Online sipariş: {website}
💡 Ürün danışmanlığı için bize yazın!
                        """,
                        "active": True,
                        "trigger_days": 14,
                        "max_sends": 3
                    }
                ]
            }
            
            with open(self.campaigns_file, 'w', encoding='utf-8') as f:
                json.dump(default_campaigns, f, ensure_ascii=False, indent=2)
    
    def load_shop_info(self):
        """Load shop information"""
        try:
            with open(self.shop_info_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.shop_info = data.get('shop_info', {})
        except FileNotFoundError:
            logger.error("shop_info.json dosyası bulunamadı!")
            self.shop_info = {}

    async def check_and_send_campaigns(self):
        """Check and send campaigns based on customer segments"""
        try:
            from customer_manager import CustomerManager
            from reminder_system import ReminderSystem
            
            customer_manager = CustomerManager()
            reminder_system = ReminderSystem()
            
            # Load campaigns
            with open(self.campaigns_file, 'r', encoding='utf-8') as f:
                campaigns_data = json.load(f)
            
            campaigns = campaigns_data.get("campaigns", [])
            
            for campaign in campaigns:
                if not campaign.get("active", False):
                    continue
                
                target_segment = campaign.get("target_segment", "")
                trigger_days = campaign.get("trigger_days", 30)
                max_sends = campaign.get("max_sends", 1)
                
                # Get customers for this segment
                if target_segment == "all":
                    # Get all customers
                    customers = []
                    for segment in ["yeni_musteri", "sadik_musteri", "kayip_musteri", "vip_musteri"]:
                        customers.extend(await customer_manager.get_all_customers_for_segment(segment))
                else:
                    customers = await customer_manager.get_all_customers_for_segment(target_segment)
                
                # Filter customers based on campaign criteria
                eligible_customers = []
                for customer in customers:
                    if await self.is_customer_eligible_for_campaign(customer, campaign):
                        eligible_customers.append(customer)
                
                # Send campaigns
                if eligible_customers:
                    await self.send_campaign_to_customers(campaign, eligible_customers, reminder_system)
            
        except Exception as e:
            logger.error(f"Error checking campaigns: {e}")
    
    async def is_customer_eligible_for_campaign(self, customer: Dict, campaign: Dict) -> bool:
        """Check if customer is eligible for a campaign"""
        try:
            user_id = customer.get("user_id")
            campaign_id = campaign.get("id")
            trigger_days = campaign.get("trigger_days", 30)
            max_sends = campaign.get("max_sends", 1)
            
            # Check campaign history
            campaign_history = customer.get("campaign_history", {})
            campaign_sends = campaign_history.get(campaign_id, [])
            
            # Check max sends limit
            if len(campaign_sends) >= max_sends:
                return False
            
            # Check time since last send
            if campaign_sends:
                last_send = datetime.fromisoformat(campaign_sends[-1])
                if (datetime.now() - last_send).days < trigger_days:
                    return False
            
            # Check segment-specific criteria
            target_segment = campaign.get("target_segment", "")
            
            if target_segment == "yeni_musteri":
                visit_count = customer.get("loyalty", {}).get("visit_count", 0)
                return visit_count <= 1
            
            elif target_segment == "kayip_musteri":
                last_visit = customer.get("loyalty", {}).get("last_visit")
                if last_visit:
                    last_visit_date = datetime.fromisoformat(last_visit)
                    days_since_visit = (datetime.now() - last_visit_date).days
                    return days_since_visit >= trigger_days
                return False
            
            elif target_segment == "sadik_musteri":
                visit_count = customer.get("loyalty", {}).get("visit_count", 0)
                last_visit = customer.get("loyalty", {}).get("last_visit")
                if last_visit:
                    last_visit_date = datetime.fromisoformat(last_visit)
                    days_since_visit = (datetime.now() - last_visit_date).days
                    return visit_count >= 5 and days_since_visit <= 30
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking campaign eligibility: {e}")
            return False
    
    async def send_campaign_to_customers(self, campaign: Dict, customers: List[Dict], reminder_system):
        """Send campaign messages to eligible customers"""
        try:
            campaign_id = campaign.get("id")
            message_template = campaign.get("message", "")
            
            user_ids = []
            
            for customer in customers:
                user_id = customer.get("user_id")
                
                # Personalize message
                personalized_message = await self.personalize_campaign_message(
                    message_template, customer
                )
                
                user_ids.append(user_id)
                
                # Update campaign history
                await self.update_campaign_history(user_id, campaign_id)
            
            # Send messages
            if user_ids:
                success, failed = await reminder_system.send_promotional_message(
                    user_ids, personalized_message
                )
                
                logger.info(f"Campaign {campaign_id} sent to {success} customers, {failed} failed")
            
        except Exception as e:
            logger.error(f"Error sending campaign: {e}")
    
    async def personalize_campaign_message(self, message_template: str, customer: Dict, shop_data: Dict = None) -> str:
        """Personalize campaign message for customer"""
        try:
            # Replace placeholders
            message = message_template
            
            # Use shop_info instead of shop_data parameter
            message = message.replace("{appointment_link}", self.shop_info.get("appointment_link", ""))
            message = message.replace("{phone}", self.shop_info.get("phone", ""))
            message = message.replace("{website}", self.shop_info.get("website", ""))
            
            # Customer name
            customer_name = customer.get("user_name", "Değerli Müşterimiz")
            message = message.replace("{customer_name}", customer_name)
            
            # Product recommendations based on customer insights
            if "{product_recommendations}" in message:
                product_recs = await self.get_customer_product_recommendations(customer)
                message = message.replace("{product_recommendations}", product_recs)
            
            return message
            
        except Exception as e:
            logger.error(f"Error personalizing message: {e}")
            return message_template
    
    async def get_customer_product_recommendations(self, customer: Dict) -> str:
        """Get product recommendations for customer based on their profile"""
        try:
            from product_manager import ProductManager
            
            product_manager = ProductManager()
            insights = customer.get("insights", {})
            
            hair_type = insights.get("hair_type")
            skin_type = insights.get("skin_type")
            product_interests = insights.get("product_interests", [])
            
            # Get recommendations
            recommendations = product_manager.get_product_recommendations(
                hair_type=hair_type,
                skin_type=skin_type
            )
            
            if not recommendations:
                return "• Profesyonel saç bakım ürünleri\n• Doğal sakal yağları\n• Premium şekillendirme ürünleri"
            
            # Format recommendations
            rec_text = ""
            for i, product in enumerate(recommendations[:3]):  # Max 3 products
                name = product.get("name", "")
                price = product.get("price", 0)
                rec_text += f"• {name} - {price} TL\n"
            
            return rec_text
            
        except Exception as e:
            logger.error(f"Error getting product recommendations: {e}")
            return "• Profesyonel bakım ürünleri mevcut"
    
    async def update_campaign_history(self, user_id: int, campaign_id: str):
        """Update customer's campaign history"""
        try:
            customer_file = os.path.join("customer-chat", f"{user_id}.json")
            
            if not os.path.exists(customer_file):
                return
            
            with open(customer_file, 'r', encoding='utf-8') as f:
                customer_data = json.load(f)
            
            # Initialize campaign history if not exists
            if "campaign_history" not in customer_data:
                customer_data["campaign_history"] = {}
            
            if campaign_id not in customer_data["campaign_history"]:
                customer_data["campaign_history"][campaign_id] = []
            
            # Add current timestamp
            customer_data["campaign_history"][campaign_id].append(datetime.now().isoformat())
            
            with open(customer_file, 'w', encoding='utf-8') as f:
                json.dump(customer_data, f, ensure_ascii=False, indent=2)
            
        except Exception as e:
            logger.error(f"Error updating campaign history: {e}")
    
    def get_campaign_stats(self) -> Dict:
        """Get campaign statistics"""
        try:
            # Count customers in each segment
            from customer_manager import CustomerManager
            
            stats = {
                "total_campaigns": 0,
                "active_campaigns": 0,
                "customer_segments": {}
            }
            
            if os.path.exists(self.campaigns_file):
                with open(self.campaigns_file, 'r', encoding='utf-8') as f:
                    campaigns_data = json.load(f)
                
                campaigns = campaigns_data.get("campaigns", [])
                stats["total_campaigns"] = len(campaigns)
                stats["active_campaigns"] = len([c for c in campaigns if c.get("active", False)])
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting campaign stats: {e}")
            return {}
    
    async def create_custom_campaign(self, name: str, target_segment: str, message: str, 
                                   trigger_days: int = 30, max_sends: int = 1) -> bool:
        """Create a custom campaign"""
        try:
            # Load existing campaigns
            with open(self.campaigns_file, 'r', encoding='utf-8') as f:
                campaigns_data = json.load(f)
            
            # Create new campaign
            campaign_id = f"custom_{int(datetime.now().timestamp())}"
            new_campaign = {
                "id": campaign_id,
                "name": name,
                "target_segment": target_segment,
                "message": message,
                "active": True,
                "trigger_days": trigger_days,
                "max_sends": max_sends,
                "created_at": datetime.now().isoformat()
            }
            
            campaigns_data["campaigns"].append(new_campaign)
            
            # Save campaigns
            with open(self.campaigns_file, 'w', encoding='utf-8') as f:
                json.dump(campaigns_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Custom campaign {campaign_id} created")
            return True
            
        except Exception as e:
            logger.error(f"Error creating custom campaign: {e}")
            return False