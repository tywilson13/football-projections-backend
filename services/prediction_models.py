"""
NFL Game Prediction Models
Implements various machine learning models for predicting NFL game outcomes
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import pickle
from pathlib import Path
from dataclasses import dataclass
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, precision_score, recall_score, mean_absolute_error, r2_score
import warnings
warnings.filterwarnings('ignore')

@dataclass
class PredictionResult:
    """Container for prediction results"""
    home_win_probability: float
    predicted_spread: float
    predicted_total: float
    confidence: float
    model_version: str

@dataclass
class ModelPerformance:
    """Container for model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    mae_spread: float
    mae_total: float
    r2_spread: float
    r2_total: float

class GamePredictor:
    """Main class for NFL game predictions"""
    
    def __init__(self, model_dir: str = "data/models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        # Model containers
        self.win_model = None
        self.spread_model = None
        self.total_model = None
        
        # Feature columns for consistency
        self.feature_columns = []
        self.is_trained = False
        
    def prepare_training_data(self, features_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, pd.Series]]:
        """Prepare data for model training"""
        
        print("📊 Preparing training data...")
        
        # Define target variables (these would need to be in your data)
        targets = {}
        
        # Win/Loss target
        if 'home_score' in features_df.columns and 'away_score' in features_df.columns:
            targets['home_win'] = (features_df['home_score'] > features_df['away_score']).astype(int)
        
        # Point spread target (actual margin)
        if 'home_score' in features_df.columns and 'away_score' in features_df.columns:
            targets['actual_spread'] = features_df['home_score'] - features_df['away_score']
        
        # Total points target
        if 'home_score' in features_df.columns and 'away_score' in features_df.columns:
            targets['actual_total'] = features_df['home_score'] + features_df['away_score']
        
        # Select feature columns (numeric only)
        feature_cols = [
            'offensive_rating_home', 'offensive_rating_away',
            'recent_form_home', 'recent_form_away',
            'home_advantage_home',
            'offensive_diff', 'form_diff'
        ]
        
        # Filter to existing columns
        self.feature_columns = [col for col in feature_cols if col in features_df.columns]
        
        if not self.feature_columns:
            print("❌ No valid feature columns found")
            return pd.DataFrame(), {}
        
        # Create feature matrix
        feature_data = features_df[self.feature_columns].fillna(0)
        
        print(f"✅ Prepared {len(feature_data)} training samples with {len(self.feature_columns)} features")
        print(f"   Features: {self.feature_columns}")
        print(f"   Targets: {list(targets.keys())}")
        
        return feature_data, targets
    
    def train_models(self, features_df: pd.DataFrame) -> ModelPerformance:
        """Train all prediction models"""
        
        print("🚀 Training prediction models...")
        
        # Prepare data
        X, targets = self.prepare_training_data(features_df)
        
        if X.empty or not targets:
            print("❌ No valid training data available")
            return ModelPerformance(0, 0, 0, 0, 0, 0, 0)
        
        performance = ModelPerformance(0, 0, 0, 0, 0, 0, 0)
        
        # Train win/loss model
        if 'home_win' in targets:
            performance.accuracy, performance.precision, performance.recall = self._train_classification_model(
                X, targets['home_win'], 'win_model'
            )
        
        # Train spread model
        if 'actual_spread' in targets:
            performance.mae_spread, performance.r2_spread = self._train_regression_model(
                X, targets['actual_spread'], 'spread_model'
            )
        
        # Train total model
        if 'actual_total' in targets:
            performance.mae_total, performance.r2_total = self._train_regression_model(
                X, targets['actual_total'], 'total_model'
            )
        
        self.is_trained = True
        self._save_models()
        
        print("✅ Model training completed")
        return performance
    
    def _train_classification_model(self, X: pd.DataFrame, y: pd.Series, model_name: str) -> Tuple[float, float, float]:
        """Train classification model for win/loss prediction"""
        
        print(f"🎯 Training {model_name}...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Try multiple models and select best
        models = {
            'logistic': LogisticRegression(random_state=42, max_iter=1000),
            'random_forest': RandomForestClassifier(n_estimators=100, random_state=42)
        }
        
        best_model = None
        best_score = 0
        
        for name, model in models.items():
            try:
                model.fit(X_train, y_train)
                score = accuracy_score(y_test, model.predict(X_test))
                
                if score > best_score:
                    best_score = score
                    best_model = model
                    
                print(f"   {name}: {score:.3f} accuracy")
                
            except Exception as e:
                print(f"   {name}: Failed to train ({e})")
        
        if best_model is not None:
            # Store the best model
            if model_name == 'win_model':
                self.win_model = best_model
            
            # Calculate final metrics
            y_pred = best_model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            precision = precision_score(y_test, y_pred, average='weighted')
            recall = recall_score(y_test, y_pred, average='weighted')
            
            print(f"   Best model: {accuracy:.3f} accuracy, {precision:.3f} precision, {recall:.3f} recall")
            return accuracy, precision, recall
        
        return 0, 0, 0
    
    def _train_regression_model(self, X: pd.DataFrame, y: pd.Series, model_name: str) -> Tuple[float, float]:
        """Train regression model for spread/total prediction"""
        
        print(f"🎯 Training {model_name}...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Try multiple models and select best
        models = {
            'linear': LinearRegression(),
            'random_forest': RandomForestRegressor(n_estimators=100, random_state=42)
        }
        
        best_model = None
        best_score = float('inf')
        
        for name, model in models.items():
            try:
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                mae = mean_absolute_error(y_test, y_pred)
                
                if mae < best_score:
                    best_score = mae
                    best_model = model
                    
                print(f"   {name}: {mae:.3f} MAE")
                
            except Exception as e:
                print(f"   {name}: Failed to train ({e})")
        
        if best_model is not None:
            # Store the best model
            if model_name == 'spread_model':
                self.spread_model = best_model
            elif model_name == 'total_model':
                self.total_model = best_model
            
            # Calculate final metrics
            y_pred = best_model.predict(X_test)
            mae = mean_absolute_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)
            
            print(f"   Best model: {mae:.3f} MAE, {r2:.3f} R²")
            return mae, r2
        
        return 0, 0
    
    def predict_game(self, home_team: str, away_team: str, 
                    team_features: pd.DataFrame, **kwargs) -> PredictionResult:
        """Predict outcome for a single game"""
        
        if not self.is_trained:
            print("❌ Models not trained yet")
            return PredictionResult(0.5, 0, 45, 0, "untrained")
        
        # Create feature vector for this game
        feature_vector = self._create_game_features(home_team, away_team, team_features, **kwargs)
        
        if feature_vector is None:
            print(f"❌ Could not create features for {away_team} @ {home_team}")
            return PredictionResult(0.5, 0, 45, 0, "no_features")
        
        # Make predictions
        home_win_prob = 0.5
        predicted_spread = 0
        predicted_total = 45
        confidence = 0.5
        
        try:
            if self.win_model is not None:
                home_win_prob = self.win_model.predict_proba(feature_vector)[0][1]
            
            if self.spread_model is not None:
                predicted_spread = self.spread_model.predict(feature_vector)[0]
            
            if self.total_model is not None:
                predicted_total = self.total_model.predict(feature_vector)[0]
            
            # Calculate confidence based on feature strength
            confidence = min(1.0, np.abs(feature_vector).max() / 2)  # Simplified confidence
            
        except Exception as e:
            print(f"❌ Prediction error: {e}")
        
        return PredictionResult(
            home_win_probability=home_win_prob,
            predicted_spread=predicted_spread,
            predicted_total=predicted_total,
            confidence=confidence,
            model_version="v1.0"
        )
    
    def _create_game_features(self, home_team: str, away_team: str, 
                             team_features: pd.DataFrame, **kwargs) -> Optional[np.ndarray]:
        """Create feature vector for a single game prediction"""
        
        # Get team stats
        home_stats = team_features[team_features['team'] == home_team]
        away_stats = team_features[team_features['team'] == away_team]
        
        if home_stats.empty or away_stats.empty:
            return None
        
        # Create feature vector based on training features
        features = {}
        
        # Map available features
        if 'offensive_rating' in home_stats.columns:
            features['offensive_rating_home'] = home_stats['offensive_rating'].iloc[0]
            features['offensive_rating_away'] = away_stats['offensive_rating'].iloc[0]
            features['offensive_diff'] = features['offensive_rating_home'] - features['offensive_rating_away']
        
        if 'recent_form' in home_stats.columns:
            features['recent_form_home'] = home_stats['recent_form'].iloc[0]
            features['recent_form_away'] = away_stats['recent_form'].iloc[0]
            features['form_diff'] = features['recent_form_home'] - features['recent_form_away']
        
        if 'home_advantage' in home_stats.columns:
            features['home_advantage_home'] = home_stats['home_advantage'].iloc[0]
        else:
            features['home_advantage_home'] = 0.03  # Default 3%
        
        # Fill missing features with defaults
        feature_vector = []
        for col in self.feature_columns:
            feature_vector.append(features.get(col, 0))
        
        return np.array(feature_vector).reshape(1, -1)
    
    def predict_week(self, week_schedule: pd.DataFrame, 
                    team_features: pd.DataFrame) -> pd.DataFrame:
        """Predict all games for a given week"""
        
        print(f"🔮 Predicting {len(week_schedule)} games...")
        
        predictions = []
        
        for _, game in week_schedule.iterrows():
            if 'home_team' in game and 'away_team' in game:
                pred = self.predict_game(
                    game['home_team'], 
                    game['away_team'], 
                    team_features
                )
                
                predictions.append({
                    'game_id': game.get('game_id', f"{game['away_team']}@{game['home_team']}"),
                    'home_team': game['home_team'],
                    'away_team': game['away_team'],
                    'home_win_probability': pred.home_win_probability,
                    'predicted_spread': pred.predicted_spread,
                    'predicted_total': pred.predicted_total,
                    'confidence': pred.confidence,
                    'model_version': pred.model_version
                })
        
        return pd.DataFrame(predictions)
    
    def _save_models(self):
        """Save trained models to disk"""
        
        models_to_save = {
            'win_model': self.win_model,
            'spread_model': self.spread_model,
            'total_model': self.total_model
        }
        
        metadata = {
            'feature_columns': self.feature_columns,
            'training_date': datetime.now().isoformat(),
            'model_version': 'v1.0'
        }
        
        for name, model in models_to_save.items():
            if model is not None:
                model_file = self.model_dir / f"{name}.pkl"
                with open(model_file, 'wb') as f:
                    pickle.dump(model, f)
                print(f"💾 Saved {name} to {model_file}")
        
        # Save metadata
        metadata_file = self.model_dir / "metadata.pkl"
        with open(metadata_file, 'wb') as f:
            pickle.dump(metadata, f)
        print(f"💾 Saved metadata to {metadata_file}")
    
    def load_models(self) -> bool:
        """Load trained models from disk"""
        
        try:
            # Load metadata
            metadata_file = self.model_dir / "metadata.pkl"
            if metadata_file.exists():
                with open(metadata_file, 'rb') as f:
                    metadata = pickle.load(f)
                self.feature_columns = metadata['feature_columns']
                print(f"📂 Loaded metadata (trained: {metadata['training_date']})")
            
            # Load models
            model_files = {
                'win_model': self.model_dir / "win_model.pkl",
                'spread_model': self.model_dir / "spread_model.pkl",
                'total_model': self.model_dir / "total_model.pkl"
            }
            
            loaded_count = 0
            for name, file_path in model_files.items():
                if file_path.exists():
                    with open(file_path, 'rb') as f:
                        setattr(self, name, pickle.load(f))
                    print(f"📂 Loaded {name}")
                    loaded_count += 1
            
            if loaded_count > 0:
                self.is_trained = True
                print(f"✅ Successfully loaded {loaded_count} models")
                return True
            
        except Exception as e:
            print(f"❌ Error loading models: {e}")
        
        return False

def create_prediction_pipeline(features_df: pd.DataFrame) -> Tuple[GamePredictor, ModelPerformance]:
    """Complete prediction pipeline"""
    
    print("🚀 Starting prediction pipeline")
    print("=" * 50)
    
    # Initialize predictor
    predictor = GamePredictor()
    
    # Train models
    performance = predictor.train_models(features_df)
    
    print("\n📊 Model Performance Summary:")
    print(f"   Win/Loss Accuracy: {performance.accuracy:.3f}")
    print(f"   Spread MAE: {performance.mae_spread:.2f} points")
    print(f"   Total MAE: {performance.mae_total:.2f} points")
    print(f"   Spread R²: {performance.r2_spread:.3f}")
    print(f"   Total R²: {performance.r2_total:.3f}")
    
    print("\n🎯 Ready for game predictions!")
    
    return predictor, performance

if __name__ == "__main__":
    print("🔮 NFL Prediction Models")
    print("This module implements machine learning models for NFL game predictions")
    print("Run the feature engineering pipeline first to get training data")