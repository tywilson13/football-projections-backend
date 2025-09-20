from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

class ESPNTeam(BaseModel):
    id: str
    team: Optional[Dict[str, Any]] = None  # Contains location, name, abbreviation, etc.
    score: Optional[str] = None
    
class ESPNVenue(BaseModel):
    id: str
    fullName: str
    address: Optional[Dict[str, Any]] = None

class ESPNGameStatus(BaseModel):
    clock: float
    displayClock: str
    period: int
    type: Dict[str, Any]  # Contains id, name, state, completed, description

class ESPNCompetition(BaseModel):
    id: str
    uid: str
    date: datetime
    attendance: Optional[int] = None
    neutralSite: Optional[bool] = False
    conferenceCompetition: Optional[bool] = False
    recent: Optional[bool] = False
    venue: ESPNVenue
    competitors: List[ESPNTeam]
    status: ESPNGameStatus

class ESPNGame(BaseModel):
    id: str
    uid: str
    date: datetime
    name: str
    shortName: Optional[str] = None
    season: Dict[str, Any]
    week: Dict[str, Any]
    competitions: List[ESPNCompetition]
    links: Optional[List[Dict[str, Any]]] = None

class ESPNScheduleResponse(BaseModel):
    leagues: List[Dict[str, Any]]
    season: Dict[str, Any]
    week: Dict[str, Any]
    events: List[ESPNGame]

class NFLGame(BaseModel):
    espn_id: str
    week: int
    season: int
    season_type: int
    home_team_id: str
    home_team_name: str
    home_team_abbr: str
    home_team_logo: Optional[str] = None
    away_team_id: str
    away_team_name: str
    away_team_abbr: str
    away_team_logo: Optional[str] = None
    game_date: datetime
    venue_name: str
    venue_city: str
    venue_state: str
    status: str
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    completed: bool = False
    neutral_site: bool = False

class NFLSchedule(BaseModel):
    week: int
    season: int
    season_type: int
    games: List[NFLGame]
    last_updated: datetime