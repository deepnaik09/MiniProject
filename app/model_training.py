import os
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from app.data_ingest import combine_data
from app.feature_engineering import engineer_features

# Combine and preprocess data
df = combine_data()
df = engineer_features(df)

# Check if health_score exists, else create dummy
if 'health_score' not in df.columns:
    df['health_score'] = 1

X = df.drop(columns=['health_score'])
y = df['health_score']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
model = RandomForestRegressor(n_estimators=100)
model.fit(X_train, y_train)

# Save model in models folder
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model_dir = os.path.join(base_dir, 'models')
os.makedirs(model_dir, exist_ok=True)
model_path = os.path.join(model_dir, 'health_model.pkl')
joblib.dump(model, model_path)
print(f"Model saved to {model_path}")
