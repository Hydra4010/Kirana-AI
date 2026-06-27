from app.services.ml_service import generate_forecast, calculate_reorder_qty
import random
from datetime import date, timedelta

# Simulate 30 days of sales data
sales = []
for i in range(30, 0, -1):
    sales.append({
        'date': (date.today() - timedelta(days=i)).strftime('%Y-%m-%d'),
        'quantity_sold': random.randint(3, 12)
    })

result = generate_forecast(sales, periods=7)
total = sum(f['predicted_qty'] for f in result['forecast'])
reorder = calculate_reorder_qty(total, current_stock=8)

print("Model used:", result['model_used'])
print("Data points:", result['data_points_used'])
print("7-day forecast total:", round(total, 1))
print("Recommended reorder qty:", reorder)
print("Forecast points:")
for f in result['forecast']:
    print(" ", f['date'], ":", f['predicted_qty'], "units")

print("\n--- ML Service Test PASSED ---")
