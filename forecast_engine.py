import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
import joblib

def build_forecasting_data():
    # Generate 30 days synthetic throughput data
    np.random.seed(42)

    days = pd.date_range(start="2024-01-01", periods=30)
    throughput = np.random.randint(350, 450, size=30)  # synthetic realistic values

    df = pd.DataFrame({
        "day": range(30),
        "throughput": throughput
    })
    return df


def train_forecasting_model():
    df = build_forecasting_data()

    X = df[['day']]
    y = df['throughput']

    model = RandomForestRegressor(n_estimators=200, random_state=42)
    model.fit(X, y)

    joblib.dump(model, "models/model5_forecast.pkl")

    print("Forecasting model saved as model5_forecast.pkl")
    return model


def forecast_next_7_days():
    model = joblib.load("models/model5_forecast.pkl")

    future_days = pd.DataFrame({"day": [30, 31, 32, 33, 34, 35, 36]})
    preds = model.predict(future_days)

    # CLEAN OUTPUT
    result = {
        f"day_{i+1}": float(preds[i])
        for i in range(7)
    }
    return result


if __name__ == "__main__":
    train_forecasting_model()
    print("\n------ NEXT 7 DAYS FORECAST ------")
    print(forecast_next_7_days())
