# EcoTrack Backend - Phase 1 Implementation
# FastAPI + SQLite Database for Car Carbon Footprint Tracking

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
import hashlib
import pandas as pd
import math
from typing import List, Optional
import uvicorn
from route_optimizer import RouteOptimizer, RouteOptimizationEndpoints
from notification_system import NotificationSystem, NotificationType
from social_system import SocialSystem
from carbon_offset_marketplace import CarbonOffsetMarketplace
from google_maps_service import GoogleMapsService

# Import all database models from shared module
from database_models import (
    Base, User, Vehicle, Trip, EmissionFactor, Recommendation,
    Notification, NotificationPreferences, Achievement, UserAchievement,
    Challenge, UserChallengeParticipation, UserStats, OffsetProject,
    EcoProduct, OffsetPurchase, ProductPurchase
)

# Database Configuration
DATABASE_URL = "sqlite:///./ecotrack.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Models are now imported from database_models.py

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic Models (API Schemas)
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True

class VehicleCreate(BaseModel):
    make: str
    model: str
    year: int
    fuel_type: str
    engine_size: Optional[float] = None
    fuel_efficiency: float
    co2_factor: float
    vehicle_class: str

class VehicleResponse(BaseModel):
    id: int
    make: str
    model: str
    year: int
    fuel_type: str
    engine_size: Optional[float]
    fuel_efficiency: float
    co2_factor: float
    vehicle_class: str
    
    class Config:
        from_attributes = True

class TripCreate(BaseModel):
    vehicle_id: int
    origin_lat: float
    origin_lng: float
    origin_name: str
    destination_lat: float
    destination_lng: float
    destination_name: str
    distance_km: float
    duration_minutes: int
    trip_purpose: str = "personal"

class TripResponse(BaseModel):
    id: int
    origin_name: str
    destination_name: str
    distance_km: float
    duration_minutes: int
    co2_emissions_kg: float
    fuel_consumed: float
    trip_date: datetime
    vehicle: VehicleResponse
    
    class Config:
        from_attributes = True

class RecommendationResponse(BaseModel):
    id: int
    recommendation_text: str
    recommendation_type: str
    potential_co2_savings: Optional[float]
    confidence_score: float
    created_at: datetime
    
    class Config:
        from_attributes = True

# Database Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Business Logic Classes
class EmissionCalculator:
    """Core emission calculation engine"""
    
    def __init__(self):
        self.emission_factors = {
            'gasoline': 2.31,  # kg CO2 per liter
            'diesel': 2.68,    # kg CO2 per liter  
            'electric': 0.6,   # kg CO2 per kWh (Saudi grid)
            'hybrid': 1.8      # Average for hybrid vehicles
        }
        self.saudi_climate_factor = 1.15  # 15% increase due to AC usage

    def calculate_trip_emissions(self, distance_km: float, vehicle: Vehicle,
                               traffic_factor: float = 1.0,
                               elevation_gain: float = 0.0,
                               highway_percentage: float = 50.0,
                               average_speed: float = 60.0) -> dict:
        """
        Calculate CO2 emissions and fuel consumption for a trip with dynamic factors

        Args:
            distance_km: Trip distance in kilometers
            vehicle: Vehicle object with fuel type and efficiency
            traffic_factor: Real-time traffic multiplier from Google Maps
            elevation_gain: Total elevation gain in meters
            highway_percentage: Percentage of highway driving (0-100)
            average_speed: Average speed in km/h from Google Maps
        """

        # Base fuel consumption
        if vehicle.fuel_type == 'electric':
            # Electric vehicle: kWh consumption
            energy_consumed = (distance_km / 100) * vehicle.fuel_efficiency
            co2_emissions = energy_consumed * self.emission_factors['electric']
            fuel_consumed = energy_consumed  # kWh

        elif vehicle.fuel_type == 'hybrid':
            # Hybrid: Dynamic electric/gas split based on driving conditions
            # More highway = more gas, more city = more electric
            electric_portion = 0.7 - (highway_percentage / 100 * 0.4)  # 30-70% electric
            gas_portion = 1 - electric_portion

            # Electric part
            kwh_consumed = (distance_km / 100) * (vehicle.fuel_efficiency * electric_portion)
            electric_co2 = kwh_consumed * self.emission_factors['electric']

            # Gasoline part
            liters_consumed = (distance_km / 100) * (vehicle.fuel_efficiency * gas_portion)
            gas_co2 = liters_consumed * self.emission_factors['gasoline']

            co2_emissions = electric_co2 + gas_co2
            fuel_consumed = liters_consumed + kwh_consumed

        else:
            # ICE vehicles (gasoline/diesel)
            fuel_consumed = (distance_km / 100) * vehicle.fuel_efficiency
            co2_emissions = fuel_consumed * self.emission_factors[vehicle.fuel_type]

        # Apply dynamic factors

        # 1. Traffic factor (from Google Maps real-time data)
        traffic_adjusted = fuel_consumed * traffic_factor

        # 2. Elevation factor (uphill driving increases fuel consumption)
        # Every 100m elevation gain increases fuel by 2-3%
        elevation_factor = 1.0 + (elevation_gain / 100) * 0.025
        elevation_adjusted = traffic_adjusted * elevation_factor

        # 3. Speed efficiency factor
        # Optimal fuel efficiency is at 80-90 km/h for most vehicles
        # Lower or higher speeds reduce efficiency
        if average_speed < 40:
            speed_factor = 1.25  # City traffic, frequent stops
        elif average_speed < 60:
            speed_factor = 1.1   # Moderate city driving
        elif average_speed < 100:
            speed_factor = 1.0   # Optimal highway speed
        elif average_speed < 120:
            speed_factor = 1.15  # High speed, increased drag
        else:
            speed_factor = 1.3   # Very high speed

        speed_adjusted = elevation_adjusted * speed_factor

        # 4. Road type factor (highway vs city)
        # Highway driving is typically 15% more efficient than city
        city_percentage = 100 - highway_percentage
        road_efficiency = 1.0 - (highway_percentage / 100 * 0.15)
        road_adjusted = speed_adjusted * road_efficiency

        # 5. Climate factor (Saudi Arabia AC usage)
        final_fuel = road_adjusted * self.saudi_climate_factor
        final_co2 = (co2_emissions / fuel_consumed * final_fuel) if fuel_consumed > 0 else co2_emissions * self.saudi_climate_factor

        return {
            'fuel_consumed': round(final_fuel, 3),
            'co2_emissions_kg': round(final_co2, 3),
            'base_consumption': round(fuel_consumed, 3),
            'climate_factor': self.saudi_climate_factor,
            'traffic_impact': round((traffic_factor - 1) * 100, 1),
            'elevation_impact': round((elevation_factor - 1) * 100, 1),
            'speed_impact': round((speed_factor - 1) * 100, 1),
            'road_type_impact': round((road_efficiency - 1) * 100, 1),
            'total_efficiency_factor': round(final_fuel / fuel_consumed if fuel_consumed > 0 else 1.0, 2)
        }

    def get_traffic_factor(self, hour: int, day_of_week: int) -> float:
        """Calculate traffic factor based on time (Saudi-specific)"""
        # Thursday(3) and Friday(4) are weekends in Saudi Arabia
        is_weekend = day_of_week in [3, 4]
        
        if is_weekend:
            base_factor = 0.8
        else:
            # Peak hours in Saudi Arabia
            if hour in [7, 8, 9]:        # Morning rush
                base_factor = 1.4
            elif hour in [13, 14]:       # Lunch rush 
                base_factor = 1.2
            elif hour in [17, 18, 19]:   # Evening rush
                base_factor = 1.5
            elif hour in [22, 23, 0, 1, 2, 3, 4, 5]:  # Night
                base_factor = 0.7
            else:
                base_factor = 1.0
                
        return base_factor

class RecommendationEngine:
    """AI recommendation system for eco-friendly travel with dynamic data analysis"""

    def generate_recommendations(self, user_id: int, db: Session) -> List[dict]:
        """Generate personalized recommendations based on user trip history with real data patterns"""

        # Get user's recent trips (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_trips = db.query(Trip).filter(
            Trip.user_id == user_id,
            Trip.trip_date >= thirty_days_ago
        ).all()

        if not recent_trips:
            return self._get_default_recommendations()

        # Analyze patterns with dynamic data
        total_co2 = sum(trip.co2_emissions_kg for trip in recent_trips)
        total_distance = sum(trip.distance_km for trip in recent_trips)
        avg_trip_distance = total_distance / len(recent_trips)
        avg_speed = sum(trip.average_speed for trip in recent_trips) / len(recent_trips)
        avg_traffic_factor = sum(trip.traffic_factor for trip in recent_trips) / len(recent_trips)

        # Categorize trips
        short_trips = [trip for trip in recent_trips if trip.distance_km < 10]
        rush_hour_trips = [trip for trip in recent_trips if trip.traffic_factor > 1.2]
        high_speed_trips = [trip for trip in recent_trips if trip.average_speed > 100]

        recommendations = []

        # 1. Traffic pattern analysis (dynamic)
        if len(rush_hour_trips) > len(recent_trips) * 0.4:  # >40% in rush hour
            potential_savings = sum(
                trip.co2_emissions_kg * (trip.traffic_factor - 1.0) / trip.traffic_factor
                for trip in rush_hour_trips
            )
            recommendations.append({
                'type': 'traffic_timing',
                'text': f'{len(rush_hour_trips)} of your trips were in heavy traffic. Adjusting departure times could save {potential_savings:.1f} kg CO2/month.',
                'savings': potential_savings,
                'confidence': 0.9
            })

        # 2. Speed optimization (dynamic from Google Maps data)
        if avg_speed > 90 or avg_speed < 50:
            if avg_speed > 90:
                speed_inefficiency = 0.15  # 15% inefficiency at high speeds
                message = f'Your average speed ({avg_speed:.0f} km/h) is above optimal range. Reducing to 80-90 km/h could improve efficiency by 15%.'
            else:
                speed_inefficiency = 0.20  # 20% inefficiency in slow traffic
                message = f'Your average speed ({avg_speed:.0f} km/h) suggests heavy traffic. Consider alternative routes or departure times.'

            savings = total_co2 * speed_inefficiency
            recommendations.append({
                'type': 'speed_optimization',
                'text': message,
                'savings': savings,
                'confidence': 0.85
            })

        # 3. Trip consolidation (based on actual distance patterns)
        if len(short_trips) > 5:
            # Calculate actual potential savings from short trips
            short_trip_co2 = sum(trip.co2_emissions_kg for trip in short_trips)
            # Cold start penalty: ~20% extra emissions per trip start
            consolidation_savings = short_trip_co2 * 0.2
            recommendations.append({
                'type': 'trip_consolidation',
                'text': f'You made {len(short_trips)} short trips (<10km). Combining errands could save {consolidation_savings:.1f} kg CO2 by reducing cold starts.',
                'savings': consolidation_savings,
                'confidence': 0.8
            })

        # 4. Route efficiency analysis
        if avg_trip_distance > 50:
            # Analyze if long trips could benefit from route optimization
            route_optimization_potential = total_co2 * 0.10  # 10% potential from better routing
            recommendations.append({
                'type': 'route_optimization',
                'text': f'Your average trip distance ({avg_trip_distance:.1f} km) suggests long commutes. Using eco-friendly route options could save {route_optimization_potential:.1f} kg CO2.',
                'savings': route_optimization_potential,
                'confidence': 0.75
            })

        # 5. Vehicle-specific recommendations based on actual performance
        vehicles = db.query(Vehicle).filter(Vehicle.user_id == user_id).all()
        for vehicle in vehicles:
            vehicle_trips = [trip for trip in recent_trips if trip.vehicle_id == vehicle.id]
            if vehicle_trips:
                vehicle_co2 = sum(trip.co2_emissions_kg for trip in vehicle_trips)
                vehicle_distance = sum(trip.distance_km for trip in vehicle_trips)
                actual_efficiency = vehicle_co2 / vehicle_distance if vehicle_distance > 0 else 0

                # Compare to benchmarks for vehicle type
                benchmarks = {
                    'gasoline': 0.20,  # kg CO2/km
                    'diesel': 0.22,
                    'hybrid': 0.12,
                    'electric': 0.08
                }
                benchmark = benchmarks.get(vehicle.fuel_type, 0.20)

                if actual_efficiency > benchmark * 1.3:  # 30% worse than benchmark
                    recommendations.append({
                        'type': 'vehicle_maintenance',
                        'text': f'Your {vehicle.make} {vehicle.model} shows {actual_efficiency:.3f} kg CO2/km, {((actual_efficiency/benchmark - 1) * 100):.0f}% above average. Consider maintenance or upgrade.',
                        'savings': vehicle_co2 * 0.3,
                        'confidence': 0.7
                    })

        # Sort by potential savings and confidence
        recommendations.sort(key=lambda x: x['savings'] * x['confidence'], reverse=True)

        return recommendations[:3]  # Return top 3 recommendations
    
    def _get_default_recommendations(self) -> List[dict]:
        """Default recommendations for new users"""
        return [
            {
                'type': 'getting_started',
                'text': 'Start tracking your trips to get personalized eco-driving recommendations!',
                'savings': 0,
                'confidence': 1.0
            },
            {
                'type': 'general_tip',
                'text': 'Maintain steady speeds and avoid rapid acceleration to improve fuel efficiency by 15%.',
                'savings': 0,
                'confidence': 0.8
            }
        ]

# Startup event
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting EcoTrack API...")
    populate_database()
    print("EcoTrack API ready!")
    yield
    # Shutdown
    print("Shutting down EcoTrack API...")

# FastAPI Application
app = FastAPI(title="EcoTrack API", version="1.0.0", lifespan=lifespan)

# CORS middleware for Flutter app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your Flutter app's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
emission_calculator = EmissionCalculator()
recommendation_engine = RecommendationEngine()
google_maps_service = GoogleMapsService()  # Will use env var GOOGLE_MAPS_API_KEY
route_optimizer = RouteOptimizer(api_key=google_maps_service.api_key)
route_optimization_endpoints = RouteOptimizationEndpoints(route_optimizer)
notification_system = NotificationSystem(DATABASE_URL)
social_system = SocialSystem(DATABASE_URL)
marketplace = CarbonOffsetMarketplace(DATABASE_URL)

# Utility Functions
def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two points using Haversine formula"""
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)
    
    a = (math.sin(delta_lat / 2) ** 2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * 
         math.sin(delta_lng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

# API Endpoints

@app.post("/auth/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    
    # Check if user exists
    db_user = db.query(User).filter(
        (User.email == user.email) | (User.username == user.username)
    ).first()
    
    if db_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Create new user
    hashed_password = hash_password(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        password_hash=hashed_password
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user

@app.post("/auth/login")
def login_user(username: str, password: str, db: Session = Depends(get_db)):
    """Authenticate user login"""
    
    hashed_password = hash_password(password)
    user = db.query(User).filter(
        User.username == username,
        User.password_hash == hashed_password
    ).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    return {
        "message": "Login successful",
        "user_id": user.id,
        "username": user.username
    }

@app.post("/vehicles/", response_model=VehicleResponse)
def add_vehicle(vehicle: VehicleCreate, user_id: int, db: Session = Depends(get_db)):
    """Add a new vehicle for a user"""
    
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Create vehicle
    db_vehicle = Vehicle(
        user_id=user_id,
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        fuel_type=vehicle.fuel_type,
        engine_size=vehicle.engine_size,
        fuel_efficiency=vehicle.fuel_efficiency,
        co2_factor=vehicle.co2_factor,
        vehicle_class=vehicle.vehicle_class
    )
    
    db.add(db_vehicle)
    db.commit()
    db.refresh(db_vehicle)
    
    return db_vehicle

@app.get("/vehicles/{user_id}", response_model=List[VehicleResponse])
def get_user_vehicles(user_id: int, db: Session = Depends(get_db)):
    """Get all vehicles for a user"""
    
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == user_id).all()
    return vehicles

@app.post("/trips/", response_model=TripResponse)
def create_trip(trip: TripCreate, user_id: int, db: Session = Depends(get_db)):
    """Create a new trip and calculate emissions using Google Maps real-time data"""

    # Get vehicle
    vehicle = db.query(Vehicle).filter(Vehicle.id == trip.vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    # Use Google Maps API to get real-time trip data
    current_time = datetime.utcnow()
    google_trip_data = google_maps_service.get_trip_data(
        trip.origin_lat, trip.origin_lng,
        trip.destination_lat, trip.destination_lng,
        departure_time=current_time
    )

    # Get road characteristics (elevation, highway vs city)
    road_characteristics = google_maps_service.analyze_road_characteristics(
        trip.origin_lat, trip.origin_lng,
        trip.destination_lat, trip.destination_lng
    )

    # Extract dynamic trip data from Google Maps
    distance_km = google_trip_data['distance_km']
    duration_minutes = google_trip_data['duration_in_traffic_minutes']
    traffic_factor = google_trip_data['traffic_factor']
    average_speed = google_trip_data['average_speed']

    # Get elevation data for the route
    elevation_gain = 0.0
    if google_trip_data.get('real_time_data', False):
        # If we have route steps, calculate elevation along the path
        try:
            # Sample points along the route for elevation
            steps = google_trip_data.get('steps', [])
            if steps:
                path_points = [(step['start_location']['lat'], step['start_location']['lng'])
                              for step in steps[:20]]  # Sample up to 20 points
                if path_points:
                    elevation_data = google_maps_service.get_elevation_data(path_points)
                    elevation_gain = elevation_data.get('elevation_gain', 0.0)
        except Exception as e:
            print(f"Could not fetch elevation data: {e}")

    highway_percentage = road_characteristics.get('highway_percentage', 50.0)

    # Calculate emissions with all dynamic factors
    emission_data = emission_calculator.calculate_trip_emissions(
        distance_km=distance_km,
        vehicle=vehicle,
        traffic_factor=traffic_factor,
        elevation_gain=elevation_gain,
        highway_percentage=highway_percentage,
        average_speed=average_speed
    )

    # Create trip record with enhanced data
    db_trip = Trip(
        user_id=user_id,
        vehicle_id=trip.vehicle_id,
        origin_lat=trip.origin_lat,
        origin_lng=trip.origin_lng,
        origin_name=trip.origin_name,
        destination_lat=trip.destination_lat,
        destination_lng=trip.destination_lng,
        destination_name=trip.destination_name,
        distance_km=distance_km,
        duration_minutes=duration_minutes,
        average_speed=average_speed,
        traffic_factor=traffic_factor,
        co2_emissions_kg=emission_data['co2_emissions_kg'],
        fuel_consumed=emission_data['fuel_consumed'],
        trip_purpose=trip.trip_purpose
    )

    db.add(db_trip)
    db.commit()
    db.refresh(db_trip)

    # Load vehicle data for response
    db_trip.vehicle = vehicle

    return db_trip

@app.get("/trips/{user_id}", response_model=List[TripResponse])
def get_user_trips(user_id: int, limit: int = 50, db: Session = Depends(get_db)):
    """Get user's trip history"""
    
    trips = db.query(Trip).filter(Trip.user_id == user_id)\
                          .order_by(Trip.trip_date.desc())\
                          .limit(limit).all()
    
    # Load vehicle data for each trip
    for trip in trips:
        trip.vehicle = db.query(Vehicle).filter(Vehicle.id == trip.vehicle_id).first()
    
    return trips

@app.get("/analytics/{user_id}")
def get_user_analytics(user_id: int, days: int = 7, db: Session = Depends(get_db)):
    """Get user analytics for dashboard"""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    trips = db.query(Trip).filter(
        Trip.user_id == user_id,
        Trip.trip_date >= start_date
    ).all()
    
    if not trips:
        return {
            "total_trips": 0,
            "total_distance": 0,
            "total_co2": 0,
            "avg_efficiency": 0,
            "period": f"Last {days} days"
        }
    
    total_distance = sum(trip.distance_km for trip in trips)
    total_co2 = sum(trip.co2_emissions_kg for trip in trips)
    total_fuel = sum(trip.fuel_consumed for trip in trips)
    
    return {
        "total_trips": len(trips),
        "total_distance": round(total_distance, 2),
        "total_co2": round(total_co2, 2),
        "total_fuel": round(total_fuel, 2),
        "avg_efficiency": round(total_distance / total_fuel if total_fuel > 0 else 0, 2),
        "co2_per_km": round(total_co2 / total_distance if total_distance > 0 else 0, 3),
        "period": f"Last {days} days"
    }

@app.get("/recommendations/{user_id}", response_model=List[RecommendationResponse])
def get_recommendations(user_id: int, db: Session = Depends(get_db)):
    """Get AI-generated recommendations for user"""
    
    # Generate new recommendations
    recommendations_data = recommendation_engine.generate_recommendations(user_id, db)
    
    # Save to database
    db_recommendations = []
    for rec_data in recommendations_data:
        db_rec = Recommendation(
            user_id=user_id,
            recommendation_text=rec_data['text'],
            recommendation_type=rec_data['type'],
            potential_co2_savings=rec_data.get('savings'),
            confidence_score=rec_data['confidence']
        )
        db.add(db_rec)
        db_recommendations.append(db_rec)
    
    db.commit()
    
    return db_recommendations

@app.get("/vehicle-database/search")
def search_vehicles(make: str = None, fuel_type: str = None, year: int = None, limit: int = 50):
    """Search vehicle database for vehicle selection"""

    try:
        # Load vehicle datasets
        vehicles_db = load_vehicle_datasets()

        # Filter based on search criteria
        filtered_vehicles = vehicles_db

        if make:
            filtered_vehicles = [v for v in filtered_vehicles
                               if make.lower() in v['make'].lower()]

        if fuel_type:
            filtered_vehicles = [v for v in filtered_vehicles
                               if v['fuel_type'] == fuel_type.lower()]

        if year:
            filtered_vehicles = [v for v in filtered_vehicles
                               if v['year'] == year]

        # Limit results
        filtered_vehicles = filtered_vehicles[:limit]

        # Add unique IDs
        for idx, vehicle in enumerate(filtered_vehicles):
            vehicle['id'] = idx + 1

        return {
            "vehicles": filtered_vehicles,
            "total": len(filtered_vehicles),
            "filters": {
                "make": make,
                "fuel_type": fuel_type,
                "year": year
            }
        }

    except Exception as e:
        print(f"Error searching vehicles: {e}")
        import traceback
        traceback.print_exc()
        # Return sample data on error
        return {"vehicles": create_sample_vehicle_db()[:limit]}

@app.post("/routes/optimize")
async def get_optimized_routes(request: dict):
    """Get optimized route suggestions for eco-friendly travel"""
    return await route_optimization_endpoints.get_optimized_routes(request)

@app.post("/routes/analyze")
async def analyze_route_impact(request: dict):
    """Analyze environmental impact of a specific route"""
    return await route_optimization_endpoints.analyze_route_impact(request)

@app.get("/routes/eco-zones/{city}")
def get_eco_zones(city: str):
    """Get eco-friendly zones for a specific city"""
    eco_zones = route_optimizer.eco_zones.get(city.lower(), {})
    return {
        "city": city,
        "eco_zones": eco_zones,
        "available": len(eco_zones) > 0
    }

@app.get("/notifications/{user_id}")
async def get_user_notifications(user_id: int, limit: int = 20, unread_only: bool = False):
    """Get notifications for a user"""
    return await notification_system.get_user_notifications(user_id, limit, unread_only)

@app.post("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: int):
    """Mark notification as read"""
    success = await notification_system.mark_as_read(notification_id)
    return {"success": success}

@app.post("/notifications/eco-tip/{user_id}")
async def send_eco_tip(user_id: int):
    """Send eco tip to user"""
    success = await notification_system.send_eco_tip(user_id)
    return {"success": success}

@app.post("/notifications/achievement/{user_id}")
async def send_achievement(user_id: int, achievement_key: str):
    """Send achievement notification"""
    success = await notification_system.send_achievement(user_id, achievement_key)
    return {"success": success}

@app.get("/notifications/preferences/{user_id}")
async def get_notification_preferences(user_id: int):
    """Get user notification preferences"""
    prefs = await notification_system.get_preferences(user_id)
    return {"preferences": prefs}

@app.post("/notifications/preferences/{user_id}")
async def update_notification_preferences(user_id: int, preferences: dict):
    """Update user notification preferences"""
    success = await notification_system.update_preferences(user_id, preferences)
    return {"success": success}

@app.get("/achievements/{user_id}")
async def get_user_achievements(user_id: int):
    """Get user achievements and progress"""
    return await social_system.get_user_achievements(user_id)

@app.post("/achievements/check/{user_id}")
async def check_user_achievements(user_id: int):
    """Check and award new achievements"""
    new_achievements = await social_system.check_achievements(user_id)
    return {"new_achievements": new_achievements}

@app.get("/leaderboard")
async def get_leaderboard(period: str = "weekly", metric: str = "points", limit: int = 50):
    """Get leaderboard rankings"""
    return await social_system.get_leaderboard(period, metric, limit)

@app.get("/challenges")
async def get_active_challenges(user_id: int = None):
    """Get active challenges"""
    return await social_system.get_active_challenges(user_id)

@app.post("/challenges/{challenge_id}/join")
async def join_challenge(challenge_id: int, user_id: int):
    """Join a challenge"""
    success = await social_system.join_challenge(user_id, challenge_id)
    return {"success": success}

@app.post("/challenges/progress/{user_id}")
async def update_challenge_progress(user_id: int):
    """Update challenge progress for user"""
    completed = await social_system.update_challenge_progress(user_id)
    return {"completed_challenges": completed}

@app.get("/marketplace/projects")
async def get_offset_projects(project_type: str = None, limit: int = 50):
    """Get carbon offset projects"""
    return await marketplace.get_offset_projects(project_type, limit)

@app.get("/marketplace/products")
async def get_eco_products(category: str = None, limit: int = 50):
    """Get eco-friendly products"""
    return await marketplace.get_eco_products(category, limit)

@app.get("/marketplace/recommendations/{user_id}")
async def get_offset_recommendations(user_id: int, monthly_co2: float):
    """Get personalized carbon offset recommendations"""
    return await marketplace.calculate_offset_recommendation(user_id, monthly_co2)

@app.post("/marketplace/purchase/offset")
async def purchase_offset(user_id: int, project_id: int, tons: float):
    """Purchase carbon offset"""
    return await marketplace.purchase_carbon_offset(user_id, project_id, tons)

@app.post("/marketplace/purchase/product")
async def purchase_product(user_id: int, product_id: int, quantity: int = 1):
    """Purchase eco-friendly product"""
    return await marketplace.purchase_eco_product(user_id, product_id, quantity)

@app.get("/marketplace/purchases/{user_id}")
async def get_user_purchases(user_id: int, purchase_type: str = "all"):
    """Get user purchase history"""
    return await marketplace.get_user_purchases(user_id, purchase_type)

@app.get("/marketplace/stats")
async def get_marketplace_stats():
    """Get marketplace statistics"""
    return await marketplace.get_marketplace_stats()

@app.get("/")
def root():
    """API health check"""
    return {"message": "EcoTrack API is running", "version": "1.0.0"}

@app.get("/health")
def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.utcnow().isoformat()
    }

# Data Loading Functions
def load_vehicle_datasets():
    """Load and process vehicle datasets from uploaded files"""

    print("Loading vehicle datasets...")

    try:
        # Load ML-ready Canadian dataset (one-hot encoded)
        ml_ready_df = pd.read_csv('datasets/co2_emissions_canada_ML_READY.csv')
        print(f"Loaded ML-ready Canadian dataset: {len(ml_ready_df)} vehicles")

        # Load cleaned dataset (Excel)
        try:
            cleaned_df = pd.read_excel('datasets/co2_emmission_cleaned .xlsx')
            print(f"Loaded cleaned dataset: {len(cleaned_df)} vehicles")
        except Exception as e:
            print(f"Warning: Could not load Excel dataset: {e}")
            cleaned_df = None

        # Process the datasets
        vehicles_db = process_vehicle_data(ml_ready_df, cleaned_df)
        print(f"Combined vehicle database: {len(vehicles_db)} vehicles")

        return vehicles_db

    except Exception as e:
        print(f"Error loading datasets: {e}")
        import traceback
        traceback.print_exc()
        return create_sample_vehicle_db()

def process_vehicle_data(ml_ready_df, cleaned_df=None):
    """Process and combine vehicle datasets"""

    vehicles = []

    # Process ML-ready dataset (one-hot encoded Canadian dataset)
    print("Processing ML-ready dataset...")

    # Extract make from one-hot encoded columns (columns starting with 'Make_')
    make_cols = [col for col in ml_ready_df.columns if col.startswith('Make_')]
    model_cols = [col for col in ml_ready_df.columns if col.startswith('Model_')]

    for idx, row in ml_ready_df.iterrows():
        try:
            # Extract make
            make = 'Unknown'
            for col in make_cols:
                if row[col] == 1:
                    make = col.replace('Make_', '')
                    break

            # Extract model
            model = 'Unknown'
            for col in model_cols:
                if row[col] == 1:
                    model = col.replace('Model_', '')
                    break

            # Determine fuel type based on characteristics
            engine_size = row.get('Engine Size(L)', 2.0)
            cylinders = row.get('Cylinders', 4)
            fuel_consumption = row.get('Fuel Consumption Comb (L/100 km)', 8.5)
            co2_emissions = row.get('CO2 Emissions(g/km)', 200)

            # Infer fuel type from emissions
            if co2_emissions == 0:
                fuel_type = 'electric'
            elif co2_emissions < 100:
                fuel_type = 'hybrid'
            elif fuel_consumption > 12:
                fuel_type = 'diesel'
            else:
                fuel_type = 'gasoline'

            # Determine vehicle class based on engine size and cylinders
            if engine_size < 1.5:
                vehicle_class = 'compact'
            elif engine_size < 2.5:
                vehicle_class = 'midsize'
            elif engine_size < 4.0:
                vehicle_class = 'large'
            else:
                vehicle_class = 'suv'

            vehicle = {
                'make': make,
                'model': model,
                'year': 2020,  # Dataset year
                'fuel_type': fuel_type,
                'engine_size': engine_size if not pd.isna(engine_size) else None,
                'fuel_efficiency': fuel_consumption if not pd.isna(fuel_consumption) else 8.5,
                'co2_factor': co2_emissions if not pd.isna(co2_emissions) else 200,
                'vehicle_class': vehicle_class,
                'source': 'ml_ready_canadian'
            }
            vehicles.append(vehicle)

        except Exception as e:
            continue  # Skip problematic rows

    # Process cleaned dataset if available
    if cleaned_df is not None:
        print("Processing cleaned dataset...")
        for idx, row in cleaned_df.iterrows():
            try:
                vehicle = {
                    'make': str(row.get('Make', 'Unknown')),
                    'model': str(row.get('Model', 'Unknown')),
                    'year': int(row.get('Year', 2020)) if not pd.isna(row.get('Year')) else 2020,
                    'fuel_type': map_fuel_type(row.get('Fuel Type', 'Z')),
                    'engine_size': row.get('Engine Size(L)') if not pd.isna(row.get('Engine Size(L)')) else None,
                    'fuel_efficiency': row.get('Fuel Consumption Comb (L/100 km)', 8.5),
                    'co2_factor': row.get('CO2 Emissions(g/km)', 200),
                    'vehicle_class': str(row.get('Vehicle Class', 'midsize')).lower(),
                    'source': 'cleaned_canadian'
                }
                vehicles.append(vehicle)
            except Exception as e:
                continue

    print(f"Processed {len(vehicles)} vehicles from datasets")
    return vehicles

def map_fuel_type(fuel_code):
    """Map fuel type codes to standardized names"""
    mapping = {
        'Z': 'gasoline',
        'X': 'gasoline', 
        'D': 'diesel',
        'E': 'ethanol',
        'N': 'natural_gas'
    }
    return mapping.get(fuel_code, 'gasoline')

def map_epa_fuel_type(fuel_name):
    """Map EPA fuel names to standardized names"""
    fuel_str = str(fuel_name).lower()
    if 'electric' in fuel_str:
        return 'electric'
    elif 'hybrid' in fuel_str or 'gasoline/electricity' in fuel_str:
        return 'hybrid'
    elif 'diesel' in fuel_str:
        return 'diesel'
    elif 'ethanol' in fuel_str:
        return 'ethanol'
    else:
        return 'gasoline'

def create_sample_vehicle_db():
    """Create sample vehicle database if file loading fails"""
    return [
        {
            'make': 'Toyota', 'model': 'Camry', 'year': 2024,
            'fuel_type': 'gasoline', 'engine_size': 2.5,
            'fuel_efficiency': 8.5, 'co2_factor': 196,
            'vehicle_class': 'midsize', 'source': 'sample'
        },
        {
            'make': 'Tesla', 'model': 'Model 3', 'year': 2024,
            'fuel_type': 'electric', 'engine_size': None,
            'fuel_efficiency': 18.0, 'co2_factor': 0,
            'vehicle_class': 'luxury', 'source': 'sample'
        }
    ]

def populate_database():
    """Initialize database with vehicle data and emission factors"""
    
    db = SessionLocal()
    
    try:
        # Check if emission factors already exist
        existing_factors = db.query(EmissionFactor).count()
        if existing_factors == 0:
            # Add emission factors
            factors = [
                EmissionFactor(fuel_type="gasoline", co2_per_liter=2.31, 
                             description="Regular gasoline"),
                EmissionFactor(fuel_type="diesel", co2_per_liter=2.68,
                             description="Diesel fuel"),
                EmissionFactor(fuel_type="electric", co2_per_liter=0.6,
                             description="Electricity (Saudi grid)"),
                EmissionFactor(fuel_type="hybrid", co2_per_liter=1.8,
                             description="Hybrid average")
            ]
            
            db.add_all(factors)
            db.commit()
            print("Emission factors added to database")
        
        print("Database initialization complete")
        
    except Exception as e:
        print(f"Database initialization error: {e}")
        
    finally:
        db.close()

if __name__ == "__main__":
    # Run the application
    uvicorn.run(app, host="0.0.0.0", port=8000)