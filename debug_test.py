#!/usr/bin/env python
"""Debug script to test API endpoints step by step"""

import requests
import json

BASE_URL = "http://localhost:8000"

print("=" * 60)
print("EcoTrack API Debug Test")
print("=" * 60)

# Test 1: Health check
print("\n1. Testing API health...")
try:
    response = requests.get(f"{BASE_URL}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"   ERROR: {e}")
    print("   Make sure server is running: python main.py")
    exit(1)

# Test 2: Register user
print("\n2. Testing user registration...")
import time
import random
timestamp = int(time.time())
random_num = random.randint(1000, 9999)

user_data = {
    "username": f"debuguser_{timestamp}_{random_num}",
    "email": f"debug_{timestamp}_{random_num}@test.com",
    "password": "test123"
}

try:
    response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        user_info = response.json()
        user_id = user_info['id']
        print(f"   User ID: {user_id}")
        print(f"   Username: {user_info['username']}")
    else:
        print(f"   ERROR: {response.text}")
        exit(1)
except Exception as e:
    print(f"   ERROR: {e}")
    exit(1)

# Test 3: Add vehicle
print("\n3. Testing add vehicle...")
vehicle_data = {
    "make": "Toyota",
    "model": "Camry",
    "year": 2024,
    "fuel_type": "gasoline",
    "engine_size": 2.5,
    "fuel_efficiency": 8.5,
    "co2_factor": 196,
    "vehicle_class": "midsize"
}

print(f"   Request URL: {BASE_URL}/vehicles/?user_id={user_id}")
print(f"   Request body: {json.dumps(vehicle_data, indent=2)}")

try:
    response = requests.post(
        f"{BASE_URL}/vehicles/",
        params={"user_id": user_id},
        json=vehicle_data
    )
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        vehicle_info = response.json()
        vehicle_id = vehicle_info['id']
        print(f"   Vehicle ID: {vehicle_id}")
        print(f"   Vehicle: {vehicle_info['make']} {vehicle_info['model']}")
    else:
        print(f"   ERROR Response:")
        print(f"   {response.text}")
        # Try to parse as JSON
        try:
            error_detail = response.json()
            print(f"   Detail: {json.dumps(error_detail, indent=2)}")
        except:
            pass
        exit(1)
except Exception as e:
    print(f"   ERROR: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Test 4: Create trip
print("\n4. Testing create trip...")
trip_data = {
    "vehicle_id": vehicle_id,
    "origin_lat": 24.7136,
    "origin_lng": 46.6753,
    "origin_name": "Riyadh",
    "destination_lat": 26.3927,
    "destination_lng": 49.9777,
    "destination_name": "Dammam",
    "distance_km": 383,
    "duration_minutes": 240,
    "trip_purpose": "business"
}

print(f"   Request URL: {BASE_URL}/trips/?user_id={user_id}")
print(f"   Request body: {json.dumps(trip_data, indent=2)}")

try:
    response = requests.post(
        f"{BASE_URL}/trips/",
        params={"user_id": user_id},
        json=trip_data
    )
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        trip_info = response.json()
        print(f"   Trip ID: {trip_info['id']}")
        print(f"   Distance: {trip_info['distance_km']} km")
        print(f"   CO2: {trip_info['co2_emissions_kg']} kg")
        print(f"   Fuel: {trip_info['fuel_consumed']} L")
    else:
        print(f"   ERROR Response:")
        print(f"   {response.text}")
        # Try to parse as JSON
        try:
            error_detail = response.json()
            print(f"   Detail: {json.dumps(error_detail, indent=2)}")
        except:
            pass
        exit(1)
except Exception as e:
    print(f"   ERROR: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("\n" + "=" * 60)
print("✓ All tests passed successfully!")
print("=" * 60)
