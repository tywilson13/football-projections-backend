"""
NFL Predictions API Router
Provides endpoints for game predictions and model insights
"""

from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import asyncio
import os

# Import our prediction services
try:
    from services.nfl_data_loader import NFLDataLoader
    from services.feature_engineering import FeatureEngineer, engineer_features_pipeline
    from services.prediction_models import GamePredictor, create_prediction_pipeline
    NFL_DATA_AVAILABLE = True
except ImportError as e:
    print(f"Warning: NFL data services not available: {e}")
    NFL_DATA_AVAILABLE = False

router = APIRouter()

# Global instances (would be better as dependency injection in production)
data_loader = None
predictor = None
feature_engineer = None

if NFL_DATA_AVAILABLE:
    data_loader = NFLDataLoader()
    predictor = GamePredictor()
    feature_engineer = FeatureEngineer()

# Pydantic models for API responses
class GamePrediction(BaseModel):
    game_id: str
    home_team: str
    away_team: str
    home_win_probability: float
    predicted_spread: float
    predicted_total: float
    confidence: float
    model_version: str
    generated_at: datetime

class WeekPredictions(BaseModel):
    season: int
    season_type: int
    week: int
    games: List[GamePrediction]
    model_performance: Dict[str, float]
    generated_at: datetime

class ModelStatus(BaseModel):
    is_trained: bool
    last_training: Optional[datetime]
    feature_count: int
    model_version: str
    data_availability: bool

class PredictionInsights(BaseModel):
    best_bets: List[Dict[str, Any]]
    upset_alerts: List[Dict[str, Any]]
    high_confidence: List[Dict[str, Any]]
    betting_recommendations: List[Dict[str, Any]]

@router.get("/predictions/status", response_model=ModelStatus)
async def get_model_status():
    """Get current status of prediction models"""
    
    if not NFL_DATA_AVAILABLE:
        return ModelStatus(
            is_trained=False,
            last_training=None,
            feature_count=0,
            model_version="unavailable",
            data_availability=False
        )
    
    # Check if models are loaded
    is_trained = predictor.is_trained if predictor else False
    feature_count = len(predictor.feature_columns) if predictor and predictor.feature_columns else 0
    
    return ModelStatus(
        is_trained=is_trained,
        last_training=datetime.now() if is_trained else None,  # Would load from model metadata
        feature_count=feature_count,
        model_version="v1.0",
        data_availability=NFL_DATA_AVAILABLE
    )

@router.get("/predictions/week/{season}/{season_type}/{week}", response_model=WeekPredictions)
async def get_week_predictions(
    season: int,
    season_type: int,
    week: int,
    force_refresh: bool = Query(False, description="Force refresh of predictions")
):
    """Get predictions for all games in a specific week"""
    
    if not NFL_DATA_AVAILABLE:
        raise HTTPException(
            status_code=503, 
            detail="NFL data services not available. Please install nfl-data-py package."
        )
    
    try:
        # Validate inputs
        if season < 2000 or season > datetime.now().year + 1:
            raise HTTPException(status_code=400, detail="Invalid season year")
        
        if season_type not in [1, 2, 3]:
            raise HTTPException(status_code=400, detail="Season type must be 1 (preseason), 2 (regular), or 3 (postseason)")
        
        if week < 1 or week > 22:
            raise HTTPException(status_code=400, detail="Week must be between 1 and 22")
        
        # Load models if not already loaded
        if not predictor.is_trained:
            # Try to load existing models
            if not predictor.load_models():
                # Train new models if none exist
                print("🏋️ No trained models found, training new models...")
                await train_models_background()
        
        # Get schedule data for the week
        schedule_data = data_loader.load_schedule_data([season], force_refresh=force_refresh)
        if schedule_data.empty:
            raise HTTPException(status_code=404, detail="No schedule data available")
        
        # Filter to specific week
        week_games = schedule_data[
            (schedule_data['season'] == season) & 
            (schedule_data['season_type'] == season_type) & 
            (schedule_data['week'] == week)
        ]
        
        if week_games.empty:
            raise HTTPException(status_code=404, detail="No games found for specified week")
        
        # Load team features for predictions
        seasonal_data = data_loader.load_seasonal_data([season])
        weekly_data = data_loader.load_weekly_data([season], weeks=[week])
        
        # Engineer features
        team_features = feature_engineer.create_team_features(schedule_data, seasonal_data, weekly_data)
        
        # Make predictions
        predictions_df = predictor.predict_week(week_games, team_features)
        
        # Convert to API response format
        game_predictions = []
        for _, pred in predictions_df.iterrows():
            game_predictions.append(GamePrediction(
                game_id=pred['game_id'],
                home_team=pred['home_team'],
                away_team=pred['away_team'],
                home_win_probability=pred['home_win_probability'],
                predicted_spread=pred['predicted_spread'],
                predicted_total=pred['predicted_total'],
                confidence=pred['confidence'],
                model_version=pred['model_version'],
                generated_at=datetime.now()
            ))
        
        # Mock model performance (would be real metrics in production)
        model_performance = {
            "accuracy": 0.65,
            "mae_spread": 10.5,
            "mae_total": 8.2,
            "confidence": 0.72
        }
        
        return WeekPredictions(
            season=season,
            season_type=season_type,
            week=week,
            games=game_predictions,
            model_performance=model_performance,
            generated_at=datetime.now()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating predictions: {str(e)}")

@router.get("/predictions/game/{home_team}/{away_team}", response_model=GamePrediction)
async def get_game_prediction(
    home_team: str,
    away_team: str,
    season: int = Query(datetime.now().year, description="Season year"),
    week: int = Query(1, description="Week number")
):
    """Get prediction for a specific matchup"""
    
    if not NFL_DATA_AVAILABLE:
        raise HTTPException(
            status_code=503, 
            detail="NFL data services not available. Please install nfl-data-py package."
        )
    
    try:
        # Load models if not trained
        if not predictor.is_trained:
            if not predictor.load_models():
                raise HTTPException(status_code=503, detail="No trained models available")
        
        # Load team features
        seasonal_data = data_loader.load_seasonal_data([season])
        weekly_data = data_loader.load_weekly_data([season])
        schedule_data = data_loader.load_schedule_data([season])
        
        team_features = feature_engineer.create_team_features(schedule_data, seasonal_data, weekly_data)
        
        # Make prediction
        prediction = predictor.predict_game(home_team, away_team, team_features)
        
        return GamePrediction(
            game_id=f"{away_team}@{home_team}",
            home_team=home_team,
            away_team=away_team,
            home_win_probability=prediction.home_win_probability,
            predicted_spread=prediction.predicted_spread,
            predicted_total=prediction.predicted_total,
            confidence=prediction.confidence,
            model_version=prediction.model_version,
            generated_at=datetime.now()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating prediction: {str(e)}")

@router.get("/predictions/insights/{season}/{season_type}/{week}", response_model=PredictionInsights)
async def get_prediction_insights(
    season: int,
    season_type: int, 
    week: int,
    confidence_threshold: float = Query(0.7, description="Minimum confidence for recommendations")
):
    """Get betting insights and recommendations for a week"""
    
    if not NFL_DATA_AVAILABLE:
        raise HTTPException(
            status_code=503, 
            detail="NFL data services not available. Please install nfl-data-py package."
        )
    
    try:
        # Get week predictions first
        week_predictions = await get_week_predictions(season, season_type, week)
        
        # Analyze predictions for insights
        insights = _analyze_predictions_for_insights(week_predictions.games, confidence_threshold)
        
        return insights
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating insights: {str(e)}")

@router.post("/predictions/train")
async def train_models(
    background_tasks: BackgroundTasks,
    years: List[int] = Query([2022, 2023], description="Years to include in training"),
    force_retrain: bool = Query(False, description="Force retrain even if models exist")
):
    """Train prediction models on historical data"""
    
    if not NFL_DATA_AVAILABLE:
        raise HTTPException(
            status_code=503, 
            detail="NFL data services not available. Please install nfl-data-py package."
        )
    
    # Check if models already exist and retrain is not forced
    if predictor.is_trained and not force_retrain:
        return {"message": "Models already trained. Use force_retrain=true to retrain."}
    
    # Start training in background
    background_tasks.add_task(train_models_task, years)
    
    return {"message": f"Model training started for years: {years}. Check status for progress."}

async def train_models_task(years: List[int]):
    """Background task for model training"""
    
    try:
        print(f"🏋️ Starting model training for years: {years}")
        
        # Load data
        schedule_data = data_loader.load_schedule_data(years)
        seasonal_data = data_loader.load_seasonal_data(years)
        weekly_data = data_loader.load_weekly_data(years)
        
        # Engineer features
        features_df, summary = engineer_features_pipeline(schedule_data, seasonal_data, weekly_data)
        
        # Train models
        trained_predictor, performance = create_prediction_pipeline(features_df)
        
        # Update global predictor
        global predictor
        predictor = trained_predictor
        
        print("✅ Model training completed successfully")
        
    except Exception as e:
        print(f"❌ Model training failed: {e}")

async def train_models_background():
    """Quick background training with recent data"""
    current_year = datetime.now().year
    await train_models_task([current_year - 1, current_year])

def _analyze_predictions_for_insights(games: List[GamePrediction], confidence_threshold: float) -> PredictionInsights:
    """Analyze game predictions to generate betting insights"""
    
    best_bets = []
    upset_alerts = []
    high_confidence = []
    betting_recommendations = []
    
    for game in games:
        game_dict = {
            "game": f"{game.away_team} @ {game.home_team}",
            "home_win_prob": game.home_win_probability,
            "predicted_spread": game.predicted_spread,
            "predicted_total": game.predicted_total,
            "confidence": game.confidence
        }
        
        # High confidence picks
        if game.confidence >= confidence_threshold:
            high_confidence.append(game_dict)
        
        # Upset alerts (underdog with >40% chance)
        if game.home_win_probability < 0.4 or game.home_win_probability > 0.6:
            upset_probability = min(game.home_win_probability, 1 - game.home_win_probability)
            if upset_probability > 0.35:  # 35%+ upset chance
                upset_alerts.append({
                    **game_dict,
                    "upset_probability": upset_probability,
                    "underdog": game.away_team if game.home_win_probability < 0.5 else game.home_team
                })
        
        # Best bets (high confidence + value)
        if game.confidence >= 0.6:
            value_score = abs(game.home_win_probability - 0.5) * game.confidence
            if value_score > 0.2:
                best_bets.append({
                    **game_dict,
                    "value_score": value_score,
                    "recommendation": "Strong play" if value_score > 0.3 else "Good value"
                })
        
        # Betting recommendations
        if game.confidence >= 0.55:
            if abs(game.predicted_spread) > 7:
                betting_recommendations.append({
                    **game_dict,
                    "bet_type": "spread",
                    "recommendation": f"Take {game.home_team if game.predicted_spread > 0 else game.away_team} spread",
                    "reasoning": f"Model predicts {abs(game.predicted_spread):.1f} point margin"
                })
    
    # Sort by value/confidence
    best_bets.sort(key=lambda x: x['value_score'], reverse=True)
    high_confidence.sort(key=lambda x: x['confidence'], reverse=True)
    upset_alerts.sort(key=lambda x: x['upset_probability'], reverse=True)
    
    return PredictionInsights(
        best_bets=best_bets[:5],  # Top 5
        upset_alerts=upset_alerts[:3],  # Top 3
        high_confidence=high_confidence[:5],  # Top 5
        betting_recommendations=betting_recommendations[:10]  # Top 10
    )

@router.get("/predictions/data/summary")
async def get_data_summary():
    """Get summary of available data for predictions"""
    
    if not NFL_DATA_AVAILABLE:
        return {"error": "NFL data services not available"}
    
    try:
        summary = data_loader.get_data_summary()
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting data summary: {str(e)}")

@router.delete("/predictions/cache")
async def clear_prediction_cache():
    """Clear all cached prediction data"""
    
    if not NFL_DATA_AVAILABLE:
        raise HTTPException(status_code=503, detail="NFL data services not available")
    
    try:
        deleted_count = data_loader.clear_cache()
        return {"message": f"Cleared {deleted_count} cache files"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing cache: {str(e)}")