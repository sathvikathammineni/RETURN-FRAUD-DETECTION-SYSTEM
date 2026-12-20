
def calculate_risk(data):
    """
    Calculate return fraud risk score.
    Returns risk score, risk level and reasons.
    """

    risk_score = 0
    reasons = []

    # 1. Customer account age
    if int(data["account_age"]) < 30:
        risk_score += 15
        reasons.append("Customer account is less than 30 days old")

    # 2. Product value
    if float(data["price"]) > 20000:
        risk_score += 10
        reasons.append("High-value product")

    # 3. Previous return requests
    if int(data["previous_returns"]) > 5:
        risk_score += 15
        reasons.append("More than 5 previous return requests")

    # 4. Return reason
    if data["reason"] == "Changed Mind":
        risk_score += 5
        reasons.append("Changed mind return")

    # 5. Package weight mismatch
    expected_weight = float(data["expected_weight"])
    received_weight = float(data["received_weight"])

    weight_difference = abs(expected_weight - received_weight)

    if weight_difference > 200:
        risk_score += 25
        reasons.append("Package weight difference is above 200 grams")

    # 6. Previously banned devices
    if int(data["banned_devices"]) >= 1:
        risk_score += 20
        reasons.append("Previously banned device detected")

    # 7. New payment card
    if int(data["new_payment_card"]) == 1:
        risk_score += 10
        reasons.append("New payment card used")

    # Keep score within 0 to 100
    risk_score = min(risk_score, 100)

    # 8. Risk classification
    if risk_score <= 30:
        risk_level = "Low Risk"

    elif risk_score <= 70:
        risk_level = "Medium Risk"

    else:
        risk_level = "High Risk"

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "reasons": reasons
    }
