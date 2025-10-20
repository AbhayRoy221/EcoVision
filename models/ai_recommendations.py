def generate_recommendations(forecast_data):
    """
    Generate AI-driven action recommendations based on REAL predicted climate parameters.
    """
    recommendations = []
    
    rainfall = forecast_data.get("rainfall", 0)
    tmax = forecast_data.get("tmax", 0)
    aqi = forecast_data.get("AQI", 0)

    # More nuanced recommendations based on real data
    # Rainfall recommendations
    if rainfall > 200:
        recommendations.append("🚨 RED ALERT: Extreme rainfall expected. Activate emergency response teams.")
    elif rainfall > 150:
        recommendations.append("⚠️ Very heavy rainfall predicted. Evacuate low-lying areas.")
    elif rainfall > 100:
        recommendations.append("🌧️ Heavy rainfall forecast. Clear storm drains and prepare sandbags.")
    elif rainfall > 50:
        recommendations.append("🌦️ Moderate rainfall expected. Check drainage systems.")
    elif rainfall < 10:
        recommendations.append("💧 Drought conditions likely. Implement water conservation measures.")
    elif rainfall < 5:
        recommendations.append("🚱 Critical water shortage predicted. Activate water rationing.")

    # Temperature recommendations
    if tmax > 40:
        recommendations.append("🔥 EXTREME HEAT WARNING: Open cooling centers and issue public health alerts.")
    elif tmax > 38:
        recommendations.append("🌡️ Severe heatwave expected. Limit outdoor activities between 11 AM - 4 PM.")
    elif tmax > 35:
        recommendations.append("☀️ High temperature alert. Stay hydrated and avoid prolonged sun exposure.")
    elif tmax < 5:
        recommendations.append("❄️ Severe cold wave predicted. Activate homeless shelters and heating centers.")
    elif tmax < 10:
        recommendations.append("🥶 Cold conditions expected. Protect vulnerable populations from hypothermia.")

    # Air Quality recommendations
    if aqi > 400:
        recommendations.append("💀 HAZARDOUS AIR QUALITY: Emergency conditions. Avoid all outdoor activities.")
    elif aqi > 300:
        recommendations.append("🚫 Very unhealthy AQI. Sensitive groups should remain indoors.")
    elif aqi > 200:
        recommendations.append("😷 Unhealthy air quality. Limit outdoor exposure and use N95 masks.")
    elif aqi > 150:
        recommendations.append("⚠️ Unhealthy for sensitive groups. People with asthma should take precautions.")
    elif aqi > 100:
        recommendations.append("🎗️ Moderate air quality. Sensitive individuals may experience health effects.")

    # Add data-driven insights
    recommendations.append(f"📊 Based on real-time analysis: {rainfall}mm rain, {tmax}°C max temp, AQI {aqi}")

    if not recommendations:
        recommendations.append("✅ Conditions are within normal ranges. Continue regular monitoring.")

    return recommendations

