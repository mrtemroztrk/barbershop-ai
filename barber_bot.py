import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import schedule
import time
from threading import Thread

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from dotenv import load_dotenv
import google.generativeai as genai

from customer_manager import CustomerManager
from product_manager import ProductManager
from loyalty_manager import LoyaltyManager
from reminder_system import ReminderSystem
from campaign_manager import CampaignManager

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('logs/bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BarberBot:
    def __init__(self):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.google_api_key = os.getenv('GOOGLE_API_KEY')
        
        if not self.bot_token or not self.google_api_key:
            raise ValueError("Bot token veya Google API key eksik!")
        
        # Configure Gemini AI
        genai.configure(api_key=self.google_api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash-lite-preview-09-2025')  # Stable model adı
        
        # Initialize managers
        self.customer_manager = CustomerManager()
        self.product_manager = ProductManager()
        self.loyalty_manager = LoyaltyManager()
        self.reminder_system = ReminderSystem()
        self.campaign_manager = CampaignManager()
        
        # Load shop data
        self.load_shop_data()
        
        # Start reminder system
        self.start_reminder_system()
    
    def load_shop_data(self):
        """Load shop services and information"""
        try:
            # Load services
            with open('data/services.json', 'r', encoding='utf-8') as f:
                self.services_data = json.load(f)
            
            # Load shop info
            with open('data/shop_info.json', 'r', encoding='utf-8') as f:
                self.shop_info = json.load(f)
                
        except FileNotFoundError as e:
            logger.error(f"Dosya bulunamadı: {e}")
            self.services_data = {}
            self.shop_info = {}
    
    def start_reminder_system(self):
        """Start the reminder system in a separate thread"""
        def run_schedule():
            while True:
                schedule.run_pending()
                time.sleep(60)
        
        schedule.every().hour.do(self.reminder_system.check_upcoming_appointments)
        schedule.every().day.at("09:00").do(self.campaign_manager.check_and_send_campaigns)
        reminder_thread = Thread(target=run_schedule, daemon=True)
        reminder_thread.start()
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        user_name = update.effective_user.first_name or "Değerli Müşteri"
        
        # Register customer
        await self.customer_manager.register_customer(user_id, user_name)
        
        shop_name = self.shop_info.get('shop_info', {}).get('name', 'Berber Salonu')
        
        welcome_message = f"""
🏪 **{shop_name}**'na hoş geldiniz, {user_name}!

👋 Ben sizin kişisel berber asistanınızım. Size şunlarda yardımcı olabilirim:

📅 **Randevu Alma** - Randevu almak için hemen yönlendirebilirim
💰 **Fiyat Bilgileri** - Tüm hizmetlerimizin fiyatlarını öğrenebilirsiniz
🕒 **Çalışma Saatleri** - Ne zaman açık olduğumuzu öğrenebilirsiniz
📍 **Adres Bilgisi** - Bizi nasıl bulacağınızı öğrenebilirsiniz
🎁 **Ürün Önerileri** - Saç/cilt tipinize uygun ürünleri önerebilirim
⭐ **Sadakat Puanları** - VIP Club puanlarınızı görebilirsiniz

Nasıl yardımcı olabilirim? 😊
        """
        
        keyboard = [
            [InlineKeyboardButton("📅 Randevu Al", callback_data="appointment")],
            [InlineKeyboardButton("💰 Fiyatlar", callback_data="prices"), 
             InlineKeyboardButton("🕒 Çalışma Saatleri", callback_data="hours")],
            [InlineKeyboardButton("🎁 Ürün Önerileri", callback_data="products"), 
             InlineKeyboardButton("⭐ Sadakat Puanlarım", callback_data="loyalty")],
            [InlineKeyboardButton("📍 Adres & İletişim", callback_data="contact")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        
        if query.data == "appointment":
            await self.send_appointment_info(query)
        elif query.data == "prices":
            await self.send_price_info(query)
        elif query.data == "hours":
            await self.send_hours_info(query)
        elif query.data == "products":
            await self.send_product_categories(query)
        elif query.data == "loyalty":
            await self.send_loyalty_info(query, user_id)
        elif query.data == "contact":
            await self.send_contact_info(query)
        elif query.data.startswith("cat_"):
            category = query.data.replace("cat_", "")
            await self.send_products_by_category(query, category)
    
    async def send_appointment_info(self, query):
        """Send appointment booking information"""
        shop_info = self.shop_info.get('shop_info', {})
        appointment_link = shop_info.get('appointment_link', 'https://berber-salonu.com/randevu')
        
        message = f"""
📅 **Randevu Alma**

Randevunuzu kolayca online olarak alabilirsiniz!

🔗 **Randevu Linki:** {appointment_link}

💡 **İpucu:** Randevunuzdan 2 saat önce size hatırlatma mesajı göndereceğim!

Başka bir konuda yardım istiyorsanız bana yazabilirsiniz 😊
        """
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_price_info(self, query):
        """Send service prices"""
        services = self.services_data.get('services', {})
        
        message = "💰 **Hizmet Fiyatlarımız**\n\n"
        
        for service_key, service_info in services.items():
            name = service_info.get('name', service_key)
            price = service_info.get('price', 0)
            duration = service_info.get('duration', 0)
            description = service_info.get('description', '')
            
            message += f"✂️ **{name}**\n"
            message += f"💵 Fiyat: {price} TL\n"
            message += f"⏱️ Süre: {duration} dakika\n"
            message += f"📝 {description}\n\n"
        
        message += "📅 Randevu almak için /start komutunu kullanabilirsiniz!"
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_hours_info(self, query):
        """Send working hours"""
        shop_info = self.shop_info.get('shop_info', {})
        hours = shop_info.get('working_hours', {})
        
        message = "🕒 **Çalışma Saatlerimiz**\n\n"
        
        days_turkish = {
            'pazartesi': 'Pazartesi',
            'salı': 'Salı', 
            'çarşamba': 'Çarşamba',
            'perşembe': 'Perşembe',
            'cuma': 'Cuma',
            'cumartesi': 'Cumartesi',
            'pazar': 'Pazar'
        }
        
        for day_key, hours_info in hours.items():
            day_name = days_turkish.get(day_key, day_key.capitalize())
            message += f"📅 **{day_name}:** {hours_info}\n"
        
        message += f"\n📞 İletişim: {shop_info.get('phone', '')}"
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_product_categories(self, query):
        """Send product categories"""
        keyboard = [
            [InlineKeyboardButton("🧴 Saç Bakım", callback_data="cat_saç_bakım")],
            [InlineKeyboardButton("🧔 Sakal Bakım", callback_data="cat_sakal_bakım")],
            [InlineKeyboardButton("💇 Şekillendirme", callback_data="cat_şekillendirme")],
            [InlineKeyboardButton("🧴 Cilt Bakım", callback_data="cat_cilt_bakım")],
            [InlineKeyboardButton("🪒 Tıraş Bakım", callback_data="cat_tıraş_bakım")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        message = "🎁 **Ürün Kategorilerimiz**\n\nHangi kategoriyi incelemek istersiniz?"
        
        await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def send_category_products(self, query, category: str):
        """Send products from a specific category"""
        products = self.product_manager.get_products_by_category(category)
        
        if not products:
            message = f"🎁 **{self.product_manager.get_category_display_name(category)}**\n\nBu kategoride henüz ürün bulunmuyor."
        else:
            message = self.product_manager.format_product_message(
                products, 
                self.product_manager.get_category_display_name(category)
            )
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_products_by_category(self, query, category):
        """Send products by category"""
        products = self.product_manager.get_products_by_category(category)
        
        if not products:
            message = f"Bu kategoride henüz ürün bulunmuyor: {category}"
        else:
            message = self.product_manager.format_product_message(
                products, 
                self.product_manager.get_category_display_name(category)
            )
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_loyalty_info(self, query, user_id):
        """Send loyalty program information"""
        loyalty_info = await self.loyalty_manager.get_customer_loyalty_info(user_id)
        
        message = f"""
⭐ **Berber VIP Club**

🎯 **Mevcut Puanlarınız:** {loyalty_info.get('points', 0)} puan
💰 **Toplam Harcamanız:** {loyalty_info.get('total_spent', 0)} TL
🏆 **Ziyaret Sayısı:** {loyalty_info.get('visit_count', 0)}

🎁 **Kullanabileceğiniz Ödüller:**
"""
        
        available_rewards = await self.loyalty_manager.get_available_rewards(user_id)
        
        if available_rewards:
            for reward in available_rewards:
                message += f"• {reward['name']} ({reward['required_points']} puan)\n"
        else:
            message += "Henüz kullanabileceğiniz ödül bulunmuyor.\n"
        
        message += "\n💡 Her hizmet aldığınızda puan kazanırsınız!"
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def send_contact_info(self, query):
        """Send contact information"""
        shop_info = self.shop_info.get('shop_info', {})
        
        message = f"""
📍 **İletişim Bilgileri**

🏪 **{shop_info.get('name', 'Berber Salonu')}**

📍 **Adres:** {shop_info.get('address', 'Adres bilgisi bulunamadı')}

📞 **Telefon:** {shop_info.get('phone', 'Telefon bilgisi bulunamadı')}

🌐 **Website:** {shop_info.get('website', '')}

🔗 **Randevu:** {shop_info.get('appointment_link', '')}

📱 **WhatsApp:** {shop_info.get('social_media', {}).get('whatsapp', '')}

🗺️ Google Maps'ten bizi kolayca bulabilirsiniz!
        """
        
        await query.edit_message_text(message, parse_mode='Markdown')
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages with AI assistance"""
        user_id = update.effective_user.id
        user_message = update.message.text
        
        # Save customer chat
        await self.customer_manager.save_chat_message(user_id, user_message, "user")
        
        # Get AI response
        ai_response = await self.get_ai_response(user_id, user_message)
        
        # Save bot response
        await self.customer_manager.save_chat_message(user_id, ai_response, "bot")
        
        # Clean response and send - Markdown parse hatalarını önlemek için
        try:
            await update.message.reply_text(ai_response, parse_mode='Markdown')
        except Exception as e:
            # Markdown hatası varsa düz metin olarak gönder
            logger.warning(f"Markdown parse error, sending as plain text: {e}")
            # Markdown karakterlerini temizle
            clean_response = ai_response.replace('*', '').replace('_', '').replace('`', '')
            await update.message.reply_text(clean_response)
        
        # Update customer insights
        await self.customer_manager.update_customer_insights(user_id, user_message, ai_response)
    
    async def get_ai_response(self, user_id: int, message: str) -> str:
        """Get AI response using Gemini"""
        try:
            # Get customer context
            customer_context = await self.customer_manager.get_customer_context(user_id)
            
            # Prepare system prompt
            system_prompt = self.create_system_prompt(customer_context)
            
            # Create full prompt
            full_prompt = f"{system_prompt}\n\nMüşteri mesajı: {message}"
            
            # Get AI response
            response = self.model.generate_content(full_prompt)
            
            return response.text
            
        except Exception as e:
            logger.error(f"AI response error: {e}")
            return "Üzgünüm, şu anda teknik bir sorun yaşıyorum. Lütfen biraz sonra tekrar deneyin."
    
    def create_system_prompt(self, customer_context: Dict) -> str:
        """Create system prompt for AI"""
        shop_info = self.shop_info.get('shop_info', {})
        
        # Get products data for AI knowledge
        products_info = ""
        try:
            products = self.product_manager.products_data.get('products', [])
            for product in products:
                products_info += f"- {product.get('name', '')}: {product.get('price', 0)} TL - {product.get('description', '')}\n"
        except:
            products_info = "Ürün bilgileri yüklenemedi"
        
        return f"""
Sen berber dükkanının müşteri danışmanısın. Müşterilere doğrudan ve samimi şekilde cevap ver.

=== DÜKKAN BİLGİLERİ ===
Dükkan: {shop_info.get('name', 'Berber Salonu')}
Adres: {shop_info.get('address', '')}
Telefon: {shop_info.get('phone', '')}
Randevu: {shop_info.get('appointment_link', '')}

=== HİZMET FİYATLARI ===
• Saç kesimi: 80 TL (30 dakika)
• Sakal kesimi: 40 TL (20 dakika)  
• Saç + Sakal: 100 TL (45 dakika)
• Saç yıkama: 25 TL (15 dakika)
• Cilt bakımı: 150 TL (60 dakika)
• Gelin damat paketi: 250 TL (90 dakika)

=== ÜRÜN KATALOĞU ===
{products_info}

=== ÇALIŞMA SAATLERİ ===
Pazartesi-Cuma: 09:00-19:00
Cumartesi: 09:00-18:00
Pazar: Kapalı

=== KONUŞMA KURALLARI ===
1. "Selam", "Merhaba", "Hoş geldiniz" gibi başlangıçlar yapabilirsin ama bunu her mesajda yapma. Kullanıcı ile ilk mesajında yap.
2. Müşterinin ismini KULLANMA
3. Doğrudan sorusuna cevap ver
4. Net ol
5. Bilgi tabanındaki verileri kullan
6. Ürün sorularında yukarıdaki katalogdan bilgi ver

=== CEVAP ÖRNEKLERİ ===
Soru: "Saç kesimi kaç para?"
Cevap: "Saç kesimi 80 TL. Randevu almak ister misiniz?"

Soru: "Hangi şampuanlarınız var?"
Cevap: "Organik erkek şampuanı 85 TL, nemlendirici saç kremi 65 TL var. Yağlı saça organik şampuan öneririm."

Soru: "Nerede bulabilirim sizi?"
Cevap: "Ataşehir İçerenköy Mahallesi'ndeyiz. Acıbadem Üniversitesine çok yakınız. Telefon: {shop_info.get('phone', '')}"

=== ÖNEMLİ ===
Müşterinin sorusuna net cevap ver.
"""
    
    def run(self):
        """Run the bot"""
        try:
            # Create application
            app = Application.builder().token(self.bot_token).build()
            
            # Add handlers
            app.add_handler(CommandHandler("start", self.start_command))
            app.add_handler(CallbackQueryHandler(self.handle_callback))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            
            # Start bot
            logger.info("Bot başlatılıyor...")
            app.run_polling()
            
        except Exception as e:
            logger.error(f"Bot başlatma hatası: {e}")

if __name__ == "__main__":
    bot = BarberBot()
    bot.run()