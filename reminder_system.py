import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from telegram import Bot

logger = logging.getLogger(__name__)

class ReminderSystem:
    def __init__(self):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.reminders_file = "data/reminders.json"
        self.shop_info_file = "data/shop_info.json"
        self.ensure_files()
        self.load_shop_info()
    
    def ensure_files(self):
        """Ensure reminder files exist"""
        if not os.path.exists(self.reminders_file):
            with open(self.reminders_file, 'w', encoding='utf-8') as f:
                json.dump({"reminders": []}, f, ensure_ascii=False, indent=2)
    
    def load_shop_info(self):
        """Load shop information"""
        try:
            with open(self.shop_info_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.shop_info = data.get('shop_info', {})
        except FileNotFoundError:
            logger.error("shop_info.json dosyası bulunamadı!")
            self.shop_info = {}

    async def schedule_appointment_reminder(self, user_id: int, appointment_datetime: str, 
                                          service_name: str, hours_before: int = 2):
        """Schedule a reminder for an appointment"""
        try:
            # Parse appointment datetime
            appointment_dt = datetime.fromisoformat(appointment_datetime)
            reminder_dt = appointment_dt - timedelta(hours=hours_before)
            
            # Don't schedule reminders for past appointments
            if reminder_dt <= datetime.now():
                return False
            
            reminder = {
                "id": f"{user_id}_{int(appointment_dt.timestamp())}",
                "user_id": user_id,
                "appointment_datetime": appointment_datetime,
                "reminder_datetime": reminder_dt.isoformat(),
                "service_name": service_name,
                "hours_before": hours_before,
                "sent": False,
                "created_at": datetime.now().isoformat()
            }
            
            # Load existing reminders
            with open(self.reminders_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Add new reminder
            data["reminders"].append(reminder)
            
            # Save reminders
            with open(self.reminders_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Reminder scheduled for user {user_id} at {reminder_dt}")
            return True
            
        except Exception as e:
            logger.error(f"Error scheduling reminder: {e}")
            return False
    
    async def check_upcoming_appointments(self):
        """Check and send upcoming appointment reminders"""
        try:
            if not os.path.exists(self.reminders_file):
                return
            
            with open(self.reminders_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            current_time = datetime.now()
            updated_reminders = []
            
            bot = Bot(token=self.bot_token)
            
            for reminder in data["reminders"]:
                if reminder["sent"]:
                    updated_reminders.append(reminder)
                    continue
                
                reminder_time = datetime.fromisoformat(reminder["reminder_datetime"])
                
                # If reminder time has passed, send the reminder
                if current_time >= reminder_time:
                    await self.send_reminder(bot, reminder)
                    reminder["sent"] = True
                    reminder["sent_at"] = current_time.isoformat()
                
                updated_reminders.append(reminder)
            
            # Save updated reminders
            data["reminders"] = updated_reminders
            with open(self.reminders_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
        except Exception as e:
            logger.error(f"Error checking reminders: {e}")
    
    async def send_reminder(self, bot: Bot, reminder: Dict):
        """Send a reminder message to the customer"""
        try:
            user_id = reminder["user_id"]
            service_name = reminder["service_name"]
            appointment_dt = datetime.fromisoformat(reminder["appointment_datetime"])
            hours_before = reminder["hours_before"]
            
            # Format appointment time
            appointment_time = appointment_dt.strftime("%d.%m.%Y saat %H:%M")
            
            message = f"""
🔔 **Randevu Hatırlatması**

⏰ {service_name} randevunuz {hours_before} saat sonra!

📅 **Tarih:** {appointment_time}
🏪 **Yer:** {self.shop_info.get('name', 'Berber Salonu')}
📍 **Adres:** {self.shop_info.get('address', 'Adres bilgisi')}

💡 **Hatırlatma:** Randevunuza 5-10 dakika erken gelmenizi öneririz.

❓ Randevunuzu iptal etmeniz gerekiyorsa lütfen bizi arayın:
📞 {self.shop_info.get('phone', '+90 555 123 45 67')}

Sizi görmek için sabırsızlanıyoruz! 😊
            """
            
            await bot.send_message(chat_id=user_id, text=message, parse_mode='Markdown')
            logger.info(f"Reminder sent to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error sending reminder to user {reminder['user_id']}: {e}")
    
    async def send_promotional_message(self, user_ids: List[int], message: str):
        """Send promotional messages to specific users"""
        try:
            bot = Bot(token=self.bot_token)
            
            successful_sends = 0
            failed_sends = 0
            
            for user_id in user_ids:
                try:
                    await bot.send_message(chat_id=user_id, text=message, parse_mode='Markdown')
                    successful_sends += 1
                    # Add small delay to avoid rate limits
                    await asyncio.sleep(0.1)
                except Exception as e:
                    logger.error(f"Failed to send promotional message to user {user_id}: {e}")
                    failed_sends += 1
            
            logger.info(f"Promotional message sent to {successful_sends} users, {failed_sends} failed")
            return successful_sends, failed_sends
            
        except Exception as e:
            logger.error(f"Error sending promotional messages: {e}")
            return 0, len(user_ids)
    
    async def send_loyalty_notification(self, user_id: int, points_earned: int, 
                                      total_points: int, tier_change: str = None):
        """Send loyalty points notification"""
        try:
            bot = Bot(token=self.bot_token)
            
            message = f"""
🎉 **Puan Kazandınız!**

✨ **Kazandığınız puan:** +{points_earned} puan
🎯 **Toplam puanınız:** {total_points} puan
            """
            
            if tier_change:
                message += f"\n🏆 **Tebrikler!** {tier_change} seviyesine terfi ettiniz!"
            
            message += "\n\n💡 Puanlarınızı ödüllerle değiştirebilirsiniz!"
            
            await bot.send_message(chat_id=user_id, text=message, parse_mode='Markdown')
            logger.info(f"Loyalty notification sent to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error sending loyalty notification to user {user_id}: {e}")
    
    async def cleanup_old_reminders(self, days_old: int = 30):
        """Clean up old sent reminders"""
        try:
            if not os.path.exists(self.reminders_file):
                return
            
            with open(self.reminders_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cutoff_date = datetime.now() - timedelta(days=days_old)
            
            # Keep only recent reminders
            filtered_reminders = []
            for reminder in data["reminders"]:
                created_at = datetime.fromisoformat(reminder["created_at"])
                if created_at >= cutoff_date:
                    filtered_reminders.append(reminder)
            
            data["reminders"] = filtered_reminders
            
            with open(self.reminders_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Cleaned up old reminders, kept {len(filtered_reminders)} reminders")
            
        except Exception as e:
            logger.error(f"Error cleaning up reminders: {e}")
    
    def get_pending_reminders(self) -> List[Dict]:
        """Get all pending reminders"""
        try:
            if not os.path.exists(self.reminders_file):
                return []
            
            with open(self.reminders_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return [r for r in data["reminders"] if not r["sent"]]
            
        except Exception as e:
            logger.error(f"Error getting pending reminders: {e}")
            return []