import json
import os
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ProductManager:
    def __init__(self):
        self.products_file = "data/products.json"
        self.products_data = self.load_products()
    
    def load_products(self) -> Dict:
        """Load products from JSON file"""
        try:
            with open(self.products_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("products.json dosyası bulunamadı!")
            return {"products": []}
    
    def get_products_by_category(self, category: str) -> List[Dict]:
        """Get products by category"""
        products = self.products_data.get("products", [])
        return [p for p in products if p.get("category") == category]
    
    def get_product_recommendations(self, hair_type: str = None, skin_type: str = None, 
                                 service_type: str = None) -> List[Dict]:
        """Get product recommendations based on customer profile"""
        products = self.products_data.get("products", [])
        recommendations = []
        
        for product in products:
            suitable = True
            
            # Check hair type compatibility
            if hair_type and hair_type != "all":
                product_hair_types = product.get("hair_type", ["all"])
                if "all" not in product_hair_types and hair_type not in product_hair_types:
                    suitable = False
            
            # Check skin type compatibility
            if skin_type and skin_type != "all":
                product_skin_types = product.get("skin_type", ["all"])
                if "all" not in product_skin_types and skin_type not in product_skin_types:
                    suitable = False
            
            # Check service compatibility
            if service_type:
                suitable_for = product.get("suitable_for", [])
                if service_type not in suitable_for and not any(
                    service_type in sf for sf in suitable_for
                ):
                    # Allow some flexible matching
                    if service_type == "saç_kesim" and any(
                        "styling" in sf or "saç" in sf for sf in suitable_for
                    ):
                        suitable = True
                    elif service_type == "sakal_kesim" and any(
                        "sakal" in sf for sf in suitable_for
                    ):
                        suitable = True
                    else:
                        suitable = False
            
            if suitable:
                recommendations.append(product)
        
        return recommendations
    
    def search_products(self, query: str) -> List[Dict]:
        """Search products by name or description"""
        products = self.products_data.get("products", [])
        query_lower = query.lower()
        
        results = []
        for product in products:
            if (query_lower in product.get("name", "").lower() or 
                query_lower in product.get("description", "").lower() or
                query_lower in product.get("category", "").lower()):
                results.append(product)
        
        return results
    
    def get_product_by_id(self, product_id: str) -> Optional[Dict]:
        """Get a specific product by ID"""
        products = self.products_data.get("products", [])
        for product in products:
            if product.get("id") == product_id:
                return product
        return None
    
    def format_product_message(self, products: List[Dict], title: str = "Ürün Önerileri") -> str:
        """Format products into a readable message"""
        if not products:
            return "Bu kriterlere uygun ürün bulunamadı."
        
        message = f"🎁 **{title}**\n\n"
        
        for product in products[:5]:  # Limit to 5 products to avoid long messages
            name = product.get("name", "")
            price = product.get("price", 0)
            description = product.get("description", "")
            stock = product.get("stock", 0)
            purchase_link = product.get("purchase_link", "")
            
            message += f"🛍️ **{name}**\n"
            message += f"💵 Fiyat: {price} TL\n"
            message += f"📝 {description}\n"
            
            if stock > 0:
                message += f"✅ Stokta mevcut ({stock} adet)\n"
            else:
                message += f"❌ Stokta yok\n"
            
            if purchase_link:
                message += f"🔗 [Satın Al]({purchase_link})\n"
            
            message += "\n"
        
        if len(products) > 5:
            message += f"... ve {len(products) - 5} ürün daha!\n"
        
        message += "💡 Ürün hakkında daha fazla bilgi için bana sorun!"
        
        return message
    
    def get_category_display_name(self, category: str) -> str:
        """Get display name for category"""
        category_names = {
            "saç_bakım": "Saç Bakım Ürünleri",
            "sakal_bakım": "Sakal Bakım Ürünleri", 
            "şekillendirme": "Saç Şekillendirme Ürünleri",
            "cilt_bakım": "Cilt Bakım Ürünleri",
            "tıraş_bakım": "Tıraş Bakım Ürünleri"
        }
        return category_names.get(category, category.title())
    
    def update_product_stock(self, product_id: str, new_stock: int):
        """Update product stock (for admin use)"""
        products = self.products_data.get("products", [])
        
        for product in products:
            if product.get("id") == product_id:
                product["stock"] = new_stock
                break
        
        # Save updated data
        with open(self.products_file, 'w', encoding='utf-8') as f:
            json.dump(self.products_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Product {product_id} stock updated to {new_stock}")
    
    def get_low_stock_products(self, threshold: int = 10) -> List[Dict]:
        """Get products with low stock for inventory management"""
        products = self.products_data.get("products", [])
        return [p for p in products if p.get("stock", 0) <= threshold]