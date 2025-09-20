"""
Feature Engineering for NFL Game Predictions
Transforms raw NFL data into features suitable for machine learning models
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

@dataclass
class TeamStats:
    """Container for team statistics"""
    team: str
    offensive_rating: float
    defensive_rating: float
    recent_form: float
    home_advantage: float
    rest_days: int
    injuries_impact: float

class FeatureEngineer:
    """Creates features for NFL game prediction models"""
    
    def __init__(self):
        self.team_mappings = {}
        self.season_averages = {}
        
    def create_team_features(self, schedule_data: pd.DataFrame, 
                           seasonal_data: pd.DataFrame,
                           weekly_data: pd.DataFrame) -> pd.DataFrame:
        """Create comprehensive team-level features"""
        
        print("🔧 Engineering team features...")
        
        # Basic team stats from seasonal data
        team_features = self._calculate_team_ratings(seasonal_data)
        
        # Recent form from weekly data
        recent_form = self._calculate_recent_form(weekly_data)
        team_features = team_features.merge(recent_form, on=['team', 'season'], how='left')
        
        # Home field advantage
        home_advantage = self._calculate_home_advantage(schedule_data)
        team_features = team_features.merge(home_advantage, on='team', how='left')
        
        print(f"✅ Created {len(team_features)} team feature records")
        return team_features
    
    def _calculate_team_ratings(self, seasonal_data: pd.DataFrame) -> pd.DataFrame:
        """Calculate offensive and defensive ratings"""
        if seasonal_data.empty:
            return pd.DataFrame()
        
        # Group by team and season
        team_stats = seasonal_data.groupby(['player_display_name', 'season']).agg({
            'passing_yards': 'sum',
            'rushing_yards': 'sum', 
            'receiving_yards': 'sum',
            'passing_tds': 'sum',
            'rushing_tds': 'sum',
            'receiving_tds': 'sum',
            'interceptions': 'sum',
            'fumbles_lost': 'sum'
        }).reset_index()
        
        # Calculate offensive efficiency (yards per play, TD rate, etc.)
        team_stats['total_yards'] = (team_stats['passing_yards'] + 
                                   team_stats['rushing_yards'] + 
                                   team_stats['receiving_yards'])
        
        team_stats['total_tds'] = (team_stats['passing_tds'] + 
                                 team_stats['rushing_tds'] + 
                                 team_stats['receiving_tds'])
        
        team_stats['turnovers'] = team_stats['interceptions'] + team_stats['fumbles_lost']
        
        # Normalize by league averages
        team_stats['offensive_rating'] = self._normalize_stat(team_stats['total_yards'])
        team_stats['turnover_rating'] = self._normalize_stat(-team_stats['turnovers'])  # Lower is better
        
        return team_stats[['player_display_name', 'season', 'offensive_rating', 'turnover_rating']].rename(
            columns={'player_display_name': 'team'}
        )
    
    def _calculate_recent_form(self, weekly_data: pd.DataFrame, weeks_back: int = 4) -> pd.DataFrame:
        """Calculate team form over recent weeks"""
        if weekly_data.empty:
            return pd.DataFrame()
        
        # Sort by week and get recent performance
        weekly_sorted = weekly_data.sort_values(['season', 'week'])
        
        # Calculate rolling averages for recent weeks
        recent_form = weekly_sorted.groupby(['player_display_name', 'season']).apply(
            lambda x: x.tail(weeks_back).agg({
                'passing_yards': 'mean',
                'rushing_yards': 'mean',
                'receiving_yards': 'mean',
                'passing_tds': 'mean',
                'fantasy_points': 'mean'
            })
        ).reset_index()
        
        # Create composite recent form score
        recent_form['recent_form'] = (
            self._normalize_stat(recent_form['fantasy_points']) * 0.4 +
            self._normalize_stat(recent_form['passing_yards']) * 0.3 +
            self._normalize_stat(recent_form['rushing_yards']) * 0.2 +
            self._normalize_stat(recent_form['receiving_yards']) * 0.1
        )
        
        return recent_form[['player_display_name', 'season', 'recent_form']].rename(
            columns={'player_display_name': 'team'}
        )
    
    def _calculate_home_advantage(self, schedule_data: pd.DataFrame) -> pd.DataFrame:
        """Calculate home field advantage by team"""
        if schedule_data.empty:
            return pd.DataFrame()
        
        # Calculate win rates at home vs away
        home_games = schedule_data[schedule_data['game_type'] == 'REG'].copy()
        
        # Assuming we have home/away team columns and results
        if 'home_team' in home_games.columns and 'away_team' in home_games.columns:
            home_wins = home_games.groupby('home_team')['result'].apply(
                lambda x: (x == 'W').mean() if len(x) > 0 else 0.5
            ).reset_index()
            home_wins.columns = ['team', 'home_win_rate']
            
            away_wins = home_games.groupby('away_team')['result'].apply(
                lambda x: (x == 'W').mean() if len(x) > 0 else 0.5
            ).reset_index()
            away_wins.columns = ['team', 'away_win_rate']
            
            home_advantage = home_wins.merge(away_wins, on='team', how='outer')
            home_advantage['home_advantage'] = (home_advantage['home_win_rate'] - 
                                              home_advantage['away_win_rate'])
            
            return home_advantage[['team', 'home_advantage']]
        
        # Fallback: return default home advantage
        teams = pd.concat([
            schedule_data['home_team'] if 'home_team' in schedule_data.columns else pd.Series(),
            schedule_data['away_team'] if 'away_team' in schedule_data.columns else pd.Series()
        ]).dropna().unique()
        
        return pd.DataFrame({
            'team': teams,
            'home_advantage': [0.03] * len(teams)  # Default 3% home advantage
        })
    
    def create_game_features(self, schedule_data: pd.DataFrame, 
                           team_features: pd.DataFrame) -> pd.DataFrame:
        """Create features for individual games"""
        
        print("🔧 Engineering game features...")
        
        if schedule_data.empty:
            return pd.DataFrame()
        
        # Merge team features for home and away teams
        game_features = schedule_data.copy()
        
        if 'home_team' in game_features.columns and 'away_team' in game_features.columns:
            # Add home team features
            home_features = team_features.add_suffix('_home')
            game_features = game_features.merge(
                home_features, 
                left_on=['home_team', 'season'], 
                right_on=['team_home', 'season'], 
                how='left'
            )
            
            # Add away team features
            away_features = team_features.add_suffix('_away')
            game_features = game_features.merge(
                away_features,
                left_on=['away_team', 'season'],
                right_on=['team_away', 'season'],
                how='left'
            )
            
            # Calculate relative features
            game_features['offensive_diff'] = (game_features['offensive_rating_home'] - 
                                             game_features['offensive_rating_away'])
            
            game_features['form_diff'] = (game_features['recent_form_home'] - 
                                        game_features['recent_form_away'])
            
            # Rest days (if gameday info available)
            if 'gameday' in game_features.columns:
                game_features['rest_days_home'] = self._calculate_rest_days(
                    game_features, 'home_team'
                )
                game_features['rest_days_away'] = self._calculate_rest_days(
                    game_features, 'away_team'
                )
                game_features['rest_advantage'] = (game_features['rest_days_home'] - 
                                                 game_features['rest_days_away'])
        
        print(f"✅ Created game features for {len(game_features)} games")
        return game_features
    
    def _calculate_rest_days(self, schedule_data: pd.DataFrame, team_col: str) -> pd.Series:
        """Calculate rest days between games"""
        # This would require sorting by date and calculating days between games
        # Simplified version returns default rest days
        return pd.Series([7] * len(schedule_data))  # Default 7 days rest
    
    def create_betting_features(self, game_features: pd.DataFrame) -> pd.DataFrame:
        """Create features specifically for betting predictions"""
        
        print("🔧 Engineering betting features...")
        
        betting_features = game_features.copy()
        
        # Point spread prediction features
        if 'spread_line' in betting_features.columns:
            betting_features['implied_home_win_prob'] = self._spread_to_probability(
                betting_features['spread_line']
            )
        
        # Total points prediction features  
        if 'total_line' in betting_features.columns:
            betting_features['implied_total'] = betting_features['total_line']
        
        # Value betting opportunities
        if all(col in betting_features.columns for col in ['offensive_rating_home', 'offensive_rating_away']):
            betting_features['predicted_home_win_prob'] = self._calculate_win_probability(
                betting_features['offensive_rating_home'],
                betting_features['offensive_rating_away'],
                betting_features.get('home_advantage_home', 0.03)
            )
            
            if 'implied_home_win_prob' in betting_features.columns:
                betting_features['betting_value'] = (betting_features['predicted_home_win_prob'] - 
                                                   betting_features['implied_home_win_prob'])
        
        print(f"✅ Created betting features for {len(betting_features)} games")
        return betting_features
    
    def _normalize_stat(self, stat_series: pd.Series) -> pd.Series:
        """Normalize statistics to z-scores"""
        if len(stat_series) == 0:
            return stat_series
        
        mean_val = stat_series.mean()
        std_val = stat_series.std()
        
        if std_val == 0:
            return pd.Series([0] * len(stat_series))
        
        return (stat_series - mean_val) / std_val
    
    def _spread_to_probability(self, spread: pd.Series) -> pd.Series:
        """Convert point spread to implied win probability"""
        # Simplified conversion: each point ≈ 2.5% win probability
        return 0.5 + (spread * 0.025)
    
    def _calculate_win_probability(self, home_rating: pd.Series, 
                                 away_rating: pd.Series, 
                                 home_advantage: float) -> pd.Series:
        """Calculate win probability based on team ratings"""
        rating_diff = home_rating - away_rating + home_advantage
        
        # Convert rating difference to probability using logistic function
        return 1 / (1 + np.exp(-rating_diff * 2))  # Scale factor of 2
    
    def create_feature_summary(self, features_df: pd.DataFrame) -> Dict:
        """Create summary of engineered features"""
        
        numeric_columns = features_df.select_dtypes(include=[np.number]).columns
        
        summary = {
            "total_features": len(features_df.columns),
            "numeric_features": len(numeric_columns),
            "total_records": len(features_df),
            "feature_stats": {}
        }
        
        for col in numeric_columns:
            if not features_df[col].isna().all():
                summary["feature_stats"][col] = {
                    "mean": float(features_df[col].mean()),
                    "std": float(features_df[col].std()),
                    "min": float(features_df[col].min()),
                    "max": float(features_df[col].max()),
                    "null_count": int(features_df[col].isna().sum())
                }
        
        return summary

def engineer_features_pipeline(schedule_data: pd.DataFrame,
                             seasonal_data: pd.DataFrame, 
                             weekly_data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """Complete feature engineering pipeline"""
    
    print("🚀 Starting feature engineering pipeline")
    print("=" * 50)
    
    engineer = FeatureEngineer()
    
    # Step 1: Create team features
    team_features = engineer.create_team_features(schedule_data, seasonal_data, weekly_data)
    
    # Step 2: Create game features
    game_features = engineer.create_game_features(schedule_data, team_features)
    
    # Step 3: Create betting features
    betting_features = engineer.create_betting_features(game_features)
    
    # Step 4: Create summary
    summary = engineer.create_feature_summary(betting_features)
    
    print("\n📊 Feature Engineering Summary:")
    print(f"   Total features: {summary['total_features']}")
    print(f"   Numeric features: {summary['numeric_features']}")
    print(f"   Total records: {summary['total_records']}")
    
    print("\n🎯 Ready for model training!")
    
    return betting_features, summary

if __name__ == "__main__":
    print("🔧 Feature Engineering Module")
    print("This module creates features for NFL prediction models")
    print("Run the data loader first to get raw data, then use this for feature engineering")