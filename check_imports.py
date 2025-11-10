#!/usr/bin/env python3
"""
Script to verify all imports in main.py are working correctly
"""

def check_imports():
    """Check all imports used in main.py"""
    print("Checking all imports from main.py...")

    try:
        # Standard library imports
        print("[OK] Standard library imports:")
        from datetime import datetime, timedelta
        from contextlib import asynccontextmanager
        import hashlib
        import math
        from typing import List, Optional
        print("  - datetime, contextlib, hashlib, math, typing [OK]")

        # Third-party package imports
        print("[OK] Third-party package imports:")
        from fastapi import FastAPI, HTTPException, Depends
        from fastapi.middleware.cors import CORSMiddleware
        print("  - fastapi [OK]")

        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker, Session
        print("  - sqlalchemy [OK]")

        from pydantic import BaseModel, EmailStr
        print("  - pydantic [OK]")

        import pandas as pd
        print("  - pandas [OK]")

        import uvicorn
        print("  - uvicorn [OK]")

        # Local module imports
        print("[OK] Local module imports:")
        from database_models import (
            Base, User, Vehicle, Trip, EmissionFactor, Recommendation,
            Notification, NotificationPreferences, Achievement, UserAchievement,
            Challenge, UserChallengeParticipation, UserStats, OffsetProject,
            EcoProduct, OffsetPurchase, ProductPurchase
        )
        print("  - database_models [OK]")

        from route_optimizer import RouteOptimizer, RouteOptimizationEndpoints
        print("  - route_optimizer [OK]")

        from notification_system import NotificationSystem, NotificationType
        print("  - notification_system [OK]")

        from social_system import SocialSystem
        print("  - social_system [OK]")

        from carbon_offset_marketplace import CarbonOffsetMarketplace
        print("  - carbon_offset_marketplace [OK]")

        print("\n[SUCCESS] All imports are working correctly!")
        print("[INFO] If your IDE shows import errors, try:")
        print("   1. Restart your IDE")
        print("   2. Select the correct Python interpreter: ./ecotrack_env/Scripts/python.exe")
        print("   3. Reload the window (Ctrl+Shift+P -> 'Developer: Reload Window')")

        return True

    except ImportError as e:
        print(f"[ERROR] Import error: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        return False

if __name__ == "__main__":
    check_imports()