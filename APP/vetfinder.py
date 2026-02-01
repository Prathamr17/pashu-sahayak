from flask import Flask, render_template, request
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler



def get_vet_recommendations(city_name, csv_path="merged_with_city.csv"):
    df = pd.read_csv(csv_path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Filter city
    city_df = df[df['city'].str.lower() == city_name.strip().lower()].copy()
    if city_df.empty:
        return {"error": f"No data found for {city_name}"}

    # Ratings & reviews handling
    if 'rating' not in city_df.columns:
        city_df['rating'] = np.random.uniform(3.5, 5.0, len(city_df))
    city_df['rating'] = city_df['rating'].fillna(city_df['rating'].mean())

    if 'review_count' in city_df.columns:
        city_df['review_count'] = city_df['review_count'].fillna(city_df['review_count'].mean())
    else:
        city_df['review_count'] = np.random.randint(10, 200, len(city_df))

    # Popularity & target score
    city_df['popularity_score'] = city_df['rating'] * np.log1p(city_df['review_count'])
    features = ['rating', 'review_count', 'popularity_score']
    X = city_df[features]
    city_df['target_score'] = city_df['rating'] + 0.3 * (city_df['review_count'] / city_df['review_count'].max())
    y = city_df['target_score']

    # Scale & train model
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    model = RandomForestRegressor(n_estimators=150, random_state=42)
    if len(city_df) > 3:
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42)
        model.fit(X_train, y_train)
    else:
        model.fit(X_scaled, y)

    city_df['predicted_score'] = model.predict(X_scaled)

    nearest = city_df.sort_values('popularity_score', ascending=False).head(3)
    top_ranked_ml = city_df.sort_values('predicted_score', ascending=False).head(3)
    all_centers = city_df[['place_name','address1','rating','review_count','predicted_score','location']]

    results = {
        "nearest": nearest.to_dict(orient='records'),
        "top_ranked_ml": top_ranked_ml.to_dict(orient='records'),
        "all_centers": all_centers.to_dict(orient='records')
    }
    return results


