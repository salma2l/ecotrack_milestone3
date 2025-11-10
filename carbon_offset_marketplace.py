# EcoTrack Carbon Offset Marketplace
# Marketplace for purchasing carbon offsets and eco-friendly products

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from enum import Enum
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from database_models import Base, OffsetProject, EcoProduct, OffsetPurchase, ProductPurchase

# Models are now imported from database_models.py

class CarbonOffsetMarketplace:
    """Carbon offset marketplace and eco-products system"""

    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, connect_args={"check_same_thread": False})
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

        # Initialize sample data
        self._initialize_sample_projects()
        self._initialize_sample_products()

    def get_session(self) -> Session:
        return self.SessionLocal()

    def _initialize_sample_projects(self):
        """Initialize sample offset projects"""
        db = self.get_session()
        try:
            if db.query(OffsetProject).count() > 0:
                return

            sample_projects = [
                {
                    "name": "Saudi Arabia Desert Reforestation",
                    "description": "Large-scale tree planting project in the Saudi desert regions, focusing on native species that can thrive in arid conditions and provide long-term carbon sequestration.",
                    "project_type": "reforestation",
                    "location": "Northern Saudi Arabia",
                    "price_per_ton": 85.0,  # SAR
                    "tons_available": 10000.0,
                    "certification": "VCS",
                    "image_url": "/images/projects/desert_reforestation.jpg"
                },
                {
                    "name": "NEOM Solar Carbon Capture",
                    "description": "Revolutionary solar-powered direct air capture facility in NEOM, removing CO2 directly from the atmosphere using renewable energy.",
                    "project_type": "carbon_capture",
                    "location": "NEOM, Saudi Arabia",
                    "price_per_ton": 120.0,
                    "tons_available": 5000.0,
                    "certification": "Gold_Standard",
                    "image_url": "/images/projects/neom_solar.jpg"
                },
                {
                    "name": "Red Sea Wind Farm Expansion",
                    "description": "Expansion of renewable energy capacity along the Red Sea coast, replacing fossil fuel power generation with clean wind energy.",
                    "project_type": "renewable_energy",
                    "location": "Red Sea Coast, Saudi Arabia",
                    "price_per_ton": 75.0,
                    "tons_available": 15000.0,
                    "certification": "CDM",
                    "image_url": "/images/projects/red_sea_wind.jpg"
                },
                {
                    "name": "Mangrove Restoration - Arabian Gulf",
                    "description": "Restoration of mangrove ecosystems along the Arabian Gulf coastline, providing both carbon sequestration and marine biodiversity benefits.",
                    "project_type": "reforestation",
                    "location": "Eastern Province, Saudi Arabia",
                    "price_per_ton": 95.0,
                    "tons_available": 8000.0,
                    "certification": "VCS",
                    "image_url": "/images/projects/mangrove_restoration.jpg"
                },
                {
                    "name": "Riyadh Urban Forest Initiative",
                    "description": "Urban reforestation project creating green belts around Riyadh, improving air quality and providing carbon sequestration in urban areas.",
                    "project_type": "reforestation",
                    "location": "Riyadh, Saudi Arabia",
                    "price_per_ton": 110.0,
                    "tons_available": 6000.0,
                    "certification": "Gold_Standard",
                    "image_url": "/images/projects/riyadh_urban_forest.jpg"
                }
            ]

            for project_data in sample_projects:
                project = OffsetProject(**project_data)
                db.add(project)

            db.commit()

        finally:
            db.close()

    def _initialize_sample_products(self):
        """Initialize sample eco-friendly products"""
        db = self.get_session()
        try:
            if db.query(EcoProduct).count() > 0:
                return

            sample_products = [
                {
                    "name": "Smart Tire Pressure Monitor",
                    "description": "Bluetooth-enabled tire pressure monitoring system that helps maintain optimal pressure, improving fuel efficiency by up to 10%.",
                    "category": "vehicle_accessory",
                    "price_sar": 299.0,
                    "carbon_reduction_potential": 180.0,  # kg CO2 per year
                    "image_url": "/images/products/tire_monitor.jpg",
                    "rating": 4.5,
                    "reviews_count": 127
                },
                {
                    "name": "Eco-Driving Dashboard Camera",
                    "description": "AI-powered dashboard camera that provides real-time eco-driving feedback and helps optimize your driving patterns for lower emissions.",
                    "category": "vehicle_accessory",
                    "price_sar": 599.0,
                    "carbon_reduction_potential": 350.0,
                    "image_url": "/images/products/eco_dashcam.jpg",
                    "rating": 4.7,
                    "reviews_count": 89
                },
                {
                    "name": "Solar Car Charger Kit",
                    "description": "Portable solar panel kit for electric vehicles, allowing you to charge using clean renewable energy while parked.",
                    "category": "vehicle_accessory",
                    "price_sar": 1299.0,
                    "carbon_reduction_potential": 500.0,
                    "image_url": "/images/products/solar_charger.jpg",
                    "rating": 4.3,
                    "reviews_count": 56
                },
                {
                    "name": "Smart Home Energy Monitor",
                    "description": "Complete home energy monitoring system that helps reduce overall household energy consumption and carbon footprint.",
                    "category": "home",
                    "price_sar": 799.0,
                    "carbon_reduction_potential": 420.0,
                    "image_url": "/images/products/energy_monitor.jpg",
                    "rating": 4.6,
                    "reviews_count": 203
                },
                {
                    "name": "Reusable Travel Kit",
                    "description": "Eco-friendly travel essentials including bamboo utensils, collapsible water bottle, and organic cotton bags.",
                    "category": "travel",
                    "price_sar": 149.0,
                    "carbon_reduction_potential": 45.0,
                    "image_url": "/images/products/travel_kit.jpg",
                    "rating": 4.4,
                    "reviews_count": 312
                },
                {
                    "name": "Car Air Purifier - Eco Edition",
                    "description": "HEPA air purifier for vehicles using minimal power, improving air quality while reducing the need for air conditioning.",
                    "category": "vehicle_accessory",
                    "price_sar": 399.0,
                    "carbon_reduction_potential": 95.0,
                    "image_url": "/images/products/car_purifier.jpg",
                    "rating": 4.2,
                    "reviews_count": 78
                }
            ]

            for product_data in sample_products:
                product = EcoProduct(**product_data)
                db.add(product)

            db.commit()

        finally:
            db.close()

    async def get_offset_projects(self, project_type: str = None, limit: int = 50) -> List[Dict]:
        """Get available carbon offset projects"""
        db = self.get_session()
        try:
            query = db.query(OffsetProject).filter(OffsetProject.is_active == True)

            if project_type:
                query = query.filter(OffsetProject.project_type == project_type)

            projects = query.limit(limit).all()

            result = []
            for project in projects:
                tons_remaining = project.tons_available - project.tons_sold
                completion_percentage = (project.tons_sold / project.tons_available) * 100

                result.append({
                    "id": project.id,
                    "name": project.name,
                    "description": project.description,
                    "project_type": project.project_type,
                    "location": project.location,
                    "price_per_ton": project.price_per_ton,
                    "tons_available": project.tons_available,
                    "tons_sold": project.tons_sold,
                    "tons_remaining": tons_remaining,
                    "completion_percentage": round(completion_percentage, 1),
                    "certification": project.certification,
                    "image_url": project.image_url,
                    "project_url": project.project_url,
                    "created_at": project.created_at.isoformat()
                })

            return result

        finally:
            db.close()

    async def get_eco_products(self, category: str = None, limit: int = 50) -> List[Dict]:
        """Get available eco-friendly products"""
        db = self.get_session()
        try:
            query = db.query(EcoProduct).filter(EcoProduct.is_available == True)

            if category:
                query = query.filter(EcoProduct.category == category)

            products = query.order_by(EcoProduct.rating.desc()).limit(limit).all()

            result = []
            for product in products:
                result.append({
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "category": product.category,
                    "price_sar": product.price_sar,
                    "carbon_reduction_potential": product.carbon_reduction_potential,
                    "image_url": product.image_url,
                    "product_url": product.product_url,
                    "rating": product.rating,
                    "reviews_count": product.reviews_count,
                    "created_at": product.created_at.isoformat()
                })

            return result

        finally:
            db.close()

    async def calculate_offset_recommendation(self, user_id: int, monthly_co2: float) -> Dict:
        """Calculate recommended carbon offset purchases for user"""
        try:
            # Calculate different offset scenarios
            scenarios = {
                "monthly": {
                    "description": "Offset this month's emissions",
                    "tons": monthly_co2 / 1000,  # Convert kg to tons
                    "period": "Monthly"
                },
                "annual": {
                    "description": "Offset entire year's projected emissions",
                    "tons": (monthly_co2 * 12) / 1000,
                    "period": "Annual"
                },
                "carbon_neutral": {
                    "description": "Achieve full carbon neutrality plus 20% extra",
                    "tons": ((monthly_co2 * 12) / 1000) * 1.2,
                    "period": "Carbon Neutral+"
                }
            }

            # Get top 3 recommended projects
            projects = await self.get_offset_projects(limit=3)

            recommendations = []
            for scenario_key, scenario in scenarios.items():
                scenario_recommendations = []

                for project in projects:
                    if project["tons_remaining"] >= scenario["tons"]:
                        cost = scenario["tons"] * project["price_per_ton"]
                        scenario_recommendations.append({
                            "project_id": project["id"],
                            "project_name": project["name"],
                            "project_type": project["project_type"],
                            "tons_to_purchase": round(scenario["tons"], 3),
                            "cost_sar": round(cost, 2),
                            "certification": project["certification"],
                            "location": project["location"]
                        })

                recommendations.append({
                    "scenario": scenario_key,
                    "description": scenario["description"],
                    "total_tons": round(scenario["tons"], 3),
                    "period": scenario["period"],
                    "options": scenario_recommendations
                })

            return {
                "user_id": user_id,
                "monthly_co2_kg": monthly_co2,
                "recommendations": recommendations,
                "generated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                "error": str(e),
                "recommendations": []
            }

    async def purchase_carbon_offset(self, user_id: int, project_id: int, tons: float) -> Dict:
        """Purchase carbon offset (simulation - would integrate with payment system)"""
        db = self.get_session()
        try:
            # Get project
            project = db.query(OffsetProject).filter(OffsetProject.id == project_id).first()
            if not project:
                return {"success": False, "error": "Project not found"}

            # Check availability
            tons_remaining = project.tons_available - project.tons_sold
            if tons > tons_remaining:
                return {"success": False, "error": "Insufficient tons available"}

            # Calculate cost
            total_cost = tons * project.price_per_ton

            # Create purchase record
            import uuid
            transaction_id = str(uuid.uuid4())

            purchase = OffsetPurchase(
                user_id=user_id,
                project_id=project_id,
                tons_purchased=tons,
                price_paid_sar=total_cost,
                transaction_id=transaction_id,
                status="completed",
                certificate_url=f"/certificates/{transaction_id}.pdf"
            )
            db.add(purchase)

            # Update project sold tons
            project.tons_sold += tons

            db.commit()

            return {
                "success": True,
                "transaction_id": transaction_id,
                "tons_purchased": tons,
                "cost_sar": total_cost,
                "project_name": project.name,
                "certificate_url": purchase.certificate_url,
                "environmental_impact": {
                    "trees_planted_equivalent": round(tons * 40, 0),  # ~40 trees per ton
                    "cars_removed_equivalent": round(tons * 0.22, 1),  # ~4.5 tons per car per year
                    "renewable_energy_hours": round(tons * 1800, 0)  # kWh equivalent
                }
            }

        finally:
            db.close()

    async def purchase_eco_product(self, user_id: int, product_id: int, quantity: int = 1) -> Dict:
        """Purchase eco-friendly product (simulation)"""
        db = self.get_session()
        try:
            # Get product
            product = db.query(EcoProduct).filter(EcoProduct.id == product_id).first()
            if not product:
                return {"success": False, "error": "Product not found"}

            if not product.is_available:
                return {"success": False, "error": "Product not available"}

            # Calculate cost
            total_cost = product.price_sar * quantity

            # Create purchase record
            import uuid
            tracking_number = f"ECO{uuid.uuid4().hex[:8].upper()}"

            purchase = ProductPurchase(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity,
                price_paid_sar=total_cost,
                status="completed",
                tracking_number=tracking_number
            )
            db.add(purchase)

            db.commit()

            return {
                "success": True,
                "tracking_number": tracking_number,
                "product_name": product.name,
                "quantity": quantity,
                "cost_sar": total_cost,
                "annual_co2_reduction": (product.carbon_reduction_potential or 0) * quantity,
                "estimated_delivery": "3-5 business days",
                "environmental_impact": {
                    "annual_co2_reduction_kg": (product.carbon_reduction_potential or 0) * quantity,
                    "lifetime_savings": (product.carbon_reduction_potential or 0) * quantity * 5,  # 5 year lifespan
                }
            }

        finally:
            db.close()

    async def get_user_purchases(self, user_id: int, purchase_type: str = "all") -> Dict:
        """Get user's purchase history"""
        db = self.get_session()
        try:
            result = {"offset_purchases": [], "product_purchases": []}

            if purchase_type in ["all", "offsets"]:
                offset_purchases = db.query(OffsetPurchase).filter(
                    OffsetPurchase.user_id == user_id
                ).order_by(OffsetPurchase.purchase_date.desc()).all()

                for purchase in offset_purchases:
                    project = db.query(OffsetProject).filter(
                        OffsetProject.id == purchase.project_id
                    ).first()

                    result["offset_purchases"].append({
                        "id": purchase.id,
                        "project_name": project.name if project else "Unknown",
                        "project_type": project.project_type if project else "Unknown",
                        "tons_purchased": purchase.tons_purchased,
                        "price_paid_sar": purchase.price_paid_sar,
                        "purchase_date": purchase.purchase_date.isoformat(),
                        "transaction_id": purchase.transaction_id,
                        "certificate_url": purchase.certificate_url,
                        "status": purchase.status
                    })

            if purchase_type in ["all", "products"]:
                product_purchases = db.query(ProductPurchase).filter(
                    ProductPurchase.user_id == user_id
                ).order_by(ProductPurchase.purchase_date.desc()).all()

                for purchase in product_purchases:
                    product = db.query(EcoProduct).filter(
                        EcoProduct.id == purchase.product_id
                    ).first()

                    result["product_purchases"].append({
                        "id": purchase.id,
                        "product_name": product.name if product else "Unknown",
                        "category": product.category if product else "Unknown",
                        "quantity": purchase.quantity,
                        "price_paid_sar": purchase.price_paid_sar,
                        "purchase_date": purchase.purchase_date.isoformat(),
                        "tracking_number": purchase.tracking_number,
                        "status": purchase.status
                    })

            # Calculate totals
            total_offsets = sum(p["tons_purchased"] for p in result["offset_purchases"])
            total_offset_cost = sum(p["price_paid_sar"] for p in result["offset_purchases"])
            total_product_cost = sum(p["price_paid_sar"] for p in result["product_purchases"])

            result["summary"] = {
                "total_co2_offset_tons": round(total_offsets, 3),
                "total_spent_offsets_sar": round(total_offset_cost, 2),
                "total_spent_products_sar": round(total_product_cost, 2),
                "total_spent_sar": round(total_offset_cost + total_product_cost, 2),
                "offset_purchases_count": len(result["offset_purchases"]),
                "product_purchases_count": len(result["product_purchases"])
            }

            return result

        finally:
            db.close()

    async def get_marketplace_stats(self) -> Dict:
        """Get marketplace statistics"""
        db = self.get_session()
        try:
            # Project stats
            total_projects = db.query(OffsetProject).filter(OffsetProject.is_active == True).count()
            total_tons_available = db.query(OffsetProject).filter(
                OffsetProject.is_active == True
            ).all()

            available_tons = sum(p.tons_available - p.tons_sold for p in total_tons_available)
            sold_tons = sum(p.tons_sold for p in total_tons_available)

            # Product stats
            total_products = db.query(EcoProduct).filter(EcoProduct.is_available == True).count()

            # Purchase stats
            total_offset_purchases = db.query(OffsetPurchase).count()
            total_product_purchases = db.query(ProductPurchase).count()

            return {
                "projects": {
                    "total_active": total_projects,
                    "total_tons_available": round(available_tons, 2),
                    "total_tons_sold": round(sold_tons, 2),
                    "completion_percentage": round((sold_tons / (available_tons + sold_tons)) * 100, 1) if available_tons + sold_tons > 0 else 0
                },
                "products": {
                    "total_available": total_products
                },
                "purchases": {
                    "total_offset_purchases": total_offset_purchases,
                    "total_product_purchases": total_product_purchases,
                    "total_purchases": total_offset_purchases + total_product_purchases
                },
                "updated_at": datetime.utcnow().isoformat()
            }

        finally:
            db.close()