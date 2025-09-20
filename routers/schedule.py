from fastapi import APIRouter, HTTPException, Query
from datetime import datetime
from typing import Optional, List, Dict, Any
from models.schedule import NFLSchedule
from services.espn_api import ESPNAPIService
from services.schedule_storage import ScheduleStorage
from services.weather_service import WeatherService

router = APIRouter()

# Initialize services
espn_service = ESPNAPIService()
storage = ScheduleStorage()
weather_service = WeatherService()

@router.get("/schedule/current")
async def get_current_schedule():
    """Get current week's NFL schedule with weather data"""
    current_date = datetime.now()
    current_year = current_date.year
    season_type = 2  # Regular season
    
    try:
        # Determine current week using weather service
        current_week = weather_service.determine_current_week(current_year)
        
        # Get enhanced schedule with weather
        enhanced_schedule = weather_service.get_enhanced_schedule_with_weather(
            season=current_year, 
            week=current_week
        )
        
        if not enhanced_schedule:
            raise HTTPException(status_code=404, detail="No schedule data available")
        
        return {
            "season": current_year,
            "season_type": season_type,
            "week": current_week,
            "games": enhanced_schedule,
            "total_games": len(enhanced_schedule)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching current schedule: {str(e)}")

@router.get("/schedule/{season}/{season_type}/{week}")
async def get_schedule(
    season: int,
    season_type: int,
    week: int,
    refresh: Optional[bool] = Query(False, description="Force refresh from ESPN API")
):
    """
    Get NFL schedule for specific season, season type, and week with weather data
    
    Args:
        season: Year (e.g., 2024)
        season_type: 1=preseason, 2=regular, 3=postseason
        week: Week number
        refresh: Force refresh from ESPN API
    """
    # Validate inputs
    if season < 2000 or season > datetime.now().year + 1:
        raise HTTPException(status_code=400, detail="Invalid season year")
    
    if season_type not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="Season type must be 1 (preseason), 2 (regular), or 3 (postseason)")
    
    if week < 1 or week > 22:  # NFL has max 18 regular season weeks, but playoffs can go longer
        raise HTTPException(status_code=400, detail="Week must be between 1 and 22")
    
    try:
        # Get enhanced schedule with weather data
        enhanced_schedule = weather_service.get_enhanced_schedule_with_weather(
            season=season, 
            week=week
        )
        
        if not enhanced_schedule:
            raise HTTPException(status_code=404, detail="No schedule data available for the specified parameters")
        
        return {
            "season": season,
            "season_type": season_type,
            "week": week,
            "games": enhanced_schedule,
            "total_games": len(enhanced_schedule)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching schedule: {str(e)}")

@router.get("/schedule/weeks/{season}/{season_type}")
async def get_available_weeks(season: int, season_type: int):
    """Get list of available weeks for a season and season type"""
    
    # This could be enhanced to check what's actually available
    if season_type == 1:  # Preseason
        weeks = list(range(1, 5))  # Typically 4 preseason weeks
    elif season_type == 2:  # Regular season
        weeks = list(range(1, 19))  # 18 regular season weeks
    elif season_type == 3:  # Postseason
        weeks = list(range(1, 6))  # Up to 5 playoff weeks
    else:
        raise HTTPException(status_code=400, detail="Invalid season type")
    
    return {"season": season, "season_type": season_type, "weeks": weeks}

@router.post("/schedule/refresh")
async def refresh_schedule_cache(
    season: Optional[int] = None,
    season_type: Optional[int] = None,
    week: Optional[int] = None
):
    """Clear and refresh schedule cache"""
    try:
        # Clear cache
        files_removed = storage.clear_cache(season, season_type, week)
        
        return {
            "message": "Cache cleared successfully",
            "files_removed": files_removed
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing cache: {str(e)}")

@router.get("/schedule/cache/status")
async def get_cache_status():
    """Get information about cached schedules"""
    try:
        cached_files = storage.list_cached_schedules()
        
        cache_info = []
        for filename in cached_files:
            # Parse filename to extract info
            parts = filename.replace('schedule_', '').replace('.json', '').split('_')
            if len(parts) == 3:
                season, season_type, week = map(int, parts)
                is_valid = storage.is_cache_valid(season, season_type, week)
                
                cache_info.append({
                    "season": season,
                    "season_type": season_type,
                    "week": week,
                    "filename": filename,
                    "is_valid": is_valid
                })
        
        return {
            "total_cached_files": len(cached_files),
            "cache_details": cache_info
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting cache status: {str(e)}")

@router.get("/schedule/weather/{season}/{week}")
async def get_weather_analysis(season: int, week: int):
    """Get detailed weather analysis for a specific week"""
    try:
        enhanced_schedule = weather_service.get_enhanced_schedule_with_weather(season, week)
        
        weather_analysis = []
        for game in enhanced_schedule:
            if 'weather' in game and game['weather']:
                weather = game['weather']
                
                # Get weather impact analysis
                impact = weather_service.get_weather_impact_analysis(
                    temperature=weather.get('temperature'),
                    wind_speed=weather.get('wind_speed'),
                    roof_type=weather.get('roof_type', 'outdoors')
                )
                
                weather_analysis.append({
                    'game': f"{game['away_team']} @ {game['home_team']}",
                    'gameday': game['gameday'],
                    'stadium': game.get('stadium', ''),
                    'weather': weather,
                    'impact_analysis': impact
                })
        
        return {
            "season": season,
            "week": week,
            "weather_analysis": weather_analysis,
            "total_games_analyzed": len(weather_analysis)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing weather: {str(e)}")

@router.get("/schedule/current-week/{season}")
async def get_current_week_number(season: int):
    """Get the current or upcoming week number for a season"""
    try:
        current_week = weather_service.determine_current_week(season)
        
        return {
            "season": season,
            "current_week": current_week,
            "determined_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error determining current week: {str(e)}")