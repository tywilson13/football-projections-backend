#!/usr/bin/env python3
"""
NFL Predictions Demo
Working demo with actual nfl-data-py data
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List
import json

def analyze_nfl_data():
    """Analyze the actual NFL data we have"""
    print("🏈 NFL Data Analysis Demo")
    print("=" * 50)
    
    # Load the cached data
    try:
        schedule_df = pd.read_parquet('data/nfl_cache/schedules_2024_2025.parquet')
        teams_df = pd.read_parquet('data/nfl_cache/teams.parquet')
        
        print(f"✅ Loaded {len(schedule_df)} games from {len(schedule_df['season'].unique())} seasons")
        print(f"✅ Loaded {len(teams_df)} teams")
        
        # Analyze schedule data
        print(f"\n📊 Schedule Data Analysis:")
        print(f"   Seasons: {sorted(schedule_df['season'].unique())}")
        print(f"   Game types: {schedule_df['game_type'].unique()}")
        print(f"   Weeks: {sorted(schedule_df['week'].unique())}")
        print(f"   Teams: {len(schedule_df['home_team'].unique())} teams")
        
        # Filter to completed games with scores
        completed_games = schedule_df[
            (schedule_df['home_score'].notna()) & 
            (schedule_df['away_score'].notna())
        ].copy()
        
        print(f"   Completed games: {len(completed_games)}")
        
        if len(completed_games) > 0:
            # Calculate simple statistics
            print(f"\n🎯 Basic Game Statistics:")
            completed_games['total_points'] = completed_games['home_score'] + completed_games['away_score']
            completed_games['home_win'] = (completed_games['home_score'] > completed_games['away_score']).astype(int)
            completed_games['actual_spread'] = completed_games['home_score'] - completed_games['away_score']
            
            print(f"   Average total points: {completed_games['total_points'].mean():.1f}")
            print(f"   Home win rate: {completed_games['home_win'].mean():.1%}")
            print(f"   Average spread: {completed_games['actual_spread'].mean():.1f}")
            
            # Betting line analysis
            if 'spread_line' in completed_games.columns and completed_games['spread_line'].notna().any():
                print(f"\n💰 Betting Analysis:")
                betting_games = completed_games[completed_games['spread_line'].notna()].copy()
                betting_games['beat_spread'] = betting_games['actual_spread'] > betting_games['spread_line']
                betting_games['over_under'] = betting_games['total_points'] > betting_games['total_line']
                
                print(f"   Games with betting lines: {len(betting_games)}")
                print(f"   Home teams beat spread: {betting_games['beat_spread'].mean():.1%}")
                print(f"   Games went OVER: {betting_games['over_under'].mean():.1%}")
                
                # Show some examples
                print(f"\n🎮 Recent Game Examples:")
                recent_games = betting_games.sort_values('gameday').tail(5)
                for _, game in recent_games.iterrows():
                    result = "✅" if game['beat_spread'] else "❌"
                    over_under = "OVER" if game['over_under'] else "UNDER"
                    print(f"   {result} {game['away_team']} @ {game['home_team']}: {game['away_score']:.0f}-{game['home_score']:.0f} "
                          f"(Spread: {game['spread_line']:+.1f}, Total: {game['total_line']:.0f} {over_under})")
        
        # Team analysis
        if len(teams_df) > 0:
            print(f"\n🏟️ Team Data:")
            print(f"   Team columns: {list(teams_df.columns)}")
            if 'team_abbr' in teams_df.columns:
                print(f"   Sample teams: {teams_df['team_abbr'].head().tolist()}")
        
        return {
            'schedule': schedule_df,
            'teams': teams_df,
            'completed_games': completed_games if len(completed_games) > 0 else None
        }
        
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return None

def create_simple_predictions(data: Dict):
    """Create simple predictions based on available data"""
    print(f"\n🔮 Simple Prediction Model")
    print("=" * 30)
    
    if not data or data['completed_games'] is None:
        print("❌ No completed games available for analysis")
        return
    
    completed_games = data['completed_games']
    
    # Calculate team strengths based on recent performance
    team_stats = {}
    
    # Home team performance
    home_stats = completed_games.groupby('home_team').agg({
        'home_score': 'mean',
        'away_score': 'mean',
        'home_win': 'mean'
    }).round(2)
    home_stats.columns = ['avg_points_scored_home', 'avg_points_allowed_home', 'home_win_rate']
    
    # Away team performance  
    away_stats = completed_games.groupby('away_team').agg({
        'away_score': 'mean',
        'home_score': 'mean',
        'home_win': 'mean'
    }).round(2)
    away_stats.columns = ['avg_points_scored_away', 'avg_points_allowed_away', 'away_win_rate']
    away_stats['away_win_rate'] = 1 - away_stats['away_win_rate']  # Flip for away perspective
    
    print("📊 Team Performance Summary:")
    print(f"   Teams analyzed: {len(home_stats)}")
    
    # Combine stats
    all_teams = set(completed_games['home_team'].unique()) | set(completed_games['away_team'].unique())
    
    for team in sorted(all_teams)[:5]:  # Show first 5 teams
        home_win_rate = home_stats.loc[team, 'home_win_rate'] if team in home_stats.index else 0
        away_win_rate = away_stats.loc[team, 'away_win_rate'] if team in away_stats.index else 0
        print(f"   {team}: Home {home_win_rate:.1%} wins, Away {away_win_rate:.1%} wins")
    
    # Find upcoming games (games without scores)
    upcoming_games = data['schedule'][
        (data['schedule']['home_score'].isna()) & 
        (data['schedule']['away_score'].isna())
    ].copy()
    
    print(f"\n🔮 Upcoming Games to Predict: {len(upcoming_games)}")
    
    if len(upcoming_games) > 0:
        predictions = []
        
        for _, game in upcoming_games.head(5).iterrows():  # Predict first 5
            home_team = game['home_team']
            away_team = game['away_team']
            
            # Simple prediction based on win rates + home field advantage
            home_win_rate = home_stats.loc[home_team, 'home_win_rate'] if home_team in home_stats.index else 0.5
            away_win_rate = away_stats.loc[away_team, 'away_win_rate'] if away_team in away_stats.index else 0.5
            
            # Add home field advantage (historically ~55-60% for home teams)
            home_advantage = 0.1
            predicted_home_win_prob = (home_win_rate + (1 - away_win_rate) + home_advantage) / 3
            predicted_home_win_prob = max(0.1, min(0.9, predicted_home_win_prob))  # Clamp between 10-90%
            
            # Simple spread prediction (positive = home favored)
            if 'spread_line' in game and pd.notna(game['spread_line']):
                market_spread = game['spread_line']
            else:
                market_spread = 0
            
            predicted_spread = (predicted_home_win_prob - 0.5) * 14  # Convert prob to spread
            
            predictions.append({
                'game': f"{away_team} @ {home_team}",
                'date': game.get('gameday', 'TBD'),
                'home_win_probability': predicted_home_win_prob,
                'predicted_spread': predicted_spread,
                'market_spread': market_spread,
                'recommendation': 'Home' if predicted_home_win_prob > 0.55 else 'Away' if predicted_home_win_prob < 0.45 else 'Toss-up'
            })
        
        print(f"\n🎯 Sample Predictions:")
        for pred in predictions:
            print(f"   {pred['game']} ({pred['date']})")
            print(f"      Home win probability: {pred['home_win_probability']:.1%}")
            print(f"      Predicted spread: {pred['predicted_spread']:+.1f}")
            print(f"      Recommendation: {pred['recommendation']}")
            print()
        
        return predictions
    
    return []

def main():
    """Main demo function"""
    print("🚀 Starting NFL Predictions Demo")
    print("Using real nfl-data-py data")
    print("=" * 60)
    
    # Analyze data
    data = analyze_nfl_data()
    
    if data:
        # Create predictions
        predictions = create_simple_predictions(data)
        
        print(f"\n✅ Demo completed successfully!")
        print(f"📊 Data available: {len(data['schedule'])} games, {len(data['teams'])} teams")
        if predictions:
            print(f"🔮 Generated {len(predictions)} predictions")
        
        print(f"\n💡 Next steps:")
        print(f"   1. ✅ NFL data loading working")
        print(f"   2. ✅ Basic predictions generated")
        print(f"   3. 🔄 Integrate with betting calculator")
        print(f"   4. 🔄 Build ML models for better accuracy")
        print(f"   5. 🔄 Add real-time API endpoints")
    else:
        print(f"\n❌ Demo failed - check data loading")

if __name__ == "__main__":
    main()