# Google Maps API Integration for EcoTrack
# Provides real-time trip data: distance, speed, duration, traffic, elevation, and road types

import googlemaps
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import asyncio
from functools import lru_cache

class GoogleMapsService:
    """Service for integrating Google Maps API with EcoTrack"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Google Maps client

        Args:
            api_key: Google Maps API key. If not provided, will check GOOGLE_MAPS_API_KEY env variable
        """
        self.api_key = api_key or os.getenv('GOOGLE_MAPS_API_KEY')

        if not self.api_key:
            print("WARNING: Google Maps API key not found. Using fallback mode.")
            print("Set GOOGLE_MAPS_API_KEY environment variable or pass api_key parameter")
            self.client = None
        else:
            self.client = googlemaps.Client(key=self.api_key)

    def is_available(self) -> bool:
        """Check if Google Maps API is available"""
        return self.client is not None

    def get_trip_data(self, origin_lat: float, origin_lng: float,
                     destination_lat: float, destination_lng: float,
                     departure_time: Optional[datetime] = None) -> Dict:
        """
        Get comprehensive trip data from Google Maps API

        Returns:
            dict with keys:
                - distance_km: float
                - duration_minutes: int
                - duration_in_traffic_minutes: int (if available)
                - traffic_factor: float (ratio of traffic duration to normal duration)
                - average_speed: float (km/h)
                - route_polyline: str (encoded polyline)
                - steps: list of route steps
                - real_time_data: bool (True if using Google Maps API)
        """
        if not self.is_available():
            return self._get_fallback_trip_data(
                origin_lat, origin_lng, destination_lat, destination_lng
            )

        try:
            origin = (origin_lat, origin_lng)
            destination = (destination_lat, destination_lng)

            # Use departure_time for traffic-aware routing
            if departure_time is None:
                departure_time = datetime.now()

            # Get directions with traffic data
            directions = self.client.directions(
                origin=origin,
                destination=destination,
                mode="driving",
                departure_time=departure_time,
                traffic_model="best_guess"  # Options: best_guess, pessimistic, optimistic
            )

            if not directions:
                return self._get_fallback_trip_data(
                    origin_lat, origin_lng, destination_lat, destination_lng
                )

            route = directions[0]
            leg = route['legs'][0]

            # Extract distance (convert meters to km)
            distance_km = leg['distance']['value'] / 1000.0

            # Extract duration (convert seconds to minutes)
            duration_minutes = leg['duration']['value'] / 60.0

            # Extract traffic duration if available
            duration_in_traffic_minutes = duration_minutes
            traffic_factor = 1.0

            if 'duration_in_traffic' in leg:
                duration_in_traffic_minutes = leg['duration_in_traffic']['value'] / 60.0
                traffic_factor = duration_in_traffic_minutes / duration_minutes if duration_minutes > 0 else 1.0

            # Calculate average speed
            average_speed = (distance_km / duration_in_traffic_minutes) * 60 if duration_in_traffic_minutes > 0 else 60

            # Get route polyline for visualization
            route_polyline = route['overview_polyline']['points']

            # Extract route steps for detailed analysis
            steps = []
            for step in leg['steps']:
                steps.append({
                    'distance_km': step['distance']['value'] / 1000.0,
                    'duration_minutes': step['duration']['value'] / 60.0,
                    'instruction': step['html_instructions'],
                    'start_location': step['start_location'],
                    'end_location': step['end_location']
                })

            return {
                'distance_km': round(distance_km, 2),
                'duration_minutes': int(duration_minutes),
                'duration_in_traffic_minutes': int(duration_in_traffic_minutes),
                'traffic_factor': round(traffic_factor, 2),
                'average_speed': round(average_speed, 1),
                'route_polyline': route_polyline,
                'steps': steps,
                'real_time_data': True,
                'start_address': leg['start_address'],
                'end_address': leg['end_address']
            }

        except Exception as e:
            print(f"Error fetching Google Maps data: {e}")
            return self._get_fallback_trip_data(
                origin_lat, origin_lng, destination_lat, destination_lng
            )

    def get_elevation_data(self, path_points: List[Tuple[float, float]]) -> Dict:
        """
        Get elevation data for a route path

        Args:
            path_points: List of (lat, lng) tuples representing the route

        Returns:
            dict with keys:
                - elevations: list of elevation values in meters
                - elevation_gain: total elevation gain in meters
                - elevation_loss: total elevation loss in meters
                - max_elevation: maximum elevation in meters
                - min_elevation: minimum elevation in meters
                - avg_elevation: average elevation in meters
        """
        if not self.is_available():
            return self._get_fallback_elevation_data()

        try:
            # Google Maps Elevation API accepts max 512 points per request
            # Sample points if path is too long
            if len(path_points) > 512:
                step = len(path_points) // 512
                path_points = path_points[::step]

            elevation_result = self.client.elevation(path_points)

            elevations = [point['elevation'] for point in elevation_result]

            # Calculate elevation gain and loss
            elevation_gain = 0
            elevation_loss = 0

            for i in range(1, len(elevations)):
                diff = elevations[i] - elevations[i-1]
                if diff > 0:
                    elevation_gain += diff
                else:
                    elevation_loss += abs(diff)

            return {
                'elevations': elevations,
                'elevation_gain': round(elevation_gain, 1),
                'elevation_loss': round(elevation_loss, 1),
                'max_elevation': round(max(elevations), 1),
                'min_elevation': round(min(elevations), 1),
                'avg_elevation': round(sum(elevations) / len(elevations), 1),
                'has_real_data': True
            }

        except Exception as e:
            print(f"Error fetching elevation data: {e}")
            return self._get_fallback_elevation_data()

    def analyze_road_characteristics(self, origin_lat: float, origin_lng: float,
                                    destination_lat: float, destination_lng: float) -> Dict:
        """
        Analyze road characteristics including road types, highways vs city roads

        Returns:
            dict with keys:
                - road_types: dict with percentages of each road type
                - highway_percentage: float (0-100)
                - city_road_percentage: float (0-100)
                - route_complexity: str (simple, moderate, complex)
                - toll_roads: bool
        """
        if not self.is_available():
            return self._get_fallback_road_characteristics()

        try:
            origin = (origin_lat, origin_lng)
            destination = (destination_lat, destination_lng)

            # Get directions with detailed steps
            directions = self.client.directions(
                origin=origin,
                destination=destination,
                mode="driving"
            )

            if not directions:
                return self._get_fallback_road_characteristics()

            route = directions[0]
            leg = route['legs'][0]

            total_distance = leg['distance']['value']

            # Analyze road types from step instructions
            highway_distance = 0
            city_distance = 0

            for step in leg['steps']:
                instruction = step['html_instructions'].lower()
                distance = step['distance']['value']

                # Identify highway segments
                if any(keyword in instruction for keyword in ['highway', 'motorway', 'freeway', 'expressway']):
                    highway_distance += distance
                else:
                    city_distance += distance

            highway_percentage = (highway_distance / total_distance * 100) if total_distance > 0 else 0
            city_road_percentage = (city_distance / total_distance * 100) if total_distance > 0 else 100

            # Determine route complexity based on number of turns
            num_steps = len(leg['steps'])
            if num_steps < 5:
                complexity = 'simple'
            elif num_steps < 15:
                complexity = 'moderate'
            else:
                complexity = 'complex'

            # Check for toll roads (if available in warnings)
            toll_roads = any('toll' in str(route.get('warnings', [])).lower() for route in directions)

            return {
                'highway_percentage': round(highway_percentage, 1),
                'city_road_percentage': round(city_road_percentage, 1),
                'route_complexity': complexity,
                'num_turns': num_steps,
                'toll_roads': toll_roads,
                'has_real_data': True
            }

        except Exception as e:
            print(f"Error analyzing road characteristics: {e}")
            return self._get_fallback_road_characteristics()

    def get_alternative_routes(self, origin_lat: float, origin_lng: float,
                              destination_lat: float, destination_lng: float,
                              departure_time: Optional[datetime] = None) -> List[Dict]:
        """
        Get multiple alternative routes from Google Maps

        Returns:
            List of route dictionaries, each containing trip data
        """
        if not self.is_available():
            return []

        try:
            origin = (origin_lat, origin_lng)
            destination = (destination_lat, destination_lng)

            if departure_time is None:
                departure_time = datetime.now()

            # Request alternative routes
            directions = self.client.directions(
                origin=origin,
                destination=destination,
                mode="driving",
                alternatives=True,
                departure_time=departure_time,
                traffic_model="best_guess"
            )

            routes = []
            for idx, route in enumerate(directions):
                leg = route['legs'][0]

                distance_km = leg['distance']['value'] / 1000.0
                duration_minutes = leg['duration']['value'] / 60.0

                duration_in_traffic_minutes = duration_minutes
                traffic_factor = 1.0

                if 'duration_in_traffic' in leg:
                    duration_in_traffic_minutes = leg['duration_in_traffic']['value'] / 60.0
                    traffic_factor = duration_in_traffic_minutes / duration_minutes if duration_minutes > 0 else 1.0

                average_speed = (distance_km / duration_in_traffic_minutes) * 60 if duration_in_traffic_minutes > 0 else 60

                routes.append({
                    'route_index': idx,
                    'distance_km': round(distance_km, 2),
                    'duration_minutes': int(duration_minutes),
                    'duration_in_traffic_minutes': int(duration_in_traffic_minutes),
                    'traffic_factor': round(traffic_factor, 2),
                    'average_speed': round(average_speed, 1),
                    'summary': route.get('summary', f'Route {idx + 1}'),
                    'route_polyline': route['overview_polyline']['points']
                })

            return routes

        except Exception as e:
            print(f"Error fetching alternative routes: {e}")
            return []

    # Fallback methods when Google Maps API is not available

    def _get_fallback_trip_data(self, origin_lat: float, origin_lng: float,
                                destination_lat: float, destination_lng: float) -> Dict:
        """Fallback method using Haversine formula"""
        from geopy.distance import geodesic

        origin = (origin_lat, origin_lng)
        destination = (destination_lat, destination_lng)

        distance_km = geodesic(origin, destination).kilometers

        # Estimate duration assuming average speed
        average_speed = 60  # km/h
        duration_minutes = (distance_km / average_speed) * 60

        # Estimate traffic factor based on time of day
        current_hour = datetime.now().hour
        if current_hour in [7, 8, 9, 17, 18, 19]:
            traffic_factor = 1.3
        elif current_hour in [13, 14]:
            traffic_factor = 1.1
        else:
            traffic_factor = 1.0

        duration_in_traffic_minutes = duration_minutes * traffic_factor
        actual_speed = (distance_km / duration_in_traffic_minutes) * 60 if duration_in_traffic_minutes > 0 else 60

        return {
            'distance_km': round(distance_km, 2),
            'duration_minutes': int(duration_minutes),
            'duration_in_traffic_minutes': int(duration_in_traffic_minutes),
            'traffic_factor': round(traffic_factor, 2),
            'average_speed': round(actual_speed, 1),
            'route_polyline': '',
            'steps': [],
            'real_time_data': False,
            'start_address': f"{origin_lat}, {origin_lng}",
            'end_address': f"{destination_lat}, {destination_lng}"
        }

    def _get_fallback_elevation_data(self) -> Dict:
        """Fallback elevation data"""
        return {
            'elevations': [],
            'elevation_gain': 0,
            'elevation_loss': 0,
            'max_elevation': 0,
            'min_elevation': 0,
            'avg_elevation': 0,
            'has_real_data': False
        }

    def _get_fallback_road_characteristics(self) -> Dict:
        """Fallback road characteristics"""
        return {
            'highway_percentage': 50.0,
            'city_road_percentage': 50.0,
            'route_complexity': 'moderate',
            'num_turns': 10,
            'toll_roads': False,
            'has_real_data': False
        }
