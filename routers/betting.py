from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict

router = APIRouter()

class BetSelection(BaseModel):
    game_id: str
    bet_type: str
    selection: str

class RoundRobinBet(BaseModel):
    selections: List[BetSelection]
    stake: float

class BetCalculation(BaseModel):
    total_combinations: int
    stake_per_combination: float
    potential_payout: float
    potential_profit: float

@router.post("/betting/calculate-round-robin", response_model=BetCalculation)
async def calculate_round_robin(bet: RoundRobinBet):
    if len(bet.selections) < 2:
        raise HTTPException(status_code=400, detail="Round robin requires at least 2 selections")
    
    return BetCalculation(
        total_combinations=0,
        stake_per_combination=0.0,
        potential_payout=0.0,
        potential_profit=0.0
    )

@router.get("/betting/odds/{game_id}")
async def get_game_odds(game_id: str):
    return {"message": "Odds endpoint placeholder"}