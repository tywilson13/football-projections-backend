from fastapi import APIRouter, HTTPException
from models.game import WeekProjections, GameProjection, Team
from datetime import datetime
from typing import List

router = APIRouter()

@router.get("/projections/current", response_model=WeekProjections)
async def get_current_week_projections():
    sample_projections = WeekProjections(
        week=2,
        season=2024,
        updated_at=datetime.now(),
        games=[
            GameProjection(
                id="game_1",
                week=2,
                home_team=Team(name="Chiefs", abbreviation="KC", city="Kansas City"),
                away_team=Team(name="Bills", abbreviation="BUF", city="Buffalo"),
                game_time=datetime(2024, 9, 15, 13, 0),
                home_win_probability=0.58,
                away_win_probability=0.42,
                projected_home_score=24.5,
                projected_away_score=21.2,
                confidence=0.75
            ),
            GameProjection(
                id="game_2",
                week=2,
                home_team=Team(name="Cowboys", abbreviation="DAL", city="Dallas"),
                away_team=Team(name="Giants", abbreviation="NYG", city="New York"),
                game_time=datetime(2024, 9, 15, 16, 25),
                home_win_probability=0.67,
                away_win_probability=0.33,
                projected_home_score=27.8,
                projected_away_score=17.4,
                confidence=0.82
            )
        ]
    )
    return sample_projections

@router.get("/projections/week/{week}", response_model=WeekProjections)
async def get_week_projections(week: int):
    if week < 1 or week > 18:
        raise HTTPException(status_code=400, detail="Week must be between 1 and 18")
    
    return WeekProjections(
        week=week,
        season=2024,
        updated_at=datetime.now(),
        games=[]
    )