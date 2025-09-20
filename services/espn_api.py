import requests
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from models.schedule import NFLGame, NFLSchedule

class ESPNAPIService:
    BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_schedule(self, season_type: int = 2, week: int = 1) -> Optional[Dict[str, Any]]:
        """
        Fetch NFL schedule from ESPN API
        season_type: 1=preseason, 2=regular, 3=postseason
        week: week number
        """
        try:
            url = f"{self.BASE_URL}/scoreboard"
            params = {
                'seasontype': season_type,
                'week': week
            }
            
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except requests.RequestException as e:
            print(f"Error fetching ESPN data: {e}")
            return None
        except Exception as e:
            print(f"Error parsing ESPN data: {e}")
            return None
    
    def transform_to_nfl_schedule(self, espn_data: Dict[str, Any]) -> NFLSchedule:
        """Transform ESPN API response to our NFLSchedule format"""
        games = []
        
        for event in espn_data.get('events', []):
            competitions = event.get('competitions', [])
            if not competitions:
                continue
                
            competition = competitions[0]  # Take first competition
            competitors = competition.get('competitors', [])
            
            if len(competitors) < 2:
                continue
            
            # Find home and away teams
            home_team = None
            away_team = None
            
            for competitor in competitors:
                # In ESPN API, check homeAway field in competitor
                if competitor.get('homeAway') == 'home':
                    home_team = competitor
                elif competitor.get('homeAway') == 'away':
                    away_team = competitor
            
            # If homeAway not found, fallback to index
            if not home_team or not away_team:
                away_team = competitors[0] if len(competitors) > 0 else None
                home_team = competitors[1] if len(competitors) > 1 else None
            
            if not home_team or not away_team:
                continue
            
            # Extract team information from nested structure
            def extract_team_info(competitor):
                team_info = competitor.get('team', {})
                return {
                    'id': competitor.get('id', ''),
                    'name': team_info.get('displayName', 'Unknown Team'),
                    'abbreviation': team_info.get('abbreviation', 'UNK'),
                    'logo': team_info.get('logo', ''),
                    'location': team_info.get('location', ''),
                    'team_name': team_info.get('name', ''),
                    'score': competitor.get('score', '')
                }
            
            home_info = extract_team_info(home_team)
            away_info = extract_team_info(away_team)
            
            # Extract venue information
            venue = competition.get('venue', {})
            venue_address = venue.get('address', {})
            
            # Extract date
            game_date = datetime.fromisoformat(competition.get('date', '').replace('Z', '+00:00'))
            
            # Extract status
            status_info = competition.get('status', {})
            status_type = status_info.get('type', {})
            
            # Create NFLGame object
            nfl_game = NFLGame(
                espn_id=event.get('id', ''),
                week=event.get('week', {}).get('number', 1),
                season=event.get('season', {}).get('year', datetime.now().year),
                season_type=event.get('season', {}).get('type', 2),
                home_team_id=home_info['id'],
                home_team_name=home_info['name'],
                home_team_abbr=home_info['abbreviation'],
                home_team_logo=home_info['logo'],
                away_team_id=away_info['id'],
                away_team_name=away_info['name'],
                away_team_abbr=away_info['abbreviation'],
                away_team_logo=away_info['logo'],
                game_date=game_date,
                venue_name=venue.get('fullName', ''),
                venue_city=venue_address.get('city', ''),
                venue_state=venue_address.get('state', ''),
                status=status_type.get('name', 'Unknown'),
                home_score=int(home_info['score']) if home_info['score'] and home_info['score'].isdigit() else None,
                away_score=int(away_info['score']) if away_info['score'] and away_info['score'].isdigit() else None,
                completed=status_type.get('completed', False),
                neutral_site=competition.get('neutralSite', False)
            )
            
            games.append(nfl_game)
        
        return NFLSchedule(
            week=espn_data.get('week', {}).get('number', 1),
            season=espn_data.get('season', {}).get('year', datetime.now().year),
            season_type=espn_data.get('season', {}).get('type', 2),
            games=games,
            last_updated=datetime.now()
        )
    
    def get_nfl_schedule(self, season_type: int = 2, week: int = 1) -> Optional[NFLSchedule]:
        """Fetch and transform NFL schedule"""
        espn_data = self.fetch_schedule(season_type, week)
        if espn_data:
            return self.transform_to_nfl_schedule(espn_data)
        return None