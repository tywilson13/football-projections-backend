#!/usr/bin/env python3
"""
Exploration script for nfl-data-py package
This script will help us understand what data is available for modeling
"""

def explore_nfl_data_py():
    """Explore the capabilities of nfl-data-py package"""
    try:
        import nfl_data_py as nfl
        print("✅ Successfully imported nfl-data-py")
        print(f"📦 Package version: {nfl.__version__ if hasattr(nfl, '__version__') else 'Unknown'}")
        print()
        
        # Check available functions
        print("🔍 Available functions in nfl-data-py:")
        functions = [attr for attr in dir(nfl) if not attr.startswith('_')]
        for func in functions:
            print(f"  - {func}")
        print()
        
        # Try to get sample data to understand structure
        print("📊 Exploring data types:")
        
        # 1. Game data
        try:
            print("\n1. Games data (pbp - play by play):")
            # Get small sample - just 1 week
            pbp_sample = nfl.import_pbp_data([2023], weeks=[1])
            if not pbp_sample.empty:
                print(f"   Shape: {pbp_sample.shape}")
                print(f"   Columns: {list(pbp_sample.columns[:10])}...")  # First 10 columns
                print(f"   Sample data types: {pbp_sample.dtypes.head()}")
            else:
                print("   No data returned")
        except Exception as e:
            print(f"   Error loading pbp data: {e}")
        
        # 2. Schedule data
        try:
            print("\n2. Schedule data:")
            schedule_sample = nfl.import_schedules([2023])
            if not schedule_sample.empty:
                print(f"   Shape: {schedule_sample.shape}")
                print(f"   Columns: {list(schedule_sample.columns)}")
                print(f"   Sample row:\n{schedule_sample.iloc[0].to_dict()}")
            else:
                print("   No data returned")
        except Exception as e:
            print(f"   Error loading schedule data: {e}")
        
        # 3. Team info
        try:
            print("\n3. Team info:")
            teams = nfl.import_team_desc()
            if not teams.empty:
                print(f"   Shape: {teams.shape}")
                print(f"   Columns: {list(teams.columns)}")
                print(f"   Sample teams:\n{teams[['team_abbr', 'team_name', 'team_conf']].head()}")
            else:
                print("   No data returned")
        except Exception as e:
            print(f"   Error loading team data: {e}")
        
        # 4. Weekly data
        try:
            print("\n4. Weekly data:")
            weekly_sample = nfl.import_weekly_data([2023], weeks=[1])
            if not weekly_sample.empty:
                print(f"   Shape: {weekly_sample.shape}")
                print(f"   Columns: {list(weekly_sample.columns[:15])}...")  # First 15 columns
                print(f"   Sample data types: {weekly_sample.dtypes.head()}")
            else:
                print("   No data returned")
        except Exception as e:
            print(f"   Error loading weekly data: {e}")
        
        # 5. Seasonal data
        try:
            print("\n5. Seasonal data:")
            seasonal_sample = nfl.import_seasonal_data([2023])
            if not seasonal_sample.empty:
                print(f"   Shape: {seasonal_sample.shape}")
                print(f"   Columns: {list(seasonal_sample.columns[:15])}...")  # First 15 columns
                print(f"   Sample data types: {seasonal_sample.dtypes.head()}")
            else:
                print("   No data returned")
        except Exception as e:
            print(f"   Error loading seasonal data: {e}")
        
        print("\n🎯 Data modeling opportunities:")
        print("   - Play-by-play data for detailed game analysis")
        print("   - Schedule data for game predictions")
        print("   - Weekly/Seasonal stats for team performance modeling")
        print("   - Team info for consistent team identification")
        
        return True
        
    except ImportError as e:
        print(f"❌ Could not import nfl-data-py: {e}")
        print("💡 Try installing with: pip install nfl-data-py")
        return False
    except Exception as e:
        print(f"❌ Error exploring nfl-data-py: {e}")
        return False

if __name__ == "__main__":
    print("🏈 NFL Data Exploration")
    print("=" * 50)
    
    success = explore_nfl_data_py()
    
    if success:
        print("\n✅ Exploration completed successfully!")
        print("\n💡 Next steps:")
        print("   1. Choose which data types to focus on for modeling")
        print("   2. Create data loading/preprocessing scripts")
        print("   3. Design machine learning models for predictions")
        print("   4. Integrate with existing betting calculator")
    else:
        print("\n❌ Exploration failed. Check package installation.")