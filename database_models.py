# Shared database models for EcoTrack
# This file contains all SQLAlchemy models to ensure proper relationships

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()

# User Management Models
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    vehicles = relationship("Vehicle", back_populates="owner")
    trips = relationship("Trip", back_populates="user")
    recommendations = relationship("Recommendation", back_populates="user")
    notifications = relationship("Notification", back_populates="user")
    notification_preferences = relationship("NotificationPreferences", back_populates="user", uselist=False)
    user_achievements = relationship("UserAchievement", back_populates="user")
    user_challenge_participations = relationship("UserChallengeParticipation", back_populates="user")
    offset_purchases = relationship("OffsetPurchase", back_populates="user")
    product_purchases = relationship("ProductPurchase", back_populates="user")

class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    make = Column(String, nullable=False)
    model = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    fuel_type = Column(String, nullable=False)  # gasoline, diesel, electric, hybrid
    engine_size = Column(Float, nullable=True)  # Liters
    fuel_efficiency = Column(Float, nullable=False)  # L/100km or kWh/100km
    co2_factor = Column(Float, nullable=False)  # g/km
    vehicle_class = Column(String, nullable=False)  # sedan, SUV, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="vehicles")
    trips = relationship("Trip", back_populates="vehicle")

class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    origin_name = Column(String, nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    destination_name = Column(String, nullable=False)
    distance_km = Column(Float, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    average_speed = Column(Float, nullable=False)
    traffic_factor = Column(Float, default=1.0)
    co2_emissions_kg = Column(Float, nullable=False)
    fuel_consumed = Column(Float, nullable=False)
    trip_date = Column(DateTime, default=datetime.utcnow)
    trip_purpose = Column(String, default="personal")  # work, personal, leisure

    # Relationships
    user = relationship("User", back_populates="trips")
    vehicle = relationship("Vehicle", back_populates="trips")

class EmissionFactor(Base):
    __tablename__ = "emission_factors"

    id = Column(Integer, primary_key=True, index=True)
    fuel_type = Column(String, nullable=False)
    co2_per_liter = Column(Float, nullable=False)  # kg CO2 per liter
    description = Column(String)

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    recommendation_text = Column(String, nullable=False)
    recommendation_type = Column(String, nullable=False)  # route, behavior, vehicle
    potential_co2_savings = Column(Float, nullable=True)
    confidence_score = Column(Float, default=0.8)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_read = Column(Boolean, default=False)

    # Relationships
    user = relationship("User", back_populates="recommendations")

# Notification System Models
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    body = Column(String, nullable=False)
    data = Column(String)  # JSON data
    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    scheduled_at = Column(DateTime)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    priority = Column(Integer, default=1)  # 1=low, 2=medium, 3=high
    action_url = Column(String)
    icon = Column(String)

    # Relationships
    user = relationship("User", back_populates="notifications")

class NotificationPreferences(Base):
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    eco_tips = Column(Boolean, default=True)
    trip_reminders = Column(Boolean, default=True)
    achievements = Column(Boolean, default=True)
    weekly_summary = Column(Boolean, default=True)
    route_suggestions = Column(Boolean, default=True)
    emission_alerts = Column(Boolean, default=True)
    social_updates = Column(Boolean, default=False)
    system_updates = Column(Boolean, default=True)
    quiet_hours_start = Column(Integer, default=22)  # 10 PM
    quiet_hours_end = Column(Integer, default=7)     # 7 AM
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notification_preferences")

# Social System Models
class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    icon = Column(String, nullable=False)
    category = Column(String, nullable=False)
    points = Column(Integer, default=10)
    difficulty = Column(String, default="easy")
    threshold_value = Column(Float)
    threshold_unit = Column(String)
    is_repeatable = Column(Boolean, default=False)
    criteria = Column(Text)  # JSON criteria
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user_achievements = relationship("UserAchievement", back_populates="achievement")

class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    achievement_id = Column(Integer, ForeignKey("achievements.id"))
    earned_at = Column(DateTime, default=datetime.utcnow)
    progress = Column(Float, default=0.0)
    is_completed = Column(Boolean, default=False)

    # Relationships
    user = relationship("User", back_populates="user_achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")

class Challenge(Base):
    __tablename__ = "challenges"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    target_metric = Column(String, nullable=False)
    target_value = Column(Float, nullable=False)
    points_reward = Column(Integer, default=50)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    is_global = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    participants_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user_participations = relationship("UserChallengeParticipation", back_populates="challenge")

class UserChallengeParticipation(Base):
    __tablename__ = "user_challenge_participations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    challenge_id = Column(Integer, ForeignKey("challenges.id"))
    joined_at = Column(DateTime, default=datetime.utcnow)
    current_progress = Column(Float, default=0.0)
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime)

    # Relationships
    user = relationship("User", back_populates="user_challenge_participations")
    challenge = relationship("Challenge", back_populates="user_participations")

class UserStats(Base):
    __tablename__ = "user_stats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    total_trips = Column(Integer, default=0)
    total_distance_km = Column(Float, default=0.0)
    total_co2_kg = Column(Float, default=0.0)
    total_fuel_saved = Column(Float, default=0.0)
    eco_score = Column(Float, default=50.0)
    achievement_points = Column(Integer, default=0)
    level = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

# Carbon Offset Marketplace Models
class OffsetProject(Base):
    __tablename__ = "offset_projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    project_type = Column(String, nullable=False)
    location = Column(String, nullable=False)
    price_per_ton = Column(Float, nullable=False)
    tons_available = Column(Float, nullable=False)
    tons_sold = Column(Float, default=0.0)
    certification = Column(String, nullable=False)
    image_url = Column(String)
    project_url = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    purchases = relationship("OffsetPurchase", back_populates="project")

class EcoProduct(Base):
    __tablename__ = "eco_products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String, nullable=False)
    price_sar = Column(Float, nullable=False)
    carbon_reduction_potential = Column(Float)
    image_url = Column(String)
    product_url = Column(String)
    rating = Column(Float, default=0.0)
    reviews_count = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    purchases = relationship("ProductPurchase", back_populates="product")

class OffsetPurchase(Base):
    __tablename__ = "offset_purchases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    project_id = Column(Integer, ForeignKey("offset_projects.id"))
    tons_purchased = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)
    purchase_date = Column(DateTime, default=datetime.utcnow)
    certificate_url = Column(String)
    transaction_id = Column(String)

    # Relationships
    user = relationship("User", back_populates="offset_purchases")
    project = relationship("OffsetProject", back_populates="purchases")

class ProductPurchase(Base):
    __tablename__ = "product_purchases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("eco_products.id"))
    quantity = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    purchase_date = Column(DateTime, default=datetime.utcnow)
    delivery_status = Column(String, default="pending")
    tracking_number = Column(String)

    # Relationships
    user = relationship("User", back_populates="product_purchases")
    product = relationship("EcoProduct", back_populates="purchases")

# Additional Social System Models
class UserPoints(Base):
    __tablename__ = "user_points"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    total_points = Column(Integer, default=0)
    level = Column(Integer, default=1)
    eco_score = Column(Float, default=0.0)
    streak_days = Column(Integer, default=0)
    last_activity = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

class Leaderboard(Base):
    __tablename__ = "leaderboard"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    period = Column(String, nullable=False)  # 'weekly', 'monthly', 'all_time'
    metric = Column(String, nullable=False)  # 'points', 'co2_saved', 'eco_score'
    value = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow)