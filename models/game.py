from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class Team(BaseModel):
    name: str
    abbreviation: str
    city: str

class GameProjection(BaseModel):
    id: str
    week: int
    home_team: Team
    away_team: Team
    game_time: datetime
    home_win_probability: float
    away_win_probability: float
    projected_home_score: float
    projected_away_score: float
    confidence: float

class WeekProjections(BaseModel):
    week: int
    season: int
    games: List[GameProjection]
    updated_at: datetime