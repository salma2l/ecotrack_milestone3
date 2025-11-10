# EcoTrack Push Notification System
# Advanced notification system for user engagement and eco-tips

import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from enum import Enum
import sqlite3
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database_models import Base, Notification, NotificationPreferences

class NotificationType(Enum):
    ECO_TIP = "eco_tip"
    TRIP_REMINDER = "trip_reminder"
    ACHIEVEMENT = "achievement"
    WEEKLY_SUMMARY = "weekly_summary"
    ROUTE_SUGGESTION = "route_suggestion"
    EMISSION_ALERT = "emission_alert"
    SOCIAL_UPDATE = "social_update"
    SYSTEM_UPDATE = "system_update"

class NotificationSystem:
    """Advanced push notification system for EcoTrack"""

    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, connect_args={"check_same_thread": False})
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

        # Eco-tips database
        self.eco_tips = self._load_eco_tips()

        # Achievement definitions
        self.achievements = self._load_achievements()

    def _load_eco_tips(self) -> List[Dict]:
        """Load eco-friendly driving tips"""
        return [
            {
                "title": "Eco-Driving Tip",
                "body": "Maintain steady speeds between 50-90 km/h for optimal fuel efficiency!",
                "icon": "car",
                "tip_id": "steady_speed"
            },
            {
                "title": "Green Route Alert",
                "body": "A more eco-friendly route is available for your usual commute - save 15% emissions!",
                "icon": "map",
                "tip_id": "green_route"
            },
            {
                "title": "Fuel Efficiency",
                "body": "Pre-plan your trips to combine errands and reduce total emissions by 25%!",
                "icon": "list",
                "tip_id": "trip_planning"
            },
            {
                "title": "AC Smart Usage",
                "body": "Use AC efficiently: Set to 24°C and use recirculation mode to save fuel!",
                "icon": "snowflake",
                "tip_id": "ac_usage"
            },
            {
                "title": "Vehicle Maintenance",
                "body": "Keep tires properly inflated - low pressure can increase fuel consumption by 10%!",
                "icon": "wrench",
                "tip_id": "maintenance"
            },
            {
                "title": "Timing Matters",
                "body": "Travel during off-peak hours to avoid traffic and reduce emissions by up to 30%!",
                "icon": "clock",
                "tip_id": "timing"
            },
            {
                "title": "Alternative Transport",
                "body": "For trips under 5km, consider walking or cycling - great for health and environment!",
                "icon": "walk",
                "tip_id": "alternatives"
            },
            {
                "title": "Highway Efficiency",
                "body": "On highways, use cruise control when possible to maintain consistent speed and save fuel!",
                "icon": "target",
                "tip_id": "cruise_control"
            }
        ]

    def _load_achievements(self) -> Dict:
        """Load achievement definitions"""
        return {
            "first_trip": {
                "title": "First Journey!",
                "body": "Congratulations on tracking your first trip with EcoTrack!",
                "icon": "flag",
                "points": 10
            },
            "week_warrior": {
                "title": "Week Warrior",
                "body": "You've been tracking trips for a full week! Keep it up!",
                "icon": "muscle",
                "points": 50
            },
            "eco_champion": {
                "title": "Eco Champion",
                "body": "Amazing! You've reduced your emissions by 20% this month!",
                "icon": "trophy",
                "points": 100
            },
            "low_carbon": {
                "title": "Low Carbon Hero",
                "body": "Your weekly emissions are below the national average. Great job!",
                "icon": "superhero",
                "points": 75
            },
            "route_optimizer": {
                "title": "Route Master",
                "body": "You've used eco-friendly routes 10 times! Navigation expert!",
                "icon": "compass",
                "points": 60
            },
            "consistent_tracker": {
                "title": "Consistent Tracker",
                "body": "30 days of trip tracking! You're building great habits!",
                "icon": "chart",
                "points": 120
            }
        }

    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()

    async def create_notification(self, user_id: int, notification_type: NotificationType,
                                title: str, body: str, data: Dict = None,
                                scheduled_at: datetime = None, priority: int = 1,
                                action_url: str = None, icon: str = None) -> int:
        """Create a new notification"""
        db = self.get_session()
        try:
            notification = Notification(
                user_id=user_id,
                type=notification_type.value,
                title=title,
                body=body,
                data=json.dumps(data) if data else None,
                scheduled_at=scheduled_at or datetime.utcnow(),
                priority=priority,
                action_url=action_url,
                icon=icon
            )

            db.add(notification)
            db.commit()
            db.refresh(notification)
            return notification.id

        finally:
            db.close()

    async def send_eco_tip(self, user_id: int) -> bool:
        """Send a random eco-tip to user"""
        # Check if user wants eco tips
        if not await self._check_notification_preference(user_id, 'eco_tips'):
            return False

        # Don't send during quiet hours
        if await self._is_quiet_hours(user_id):
            return False

        # Select random tip (could be made smarter based on user behavior)
        import random
        tip = random.choice(self.eco_tips)

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.ECO_TIP,
            title=tip["title"],
            body=tip["body"],
            icon=tip["icon"],
            data={"tip_id": tip["tip_id"]},
            priority=1
        )

        return True

    async def send_trip_reminder(self, user_id: int, suggested_time: str = None) -> bool:
        """Send trip tracking reminder"""
        if not await self._check_notification_preference(user_id, 'trip_reminders'):
            return False

        if await self._is_quiet_hours(user_id):
            # Schedule for later
            wake_time = await self._get_wake_time(user_id)
            scheduled_at = wake_time
        else:
            scheduled_at = None

        body = "Don't forget to track your trip today and see your carbon impact!"
        if suggested_time:
            body = f"Perfect time for your commute! Traffic is light around {suggested_time}."

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.TRIP_REMINDER,
            title="Ready for Your Next Trip?",
            body=body,
            icon="phone",
            scheduled_at=scheduled_at,
            priority=2
        )

        return True

    async def send_achievement(self, user_id: int, achievement_key: str) -> bool:
        """Send achievement notification"""
        if not await self._check_notification_preference(user_id, 'achievements'):
            return False

        achievement = self.achievements.get(achievement_key)
        if not achievement:
            return False

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.ACHIEVEMENT,
            title=achievement["title"],
            body=achievement["body"],
            icon=achievement["icon"],
            data={
                "achievement_key": achievement_key,
                "points": achievement["points"]
            },
            priority=3,
            action_url="/profile/achievements"
        )

        return True

    async def send_weekly_summary(self, user_id: int, summary_data: Dict) -> bool:
        """Send weekly carbon footprint summary"""
        if not await self._check_notification_preference(user_id, 'weekly_summary'):
            return False

        total_co2 = summary_data.get('total_co2', 0)
        trips_count = summary_data.get('trips_count', 0)

        if total_co2 == 0:
            body = "Start tracking your trips to see your weekly carbon impact!"
        else:
            body = f"This week: {trips_count} trips, {total_co2:.1f} kg CO2. See your full report!"

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.WEEKLY_SUMMARY,
            title="Your Weekly Carbon Report",
            body=body,
            icon="chart",
            data=summary_data,
            priority=2,
            action_url="/analytics"
        )

        return True

    async def send_route_suggestion(self, user_id: int, route_data: Dict) -> bool:
        """Send eco-friendly route suggestion"""
        if not await self._check_notification_preference(user_id, 'route_suggestions'):
            return False

        savings = route_data.get('co2_savings', 0)
        destination = route_data.get('destination', 'your destination')

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.ROUTE_SUGGESTION,
            title="Eco-Friendly Route Available",
            body=f"Save {savings:.1f} kg CO2 on your trip to {destination}!",
            icon="map",
            data=route_data,
            priority=2,
            action_url="/trip/route-options"
        )

        return True

    async def send_emission_alert(self, user_id: int, alert_type: str, data: Dict) -> bool:
        """Send emission-related alert"""
        if not await self._check_notification_preference(user_id, 'emission_alerts'):
            return False

        alerts = {
            'high_weekly': {
                'title': 'High Emissions Alert',
                'body': 'Your weekly emissions are 40% above your usual average.',
                'icon': 'warning'
            },
            'target_exceeded': {
                'title': 'Target Exceeded',
                'body': 'You\'ve exceeded your monthly emission target. Let\'s find ways to improve!',
                'icon': 'chart'
            },
            'improvement_opportunity': {
                'title': 'Improvement Opportunity',
                'body': 'Switch to eco-friendly routes to reduce emissions by 25%!',
                'icon': 'lightbulb'
            }
        }

        alert_config = alerts.get(alert_type, alerts['improvement_opportunity'])

        await self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.EMISSION_ALERT,
            title=alert_config['title'],
            body=alert_config['body'],
            icon=alert_config['icon'],
            data=data,
            priority=2,
            action_url="/analytics"
        )

        return True

    async def get_user_notifications(self, user_id: int, limit: int = 20, unread_only: bool = False) -> List[Dict]:
        """Get notifications for a user"""
        db = self.get_session()
        try:
            query = db.query(Notification).filter(Notification.user_id == user_id)

            if unread_only:
                query = query.filter(Notification.is_read == False)

            notifications = query.order_by(Notification.created_at.desc()).limit(limit).all()

            return [
                {
                    'id': n.id,
                    'type': n.type,
                    'title': n.title,
                    'body': n.body,
                    'data': json.loads(n.data) if n.data else None,
                    'is_read': n.is_read,
                    'created_at': n.created_at.isoformat(),
                    'priority': n.priority,
                    'action_url': n.action_url,
                    'icon': n.icon
                }
                for n in notifications
            ]

        finally:
            db.close()

    async def mark_as_read(self, notification_id: int) -> bool:
        """Mark notification as read"""
        db = self.get_session()
        try:
            notification = db.query(Notification).filter(Notification.id == notification_id).first()
            if notification:
                notification.is_read = True
                db.commit()
                return True
            return False
        finally:
            db.close()

    async def update_preferences(self, user_id: int, preferences: Dict) -> bool:
        """Update user notification preferences"""
        db = self.get_session()
        try:
            # Check if preferences exist
            prefs = db.query(NotificationPreferences).filter(
                NotificationPreferences.user_id == user_id
            ).first()

            if not prefs:
                prefs = NotificationPreferences(user_id=user_id)
                db.add(prefs)

            # Update preferences
            for key, value in preferences.items():
                if hasattr(prefs, key):
                    setattr(prefs, key, value)

            prefs.updated_at = datetime.utcnow()
            db.commit()
            return True

        finally:
            db.close()

    async def get_preferences(self, user_id: int) -> Dict:
        """Get user notification preferences"""
        db = self.get_session()
        try:
            prefs = db.query(NotificationPreferences).filter(
                NotificationPreferences.user_id == user_id
            ).first()

            if not prefs:
                # Return default preferences
                return {
                    'eco_tips': True,
                    'trip_reminders': True,
                    'achievements': True,
                    'weekly_summary': True,
                    'route_suggestions': True,
                    'emission_alerts': True,
                    'social_updates': False,
                    'system_updates': True,
                    'quiet_hours_start': 22,
                    'quiet_hours_end': 7
                }

            return {
                'eco_tips': prefs.eco_tips,
                'trip_reminders': prefs.trip_reminders,
                'achievements': prefs.achievements,
                'weekly_summary': prefs.weekly_summary,
                'route_suggestions': prefs.route_suggestions,
                'emission_alerts': prefs.emission_alerts,
                'social_updates': prefs.social_updates,
                'system_updates': prefs.system_updates,
                'quiet_hours_start': prefs.quiet_hours_start,
                'quiet_hours_end': prefs.quiet_hours_end
            }

        finally:
            db.close()

    async def _check_notification_preference(self, user_id: int, pref_type: str) -> bool:
        """Check if user has enabled this notification type"""
        preferences = await self.get_preferences(user_id)
        return preferences.get(pref_type, True)

    async def _is_quiet_hours(self, user_id: int) -> bool:
        """Check if current time is within user's quiet hours"""
        preferences = await self.get_preferences(user_id)
        current_hour = datetime.now().hour
        start_hour = preferences.get('quiet_hours_start', 22)
        end_hour = preferences.get('quiet_hours_end', 7)

        if start_hour < end_hour:
            return start_hour <= current_hour <= end_hour
        else:
            # Quiet hours span midnight
            return current_hour >= start_hour or current_hour <= end_hour

    async def _get_wake_time(self, user_id: int) -> datetime:
        """Get user's wake time for scheduling notifications"""
        preferences = await self.get_preferences(user_id)
        wake_hour = preferences.get('quiet_hours_end', 7)

        tomorrow = datetime.now().replace(hour=wake_hour, minute=0, second=0, microsecond=0)
        if tomorrow <= datetime.now():
            tomorrow += timedelta(days=1)

        return tomorrow

    # Automated notification triggers
    async def trigger_daily_eco_tips(self):
        """Send daily eco tips to eligible users"""
        # This would be called by a scheduler
        db = self.get_session()
        try:
            # Get users who haven't received an eco tip in the last 24 hours
            yesterday = datetime.utcnow() - timedelta(days=1)

            # Simplified - in real implementation, you'd query users more intelligently
            eligible_users = [1, 2, 3, 4, 5]  # Sample user IDs

            for user_id in eligible_users:
                await self.send_eco_tip(user_id)
                await asyncio.sleep(0.1)  # Rate limiting

        finally:
            db.close()

    async def trigger_weekly_summaries(self):
        """Send weekly summaries to all users"""
        # This would be called weekly
        db = self.get_session()
        try:
            # Get all active users
            active_users = [1, 2, 3, 4, 5]  # Sample

            for user_id in active_users:
                # Calculate weekly summary (simplified)
                summary = {
                    'total_co2': 25.5,
                    'trips_count': 8,
                    'savings': 5.2,
                    'rank': 'top_25_percent'
                }
                await self.send_weekly_summary(user_id, summary)
                await asyncio.sleep(0.1)

        finally:
            db.close()