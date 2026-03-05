def generate_fiduciary_self_assessment(risk_level, portfolio_df):
    explanation = []
    assessment = []

    # Determine algorithm used based on risk level
    if risk_level == "low":
        explanation.append("🧠 Used the K-Means clustering algorithm to prioritize diversification while reducing volatility.")
    else:
        explanation.append("📈 Used the Maximum Sharpe Ratio algorithm to prioritize return per unit of risk.")

    explanation.append(f"⚙️ The algorithm was selected based on your declared risk level: {risk_level.title()}.")

    # Diversification and overexposure checks
    if len(portfolio_df) < 2:
        assessment.append("❌ Portfolio is not diversified (only one stock selected).")
    else:
        assessment.append("✅ Portfolio contains multiple stocks, offering basic diversification.")

    portfolio_df['Value'] = portfolio_df['Shares'] * portfolio_df['Latest Price ($)']
    total_value = portfolio_df['Value'].sum()
    portfolio_df['Percentage'] = portfolio_df['Value'] / total_value

    max_alloc = portfolio_df['Percentage'].max()
    if max_alloc > 0.4:
        assessment.append("⚠️ One stock exceeds 40% of total portfolio value, which may indicate overexposure.")
    else:
        assessment.append("✅ No single stock exceeds 40% of portfolio value.")

    # Limitations of robo-advisory
    assessment.append("⚠️ This system cannot assess your full financial situation, including external assets or liabilities.")

    return {
        "explanation": explanation,
        "assessment": assessment
    }
