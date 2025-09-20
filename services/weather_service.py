"""
Weather Service for NFL Games
Provides historical weather data from nfl-data-py and forecast data from weather APIs
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
import os
from dataclasses import dataclass
import nfl_data_py as nfl
import concurrent.futures
import threading

@dataclass
class WeatherData:
    """Weather data structure for NFL games"""
    temperature: Optional[float] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[str] = None
    conditions: Optional[str] = None
    humidity: Optional[float] = None
    precipitation: Optional[float] = None
    roof_type: Optional[str] = None
    is_forecast: bool = False
    forecast_confidence: Optional[str] = None

class WeatherService:
    """Service for fetching and managing weather data for NFL games"""
    
    def __init__(self):
        # Stadium coordinates for weather API calls
        self.stadium_locations = {
            'State Farm Stadium': {'city': 'Glendale', 'state': 'AZ', 'lat': 33.5276, 'lon': -112.2626},
            'Mercedes-Benz Stadium': {'city': 'Atlanta', 'state': 'GA', 'lat': 33.7553, 'lon': -84.4006},
            'M&T Bank Stadium': {'city': 'Baltimore', 'state': 'MD', 'lat': 39.2780, 'lon': -76.6227},
            'Highmark Stadium': {'city': 'Orchard Park', 'state': 'NY', 'lat': 42.7738, 'lon': -78.7870},
            'Bank of America Stadium': {'city': 'Charlotte', 'state': 'NC', 'lat': 35.2258, 'lon': -80.8553},
            'Soldier Field': {'city': 'Chicago', 'state': 'IL', 'lat': 41.8623, 'lon': -87.6167},
            'Paycor Stadium': {'city': 'Cincinnati', 'state': 'OH', 'lat': 39.0955, 'lon': -84.5161},
            'FirstEnergy Stadium': {'city': 'Cleveland', 'state': 'OH', 'lat': 41.5061, 'lon': -81.6995},
            'AT&T Stadium': {'city': 'Arlington', 'state': 'TX', 'lat': 32.7473, 'lon': -97.0945},
            'Empower Field at Mile High': {'city': 'Denver', 'state': 'CO', 'lat': 39.7439, 'lon': -105.0201},
            'Ford Field': {'city': 'Detroit', 'state': 'MI', 'lat': 42.3400, 'lon': -83.0456},
            'Lambeau Field': {'city': 'Green Bay', 'state': 'WI', 'lat': 44.5013, 'lon': -88.0622},
            'NRG Stadium': {'city': 'Houston', 'state': 'TX', 'lat': 29.6847, 'lon': -95.4107},
            'Lucas Oil Stadium': {'city': 'Indianapolis', 'state': 'IN', 'lat': 39.7601, 'lon': -86.1639},
            'TIAA Bank Field': {'city': 'Jacksonville', 'state': 'FL', 'lat': 30.3240, 'lon': -81.6374},
            'TIAA Bank Stadium': {'city': 'Jacksonville', 'state': 'FL', 'lat': 30.3240, 'lon': -81.6374},
            'GEHA Field at Arrowhead Stadium': {'city': 'Kansas City', 'state': 'MO', 'lat': 39.0489, 'lon': -94.4839},
            'Allegiant Stadium': {'city': 'Las Vegas', 'state': 'NV', 'lat': 36.0909, 'lon': -115.1833},
            'SoFi Stadium': {'city': 'Los Angeles', 'state': 'CA', 'lat': 33.9535, 'lon': -118.3392},
            'Hard Rock Stadium': {'city': 'Miami Gardens', 'state': 'FL', 'lat': 25.9580, 'lon': -80.2389},
            'U.S. Bank Stadium': {'city': 'Minneapolis', 'state': 'MN', 'lat': 44.9740, 'lon': -93.2277},
            'Gillette Stadium': {'city': 'Foxborough', 'state': 'MA', 'lat': 42.0909, 'lon': -71.2643},
            'Caesars Superdome': {'city': 'New Orleans', 'state': 'LA', 'lat': 29.9511, 'lon': -90.0812},
            'MetLife Stadium': {'city': 'East Rutherford', 'state': 'NJ', 'lat': 40.8135, 'lon': -74.0745},
            'Lincoln Financial Field': {'city': 'Philadelphia', 'state': 'PA', 'lat': 39.9008, 'lon': -75.1675},
            'Heinz Field': {'city': 'Pittsburgh', 'state': 'PA', 'lat': 40.4468, 'lon': -80.0158},
            'Levi\'s Stadium': {'city': 'Santa Clara', 'state': 'CA', 'lat': 37.4032, 'lon': -121.9698},
            'Lumen Field': {'city': 'Seattle', 'state': 'WA', 'lat': 47.5952, 'lon': -122.3316},
            'Raymond James Stadium': {'city': 'Tampa', 'state': 'FL', 'lat': 27.9759, 'lon': -82.5033},
            'Nissan Stadium': {'city': 'Nashville', 'state': 'TN', 'lat': 36.1665, 'lon': -86.7713},
            'FedExField': {'city': 'Landover', 'state': 'MD', 'lat': 38.9076, 'lon': -76.8645},
            'Commanders Field': {'city': 'Landover', 'state': 'MD', 'lat': 38.9076, 'lon': -76.8645},
            'Cleveland Browns Stadium': {'city': 'Cleveland', 'state': 'OH', 'lat': 41.5061, 'lon': -81.6995}
        }
        
        # Using Open Meteo API (free, no API key required)
        print("🌤️ Using Open Meteo API for weather forecasts")
        
        # Team information mapping
        self.team_info = {
            'ARI': {'name': 'Arizona Cardinals', 'city': 'Arizona', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/ari.png'},
            'ATL': {'name': 'Atlanta Falcons', 'city': 'Atlanta', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/atl.png'},
            'BAL': {'name': 'Baltimore Ravens', 'city': 'Baltimore', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/bal.png'},
            'BUF': {'name': 'Buffalo Bills', 'city': 'Buffalo', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/buf.png'},
            'CAR': {'name': 'Carolina Panthers', 'city': 'Carolina', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/car.png'},
            'CHI': {'name': 'Chicago Bears', 'city': 'Chicago', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/chi.png'},
            'CIN': {'name': 'Cincinnati Bengals', 'city': 'Cincinnati', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/cin.png'},
            'CLE': {'name': 'Cleveland Browns', 'city': 'Cleveland', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/cle.png'},
            'DAL': {'name': 'Dallas Cowboys', 'city': 'Dallas', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/dal.png'},
            'DEN': {'name': 'Denver Broncos', 'city': 'Denver', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/den.png'},
            'DET': {'name': 'Detroit Lions', 'city': 'Detroit', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/det.png'},
            'GB': {'name': 'Green Bay Packers', 'city': 'Green Bay', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/gb.png'},
            'HOU': {'name': 'Houston Texans', 'city': 'Houston', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/hou.png'},
            'IND': {'name': 'Indianapolis Colts', 'city': 'Indianapolis', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/ind.png'},
            'JAX': {'name': 'Jacksonville Jaguars', 'city': 'Jacksonville', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/jax.png'},
            'KC': {'name': 'Kansas City Chiefs', 'city': 'Kansas City', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/kc.png'},
            'LV': {'name': 'Las Vegas Raiders', 'city': 'Las Vegas', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/lv.png'},
            'LAC': {'name': 'Los Angeles Chargers', 'city': 'Los Angeles', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/lac.png'},
            'LA': {'name': 'Los Angeles Rams', 'city': 'Los Angeles', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/lar.png'},
            'MIA': {'name': 'Miami Dolphins', 'city': 'Miami', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/mia.png'},
            'MIN': {'name': 'Minnesota Vikings', 'city': 'Minnesota', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/min.png'},
            'NE': {'name': 'New England Patriots', 'city': 'New England', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/ne.png'},
            'NO': {'name': 'New Orleans Saints', 'city': 'New Orleans', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/no.png'},
            'NYG': {'name': 'New York Giants', 'city': 'New York', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/nyg.png'},
            'NYJ': {'name': 'New York Jets', 'city': 'New York', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/nyj.png'},
            'PHI': {'name': 'Philadelphia Eagles', 'city': 'Philadelphia', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/phi.png'},
            'PIT': {'name': 'Pittsburgh Steelers', 'city': 'Pittsburgh', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/pit.png'},
            'SF': {'name': 'San Francisco 49ers', 'city': 'San Francisco', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/sf.png'},
            'SEA': {'name': 'Seattle Seahawks', 'city': 'Seattle', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/sea.png'},
            'TB': {'name': 'Tampa Bay Buccaneers', 'city': 'Tampa Bay', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/tb.png'},
            'TEN': {'name': 'Tennessee Titans', 'city': 'Tennessee', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/ten.png'},
            'WAS': {'name': 'Washington Commanders', 'city': 'Washington', 'logo': 'https://a.espncdn.com/i/teamlogos/nfl/500/was.png'}
        }
    
    def get_historical_weather(self, season: int, week: int = None) -> Dict[str, WeatherData]:
        """
        Get historical weather data from nfl-data-py for completed games
        """
        def clean_value(value):
            """Clean NaN values for JSON serialization"""
            if pd.isna(value) or value != value:  # Check for NaN
                return None
            return value
        
        try:
            # Load schedule data with weather info
            schedule = nfl.import_schedules([season])
            
            if week:
                schedule = schedule[schedule['week'] == week]
            
            # Filter to completed games only
            completed_games = schedule[
                (schedule['home_score'].notna()) & 
                (schedule['away_score'].notna())
            ].copy()
            
            weather_data = {}
            
            for _, game in completed_games.iterrows():
                game_id = f"{game['away_team']}_at_{game['home_team']}_{game['gameday']}"
                
                # Extract weather info from the schedule or load detailed pbp data
                weather_info = WeatherData()
                
                # Get basic info from schedule
                if 'temp' in game and pd.notna(game['temp']):
                    cleaned_temp = clean_value(game['temp'])
                    if cleaned_temp is not None:
                        weather_info.temperature = float(cleaned_temp)
                
                if 'wind' in game and pd.notna(game['wind']):
                    cleaned_wind = clean_value(game['wind'])
                    if cleaned_wind is not None:
                        weather_info.wind_speed = float(cleaned_wind)
                
                if 'roof' in game and pd.notna(game['roof']):
                    weather_info.roof_type = str(game['roof'])
                
                # Try to get detailed weather from play-by-play if available
                try:
                    pbp_game = nfl.import_pbp_data([season])
                    game_pbp = pbp_game[pbp_game['game_id'].str.contains(f"{season}.*{game['home_team']}", na=False)]
                    
                    if not game_pbp.empty:
                        first_play = game_pbp.iloc[0]
                        
                        if 'weather' in first_play and pd.notna(first_play['weather']):
                            weather_info.conditions = str(first_play['weather'])
                        
                        if 'temp' in first_play and pd.notna(first_play['temp']) and not weather_info.temperature:
                            cleaned_temp = clean_value(first_play['temp'])
                            if cleaned_temp is not None:
                                weather_info.temperature = float(cleaned_temp)
                        
                        if 'wind' in first_play and pd.notna(first_play['wind']) and not weather_info.wind_speed:
                            cleaned_wind = clean_value(first_play['wind'])
                            if cleaned_wind is not None:
                                weather_info.wind_speed = float(cleaned_wind)
                            
                except Exception as e:
                    print(f"Could not load detailed weather for {game_id}: {e}")
                
                weather_data[game_id] = weather_info
            
            return weather_data
            
        except Exception as e:
            print(f"Error fetching historical weather: {e}")
            return {}
    
    def get_weather_forecast(self, stadium_name: str, game_date: datetime) -> WeatherData:
        """
        Get weather forecast for upcoming games using Open Meteo API (free, no API key)
        """
        if stadium_name not in self.stadium_locations:
            print(f"Stadium location not found: {stadium_name}")
            return self._get_fallback_forecast(stadium_name, game_date)
        
        location = self.stadium_locations[stadium_name]
        
        try:
            # Use Open Meteo API for forecasts
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                'latitude': location['lat'],
                'longitude': location['lon'],
                'daily': 'temperature_2m_mean,precipitation_sum,wind_speed_10m_max,weather_code',
                'temperature_unit': 'fahrenheit',
                'wind_speed_unit': 'mph',
                'precipitation_unit': 'inch',
                'timezone': 'America/New_York',
                'start_date': game_date.strftime('%Y-%m-%d'),
                'end_date': game_date.strftime('%Y-%m-%d')
            }
            
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            # Parse forecast data
            if 'daily' not in data or not data['daily'].get('time'):
                print(f"No forecast data found for {game_date}")
                return self._get_fallback_forecast(stadium_name, game_date)
            
            daily_data = data['daily']
            
            # Map weather codes to conditions (WMO weather codes)
            weather_code = daily_data.get('weather_code', [0])[0] if daily_data.get('weather_code') else 0
            conditions = self._get_weather_condition_from_code(weather_code)
            
            weather_data = WeatherData(
                temperature=daily_data.get('temperature_2m_mean', [None])[0],
                wind_speed=daily_data.get('wind_speed_10m_max', [None])[0],
                conditions=conditions,
                precipitation=daily_data.get('precipitation_sum', [0])[0],
                is_forecast=True,
                forecast_confidence="high"
            )
            
            return weather_data
            
        except Exception as e:
            print(f"Error fetching weather forecast from Open Meteo: {e}")
            return self._get_fallback_forecast(stadium_name, game_date)
    
    def _get_weather_condition_from_code(self, code: int) -> str:
        """
        Convert WMO weather codes to readable conditions
        """
        code_map = {
            0: "Clear sky",
            1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
            45: "Fog", 48: "Depositing rime fog",
            51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
            56: "Light freezing drizzle", 57: "Dense freezing drizzle",
            61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
            66: "Light freezing rain", 67: "Heavy freezing rain",
            71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
            77: "Snow grains",
            80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
            85: "Slight snow showers", 86: "Heavy snow showers",
            95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
        }
        return code_map.get(code, "Unknown")
    
    def _get_fallback_forecast(self, stadium_name: str, game_date: datetime) -> WeatherData:
        """
        Provide reasonable weather estimates when API is unavailable
        """
        # Simple seasonal estimates based on location and time of year
        month = game_date.month
        
        # Default values
        temp = 65.0
        wind = 8.0
        conditions = "Partly cloudy"
        
        # Adjust for season and location
        if stadium_name in ['Lambeau Field', 'Soldier Field', 'FirstEnergy Stadium']:
            # Cold weather cities
            if month in [12, 1, 2]:
                temp = 28.0
                conditions = "Cold"
            elif month in [11, 3]:
                temp = 42.0
        elif stadium_name in ['Hard Rock Stadium', 'Raymond James Stadium']:
            # Warm weather cities
            temp = 78.0 if month in [12, 1, 2] else 85.0
            conditions = "Sunny"
        
        # Dome games
        dome_stadiums = ['Mercedes-Benz Stadium', 'AT&T Stadium', 'Ford Field', 'NRG Stadium', 
                        'Lucas Oil Stadium', 'Caesars Superdome', 'U.S. Bank Stadium', 'Allegiant Stadium']
        if stadium_name in dome_stadiums:
            return WeatherData(
                temperature=72.0,
                wind_speed=0.0,
                conditions="Controlled climate",
                roof_type="dome",
                is_forecast=True,
                forecast_confidence="high"
            )
        
        return WeatherData(
            temperature=temp,
            wind_speed=wind,
            conditions=conditions,
            roof_type="outdoors",
            is_forecast=True,
            forecast_confidence="medium"
        )
    
    def determine_current_week(self, season: int) -> int:
        """
        Determine the current or upcoming NFL week based on game completion
        """
        try:
            schedule = nfl.import_schedules([season])
            
            # Check each week to find the first with incomplete games
            for week in sorted(schedule['week'].unique()):
                week_games = schedule[schedule['week'] == week]
                completed_games = week_games['home_score'].notna().sum()
                total_games = len(week_games)
                
                # If any games are incomplete, this is the current week
                if completed_games < total_games:
                    return int(week)
            
            # If all games are complete, return the last week
            return int(schedule['week'].max())
            
        except Exception as e:
            print(f"Error determining current week: {e}")
            # Default to a reasonable week based on date
            month = datetime.now().month
            if month in [8, 9]:
                return 1  # Early season
            elif month in [10, 11]:
                return 8  # Mid season
            elif month in [12, 1]:
                return 15  # Late season
            else:
                return 1  # Off season default
    
    def get_enhanced_schedule_with_weather(self, season: int, week: int = None) -> List[Dict[str, Any]]:
        """
        Get schedule data enhanced with weather information
        """
        try:
            # If no week specified, use current week
            if week is None:
                week = self.determine_current_week(season)
            
            schedule = nfl.import_schedules([season])
            week_schedule = schedule[schedule['week'] == week].copy()
            
            enhanced_games = []
            
            # Helper function to clean NaN values
            def clean_value(value):
                if pd.isna(value) or value != value:  # Check for NaN
                    return None
                return value
            
            # Pre-fetch historical weather once for all completed games
            historical_weather = {}
            completed_games = week_schedule[week_schedule['home_score'].notna()]
            if not completed_games.empty:
                historical_weather = self.get_historical_weather(season, week)
            
            # Collect unique stadium/date combinations for upcoming games to batch forecast calls
            forecast_requests = {}
            upcoming_games = week_schedule[week_schedule['home_score'].isna()]
            
            for _, game in upcoming_games.iterrows():
                stadium_name = game.get('stadium', '')
                game_date = pd.to_datetime(game['gameday'])
                forecast_key = f"{stadium_name}_{game_date.strftime('%Y-%m-%d')}"
                
                if forecast_key not in forecast_requests:
                    forecast_requests[forecast_key] = {
                        'stadium_name': stadium_name,
                        'game_date': game_date
                    }
            
            # Batch fetch all weather forecasts in parallel
            weather_forecasts = {}
            if forecast_requests:
                def fetch_weather(forecast_key, request_data):
                    return forecast_key, self.get_weather_forecast(
                        request_data['stadium_name'], 
                        request_data['game_date']
                    )
                
                # Use ThreadPoolExecutor for concurrent API calls
                with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
                    future_to_key = {
                        executor.submit(fetch_weather, forecast_key, request_data): forecast_key
                        for forecast_key, request_data in forecast_requests.items()
                    }
                    
                    for future in concurrent.futures.as_completed(future_to_key):
                        try:
                            forecast_key, weather_data = future.result()
                            weather_forecasts[forecast_key] = weather_data
                        except Exception as e:
                            forecast_key = future_to_key[future]
                            print(f"Error fetching weather for {forecast_key}: {e}")
                            # Use fallback data for failed requests
                            stadium_name = forecast_requests[forecast_key]['stadium_name']
                            game_date = forecast_requests[forecast_key]['game_date']
                            weather_forecasts[forecast_key] = self._get_fallback_forecast(stadium_name, game_date)
                
            # Process all games
            for _, game in week_schedule.iterrows():
                # Get team information
                away_team_abbr = str(game['away_team'])
                home_team_abbr = str(game['home_team'])
                away_team_info = self.team_info.get(away_team_abbr, {'name': away_team_abbr, 'city': away_team_abbr, 'logo': ''})
                home_team_info = self.team_info.get(home_team_abbr, {'name': home_team_abbr, 'city': home_team_abbr, 'logo': ''})
                
                game_dict = {
                    'game_id': game.get('game_id', ''),
                    'season': int(game['season']),
                    'week': int(game['week']),
                    'gameday': str(game['gameday']),
                    'weekday': game.get('weekday', ''),
                    'gametime': game.get('gametime', ''),
                    'away_team': away_team_abbr,
                    'away_team_name': away_team_info['name'],
                    'away_team_abbr': away_team_abbr,
                    'away_team_logo': away_team_info['logo'],
                    'home_team': home_team_abbr,
                    'home_team_name': home_team_info['name'], 
                    'home_team_abbr': home_team_abbr,
                    'home_team_logo': home_team_info['logo'],
                    'away_score': clean_value(game.get('away_score')),
                    'home_score': clean_value(game.get('home_score')),
                    'venue_name': game.get('stadium', ''),
                    'stadium': game.get('stadium', ''),
                    'surface': game.get('surface', ''),
                    'roof': game.get('roof', ''),
                    'temp': clean_value(game.get('temp')),
                    'wind': clean_value(game.get('wind')),
                    'spread_line': clean_value(game.get('spread_line')),
                    'total_line': clean_value(game.get('total_line')),
                    'div_game': bool(game.get('div_game', False)),
                    'status': 'Completed' if pd.notna(game.get('home_score')) else 'Scheduled'
                }
                
                # Add weather data
                game_date = pd.to_datetime(game['gameday'])
                is_completed = pd.notna(game.get('home_score'))
                
                if is_completed:
                    # Use pre-fetched historical weather
                    game_key = f"{game['away_team']}_at_{game['home_team']}_{game['gameday']}"
                    
                    if game_key in historical_weather:
                        weather = historical_weather[game_key]
                        game_dict['weather'] = {
                            'temperature': clean_value(weather.temperature),
                            'wind_speed': clean_value(weather.wind_speed),
                            'wind_direction': weather.wind_direction,
                            'conditions': weather.conditions,
                            'humidity': clean_value(weather.humidity),
                            'precipitation': clean_value(weather.precipitation),
                            'roof_type': weather.roof_type,
                            'is_forecast': False
                        }
                else:
                    # Use pre-fetched weather forecast
                    stadium_name = game.get('stadium', '')
                    forecast_key = f"{stadium_name}_{game_date.strftime('%Y-%m-%d')}"
                    forecast = weather_forecasts.get(forecast_key)
                    
                    if forecast:
                        game_dict['weather'] = {
                            'temperature': clean_value(forecast.temperature),
                            'wind_speed': clean_value(forecast.wind_speed),
                            'wind_direction': forecast.wind_direction,
                            'conditions': forecast.conditions,
                            'humidity': clean_value(forecast.humidity),
                            'precipitation': clean_value(forecast.precipitation),
                            'roof_type': forecast.roof_type,
                            'is_forecast': True,
                            'forecast_confidence': forecast.forecast_confidence
                        }
                
                enhanced_games.append(game_dict)
            
            return enhanced_games
            
        except Exception as e:
            print(f"Error getting enhanced schedule: {e}")
            return []
    
    def get_weather_impact_analysis(self, temperature: float, wind_speed: float, roof_type: str) -> Dict[str, str]:
        """
        Analyze weather impact on game totals and performance
        """
        impact = {
            'total_impact': 'neutral',
            'passing_impact': 'neutral',
            'kicking_impact': 'neutral',
            'summary': 'Normal conditions expected'
        }
        
        # Temperature impact
        if temperature is not None:
            if temperature < 32:
                impact['total_impact'] = 'under'
                impact['passing_impact'] = 'negative'
                impact['summary'] = 'Freezing temperatures may reduce offensive production'
            elif temperature > 90:
                impact['total_impact'] = 'under'
                impact['summary'] = 'Extreme heat may impact player performance'
        
        # Wind impact
        if wind_speed is not None:
            if wind_speed > 20:
                impact['total_impact'] = 'under'
                impact['passing_impact'] = 'negative'
                impact['kicking_impact'] = 'negative'
                impact['summary'] = 'Strong winds will significantly impact passing and kicking'
            elif wind_speed > 15:
                impact['passing_impact'] = 'negative'
                impact['kicking_impact'] = 'negative'
                impact['summary'] = 'Moderate winds may affect passing game and field goals'
        
        # Roof type
        if roof_type in ['dome', 'closed']:
            impact['total_impact'] = 'over'
            impact['passing_impact'] = 'positive'
            impact['summary'] = 'Indoor controlled conditions favor offensive production'
        
        return impact