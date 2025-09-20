import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from models.schedule import NFLSchedule

class ScheduleStorage:
    def __init__(self, storage_dir: str = "data"):
        self.storage_dir = storage_dir
        self.ensure_storage_dir()
    
    def ensure_storage_dir(self):
        """Create storage directory if it doesn't exist"""
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)
    
    def get_cache_key(self, season: int, season_type: int, week: int) -> str:
        """Generate cache key for schedule data"""
        return f"schedule_{season}_{season_type}_{week}.json"
    
    def get_cache_path(self, season: int, season_type: int, week: int) -> str:
        """Get full path to cache file"""
        cache_key = self.get_cache_key(season, season_type, week)
        return os.path.join(self.storage_dir, cache_key)
    
    def save_schedule(self, schedule: NFLSchedule) -> bool:
        """Save schedule data to file"""
        try:
            cache_path = self.get_cache_path(schedule.season, schedule.season_type, schedule.week)
            
            # Convert to dict for JSON serialization
            schedule_data = schedule.dict()
            
            # Convert datetime objects to ISO format strings
            schedule_data['last_updated'] = schedule.last_updated.isoformat()
            for game in schedule_data['games']:
                game['game_date'] = datetime.fromisoformat(game['game_date'].replace('Z', '+00:00')).isoformat() if isinstance(game['game_date'], str) else game['game_date'].isoformat()
            
            with open(cache_path, 'w') as f:
                json.dump(schedule_data, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error saving schedule: {e}")
            return False
    
    def load_schedule(self, season: int, season_type: int, week: int) -> Optional[NFLSchedule]:
        """Load schedule data from file"""
        try:
            cache_path = self.get_cache_path(season, season_type, week)
            
            if not os.path.exists(cache_path):
                return None
            
            with open(cache_path, 'r') as f:
                schedule_data = json.load(f)
            
            # Convert ISO format strings back to datetime objects
            schedule_data['last_updated'] = datetime.fromisoformat(schedule_data['last_updated'])
            for game in schedule_data['games']:
                game['game_date'] = datetime.fromisoformat(game['game_date'])
            
            return NFLSchedule(**schedule_data)
            
        except Exception as e:
            print(f"Error loading schedule: {e}")
            return None
    
    def is_cache_valid(self, season: int, season_type: int, week: int, max_age_hours: int = 6) -> bool:
        """Check if cached data is still valid"""
        try:
            cache_path = self.get_cache_path(season, season_type, week)
            
            if not os.path.exists(cache_path):
                return False
            
            # Check file modification time
            file_modified = datetime.fromtimestamp(os.path.getmtime(cache_path))
            max_age = timedelta(hours=max_age_hours)
            
            return datetime.now() - file_modified < max_age
            
        except Exception:
            return False
    
    def get_or_fetch_schedule(self, season: int, season_type: int, week: int, 
                             fetch_func, force_refresh: bool = False) -> Optional[NFLSchedule]:
        """Get schedule from cache or fetch fresh data"""
        
        # Check cache first (unless force refresh)
        if not force_refresh and self.is_cache_valid(season, season_type, week):
            cached_schedule = self.load_schedule(season, season_type, week)
            if cached_schedule:
                return cached_schedule
        
        # Fetch fresh data
        fresh_schedule = fetch_func(season_type, week)
        if fresh_schedule:
            self.save_schedule(fresh_schedule)
            return fresh_schedule
        
        # Fallback to cached data even if expired
        return self.load_schedule(season, season_type, week)
    
    def list_cached_schedules(self) -> list:
        """List all cached schedule files"""
        try:
            if not os.path.exists(self.storage_dir):
                return []
            
            files = [f for f in os.listdir(self.storage_dir) if f.startswith('schedule_') and f.endswith('.json')]
            return files
            
        except Exception:
            return []
    
    def clear_cache(self, season: Optional[int] = None, season_type: Optional[int] = None, 
                   week: Optional[int] = None) -> int:
        """Clear cache files. If parameters provided, only clear matching files"""
        try:
            if not os.path.exists(self.storage_dir):
                return 0
            
            files_removed = 0
            for filename in os.listdir(self.storage_dir):
                if not filename.startswith('schedule_') or not filename.endswith('.json'):
                    continue
                
                # Parse filename to check if it matches filters
                if season or season_type or week:
                    parts = filename.replace('schedule_', '').replace('.json', '').split('_')
                    if len(parts) != 3:
                        continue
                    
                    file_season, file_season_type, file_week = map(int, parts)
                    
                    if season and file_season != season:
                        continue
                    if season_type and file_season_type != season_type:
                        continue
                    if week and file_week != week:
                        continue
                
                # Remove the file
                file_path = os.path.join(self.storage_dir, filename)
                os.remove(file_path)
                files_removed += 1
            
            return files_removed
            
        except Exception as e:
            print(f"Error clearing cache: {e}")
            return 0