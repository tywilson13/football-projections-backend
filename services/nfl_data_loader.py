"""
NFL Data Loading Service using nfl-data-py
Handles loading, caching, and preprocessing of NFL data for modeling
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import pickle
import json
from pathlib import Path

class NFLDataLoader:
    """Service for loading and managing NFL data from nfl-data-py"""
    
    def __init__(self, cache_dir: str = "data/nfl_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_duration = timedelta(hours=6)  # Cache for 6 hours
        
    def _is_cache_valid(self, cache_file: Path) -> bool:
        """Check if cache file is still valid"""
        if not cache_file.exists():
            return False
        
        file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
        return datetime.now() - file_time < self.cache_duration
    
    def _save_to_cache(self, data: pd.DataFrame, cache_file: Path):
        """Save DataFrame to cache"""
        data.to_parquet(cache_file, compression='gzip')
        print(f"💾 Cached data to {cache_file}")
    
    def _load_from_cache(self, cache_file: Path) -> pd.DataFrame:
        """Load DataFrame from cache"""
        print(f"📁 Loading cached data from {cache_file}")
        return pd.read_parquet(cache_file)
    
    def load_schedule_data(self, years: List[int], force_refresh: bool = False) -> pd.DataFrame:
        """Load NFL schedule data"""
        cache_file = self.cache_dir / f"schedules_{min(years)}_{max(years)}.parquet"
        
        if not force_refresh and self._is_cache_valid(cache_file):
            return self._load_from_cache(cache_file)
        
        try:
            import nfl_data_py as nfl
            print(f"📊 Loading schedule data for years: {years}")
            data = nfl.import_schedules(years)
            
            if not data.empty:
                self._save_to_cache(data, cache_file)
                print(f"✅ Loaded {len(data)} schedule records")
                return data
            else:
                print("❌ No schedule data returned")
                return pd.DataFrame()
                
        except ImportError:
            print("❌ nfl-data-py not installed. Run: pip install nfl-data-py")
            return pd.DataFrame()
        except Exception as e:
            print(f"❌ Error loading schedule data: {e}")
            return pd.DataFrame()
    
    def load_team_data(self, force_refresh: bool = False) -> pd.DataFrame:
        """Load NFL team information"""
        cache_file = self.cache_dir / "teams.parquet"
        
        if not force_refresh and self._is_cache_valid(cache_file):
            return self._load_from_cache(cache_file)
        
        try:
            import nfl_data_py as nfl
            print("📊 Loading team data")
            data = nfl.import_team_desc()
            
            if not data.empty:
                self._save_to_cache(data, cache_file)
                print(f"✅ Loaded {len(data)} team records")
                return data
            else:
                print("❌ No team data returned")
                return pd.DataFrame()
                
        except ImportError:
            print("❌ nfl-data-py not installed. Run: pip install nfl-data-py")
            return pd.DataFrame()
        except Exception as e:
            print(f"❌ Error loading team data: {e}")
            return pd.DataFrame()
    
    def load_seasonal_data(self, years: List[int], force_refresh: bool = False) -> pd.DataFrame:
        """Load NFL seasonal statistics"""
        cache_file = self.cache_dir / f"seasonal_{min(years)}_{max(years)}.parquet"
        
        if not force_refresh and self._is_cache_valid(cache_file):
            return self._load_from_cache(cache_file)
        
        try:
            import nfl_data_py as nfl
            print(f"📊 Loading seasonal data for years: {years}")
            data = nfl.import_seasonal_data(years)
            
            if not data.empty:
                self._save_to_cache(data, cache_file)
                print(f"✅ Loaded {len(data)} seasonal records")
                return data
            else:
                print("❌ No seasonal data returned")
                return pd.DataFrame()
                
        except ImportError:
            print("❌ nfl-data-py not installed. Run: pip install nfl-data-py")
            return pd.DataFrame()
        except Exception as e:
            print(f"❌ Error loading seasonal data: {e}")
            return pd.DataFrame()
    
    def load_weekly_data(self, years: List[int], weeks: Optional[List[int]] = None, 
                        force_refresh: bool = False) -> pd.DataFrame:
        """Load NFL weekly statistics"""
        weeks_str = f"_weeks_{'_'.join(map(str, weeks))}" if weeks else "_all_weeks"
        cache_file = self.cache_dir / f"weekly_{min(years)}_{max(years)}{weeks_str}.parquet"
        
        if not force_refresh and self._is_cache_valid(cache_file):
            return self._load_from_cache(cache_file)
        
        try:
            import nfl_data_py as nfl
            print(f"📊 Loading weekly data for years: {years}, weeks: {weeks or 'all'}")
            data = nfl.import_weekly_data(years, weeks=weeks)
            
            if not data.empty:
                self._save_to_cache(data, cache_file)
                print(f"✅ Loaded {len(data)} weekly records")
                return data
            else:
                print("❌ No weekly data returned")
                return pd.DataFrame()
                
        except ImportError:
            print("❌ nfl-data-py not installed. Run: pip install nfl-data-py")
            return pd.DataFrame()
        except Exception as e:
            print(f"❌ Error loading weekly data: {e}")
            return pd.DataFrame()
    
    def load_pbp_data(self, years: List[int], weeks: Optional[List[int]] = None,
                     force_refresh: bool = False) -> pd.DataFrame:
        """Load NFL play-by-play data (large dataset)"""
        weeks_str = f"_weeks_{'_'.join(map(str, weeks))}" if weeks else "_all_weeks"
        cache_file = self.cache_dir / f"pbp_{min(years)}_{max(years)}{weeks_str}.parquet"
        
        if not force_refresh and self._is_cache_valid(cache_file):
            return self._load_from_cache(cache_file)
        
        try:
            import nfl_data_py as nfl
            print(f"📊 Loading play-by-play data for years: {years}, weeks: {weeks or 'all'}")
            print("⚠️  Warning: This is a large dataset and may take several minutes to download")
            
            # Use memory optimization for large datasets
            data = nfl.import_pbp_data(years, weeks=weeks, downcast=True, cache=True)
            
            if not data.empty:
                self._save_to_cache(data, cache_file)
                print(f"✅ Loaded {len(data)} play-by-play records with {len(data.columns)} columns")
                return data
            else:
                print("❌ No play-by-play data returned")
                return pd.DataFrame()
                
        except ImportError:
            print("❌ nfl-data-py not installed. Run: pip install nfl-data-py")
            return pd.DataFrame()
        except Exception as e:
            print(f"❌ Error loading play-by-play data: {e}")
            return pd.DataFrame()
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary of available cached data"""
        summary = {
            "cache_directory": str(self.cache_dir),
            "cached_files": [],
            "total_cache_size_mb": 0
        }
        
        for file_path in self.cache_dir.glob("*.parquet"):
            file_size = file_path.stat().st_size / (1024 * 1024)  # MB
            file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            is_valid = self._is_cache_valid(file_path)
            
            summary["cached_files"].append({
                "filename": file_path.name,
                "size_mb": round(file_size, 2),
                "last_modified": file_time.isoformat(),
                "is_valid": is_valid
            })
            summary["total_cache_size_mb"] += file_size
        
        summary["total_cache_size_mb"] = round(summary["total_cache_size_mb"], 2)
        return summary
    
    def clear_cache(self, pattern: str = "*.parquet"):
        """Clear cached data files"""
        deleted_count = 0
        for file_path in self.cache_dir.glob(pattern):
            file_path.unlink()
            deleted_count += 1
            print(f"🗑️  Deleted {file_path.name}")
        
        print(f"✅ Cleared {deleted_count} cache files")
        return deleted_count

def create_sample_dataset():
    """Create a sample dataset for testing when nfl-data-py is available"""
    loader = NFLDataLoader()
    
    print("🏈 Creating sample NFL dataset")
    print("=" * 50)
    
    # Load recent data
    current_year = datetime.now().year
    years = [current_year - 1, current_year]  # Last 2 seasons
    
    # Load different data types
    schedule_data = loader.load_schedule_data(years)
    team_data = loader.load_team_data()
    seasonal_data = loader.load_seasonal_data(years)
    
    # Load sample weekly data (just first few weeks)
    weekly_data = loader.load_weekly_data(years, weeks=[1, 2, 3])
    
    print("\n📈 Data Summary:")
    summary = loader.get_data_summary()
    print(f"   Cache directory: {summary['cache_directory']}")
    print(f"   Total cache size: {summary['total_cache_size_mb']} MB")
    print(f"   Cached files: {len(summary['cached_files'])}")
    
    for file_info in summary['cached_files']:
        status = "✅ Valid" if file_info['is_valid'] else "❌ Expired"
        print(f"   - {file_info['filename']}: {file_info['size_mb']} MB {status}")
    
    return {
        'schedule': schedule_data,
        'teams': team_data,
        'seasonal': seasonal_data,
        'weekly': weekly_data,
        'summary': summary
    }

if __name__ == "__main__":
    # Test the data loader
    try:
        dataset = create_sample_dataset()
        print("\n🎯 Ready for data modeling!")
        print("   Next steps:")
        print("   1. Explore data structure and relationships")
        print("   2. Engineer features for prediction models")
        print("   3. Build baseline prediction models")
        print("   4. Integrate with betting calculator")
        
    except Exception as e:
        print(f"\n❌ Error creating sample dataset: {e}")
        print("💡 Make sure nfl-data-py is properly installed")