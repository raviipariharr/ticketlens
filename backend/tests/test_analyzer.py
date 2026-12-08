from app.analyzer import analyze_rules


def test_double_charge_is_billing_high_negative():
    r = analyze_rules("Charged twice for my subscription",
                      "I was charged twice this month. This is unacceptable and I am frustrated!")
    assert r["category"] == "Billing" and r["priority"] == "High" and r["sentiment"] == "Negative"


def test_outage_is_critical_technical():
    r = analyze_rules("Production API is down", "Complete outage, all users get 500 errors.")
    assert r["category"] == "Technical" and r["priority"] == "Critical"


def test_feature_request_is_low():
    r = analyze_rules("Add dark mode", "Please add a dark mode, it would be great. Thanks!")
    assert r["category"] == "Feature Request" and r["priority"] == "Low"


def test_empty_signal_falls_back_to_general():
    r = analyze_rules("Hello there", "Just wanted to say hi to your team today.")
    assert r["category"] == "General" and r["priority"] == "Low"
