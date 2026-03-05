# routes/market_routes.py
from flask import Blueprint, render_template, request, redirect, url_for, session
import csv
from services.market_data import TIERED_TICKERS, fetch_market_data, generate_pie_chart
from services.kmeans import generate_kmeans_portfolio # Import K-Means functions
from services.risk_metrics import calculate_risk_metrics
from services.self_assessor import generate_fiduciary_self_assessment
from firebase_admin import credentials, firestore, initialize_app
import datetime
from firebase_config import db
import pandas as pd
from datetime import datetime, timedelta


def save_portfolio_to_firebase(user_id, portfolio_df, leftover, investment_amount, risk_level):
    portfolio_data = {
        "investment": investment_amount,
        "risk_level": risk_level,
        "timestamp": datetime.now(),
        "portfolio": portfolio_df.to_dict(orient="records"),
        "leftover" : leftover
    }
    db.collection("users").document(user_id).collection("portfolios").add(portfolio_data)



market_bp = Blueprint('market', __name__)

# Route to choose risk preference (low or high risk)
@market_bp.route('/risk_preference', methods=['GET', 'POST'])
def risk_preference():
    if request.method == 'POST':
        # Get the selected risk preference from the form
        risk_level = request.form['risk_level']
        # Store risk preference in session
        session['risk_level'] = risk_level
        
        # Redirect to choose tickers page (which will consider risk preference)
        return redirect(url_for('market.choose_tickers'))
    
    return render_template('risk_preference.html')

@market_bp.route('/value', methods=['GET', 'POST'])
def set_value():
    if request.method == 'POST':
        try:
            investment = float(request.form['investment'])  # Convert to float
            session['investment'] = investment  # Store in session
            return redirect(url_for('market.optimizer'))
        except ValueError:
            return render_template('set_value.html', error="Please enter a valid number.")
    
    return render_template('set_value.html')

    


@market_bp.route('/', methods=['GET', 'POST'])
def choose_tickers():
    if request.method == 'POST':
        selected_tickers = request.form.getlist('tickers')
        auto_select_optimized = request.form.get("autoSelectOptimized")

        if not selected_tickers and not auto_select_optimized:
            return render_template(
                'choose_tickers.html',
                tiered_tickers=TIERED_TICKERS,
                error="⚠️ Please select at least one ticker or use the Robo-Advisor Optimized option."
            )

        # Save to session
        session['selected_tickers'] = selected_tickers
        session['auto_select_optimized'] = True if auto_select_optimized else False

        return redirect(url_for('market.set_value'))

    return render_template('choose_tickers.html', tiered_tickers=TIERED_TICKERS)





@market_bp.route('/portfolio')
def portfolio():
    user_id = session.get("user_id")
    if not user_id:
        return "User not authenticated. Cannot retrieve portfolios.", 401

    try:
        portfolios_ref = db.collection("users").document(user_id).collection("portfolios")
        docs = portfolios_ref.order_by("timestamp", direction=firestore.Query.DESCENDING).stream()
        portfolios = []
        for doc in docs:
            data = doc.to_dict()
            data["id"] = doc.id  # Include doc ID for future reference (e.g., rebalance/view)
            portfolios.append(data)

        return render_template('portfolio.html', portfolios=portfolios)

    except Exception as e:
        return f"Failed to retrieve portfolios: {str(e)}", 500
    


@market_bp.route('/view_portfolio/<portfolio_id>', methods=['GET', 'POST'])
def view_portfolio(portfolio_id):
    user_id = session.get("user_id")
    if not user_id:
        return "User not authenticated.", 401

    try:
        # Fetch the saved portfolio document by ID
        doc = db.collection("users").document(user_id).collection("portfolios").document(portfolio_id).get()
        if not doc.exists:
            return "Portfolio not found", 404

        data = doc.to_dict()
        saved_tickers = [item['Ticker'] for item in data["portfolio"]]
        investment = data.get("investment", 1000)  # fallback if missing
        risk_level = data.get("risk_level", "high")

        start_date, end_date = get_dynamic_date_range()

        if risk_level == "low":
            portfolio_df, leftover = generate_kmeans_portfolio(saved_tickers, start_date, end_date, investment)
        else:
            portfolio_df, leftover = fetch_market_data(saved_tickers, start_date, end_date, investment)

        # Save to CSV for pie chart reuse
        portfolio_df.to_csv("portfolio_allocation.csv", index=False)
        pie_chart_path = generate_pie_chart(portfolio_df)

        tickers = portfolio_df['Ticker'].tolist()
        metrics = calculate_risk_metrics(tickers, portfolio_df)

        fiduciary_self = generate_fiduciary_self_assessment(risk_level, portfolio_df)
        return render_template(
            'optimizer.html',
            portfolio=portfolio_df.to_dict(orient='records'),
            leftover=leftover,
            pie_chart=pie_chart_path,
            risk_metrics=metrics,
            fiduciary_self=fiduciary_self
        )

    except Exception as e:
        return f"An error occurred: {e}", 500


def get_dynamic_date_range():
    yesterday = datetime.today() - timedelta(days=1)
    one_year_ago = yesterday - timedelta(days=365)
    return one_year_ago.strftime('%Y-%m-%d'), yesterday.strftime('%Y-%m-%d')





@market_bp.route('/optimizer', methods=['GET', 'POST'])
def optimizer():
 # Retrieve data from session
    auto_select_optimized = session.get('auto_select_optimized', False)
    selected_tickers = session.get('selected_tickers')
    investment = session.get('investment')
    risk_level = session.get('risk_level')

    PREDEFINED_ETFS = ["SPY", "QQQ", "VTI", "IWM", "VOO", "IVV", "VEA", "VWO", "AGG", "VNQ"]


    if auto_select_optimized:
        selected_tickers = PREDEFINED_ETFS

    # Safety check
    if not selected_tickers:
        return redirect(url_for('market.choose_tickers'))
    if not investment:
        return redirect(url_for('market.set_value'))
    
    start_date, end_date = get_dynamic_date_range()
    # If user selects "low risk", use K-Means approach
    if risk_level == "low":
        portfolio_df, leftover = fetch_market_data(selected_tickers, start_date, end_date, investment)
       

    else:  # Use existing optimization for high risk
        portfolio_df, leftover = generate_kmeans_portfolio(selected_tickers, start_date, end_date, investment)

    
    tickers = portfolio_df['Ticker'].tolist()
    metrics = calculate_risk_metrics(tickers, portfolio_df)
    

    fiduciary_self = generate_fiduciary_self_assessment(risk_level, portfolio_df)




    if portfolio_df is None:
        return "Error: Could not optimize portfolio!", 500

    # Save the optimized portfolio to CSV (required for pie chart function)
    portfolio_df.to_csv("portfolio_allocation.csv", index=False)

    # Generate pie chart and get its file path
    pie_chart_path = generate_pie_chart(portfolio_df)

    if request.method == "POST" and "save" in request.form:
        user_id = session.get("user_id")  # Retrieved after user login
        if not user_id:
            return "User not authenticated. Cannot save portfolio.", 401
        save_portfolio_to_firebase(user_id, portfolio_df, leftover, investment, risk_level)
        return redirect(url_for("market.portfolio"))
    


    return render_template(
        'optimizer.html',
        portfolio=portfolio_df.to_dict(orient='records'),
        leftover=leftover,
        pie_chart=pie_chart_path,
        risk_metrics=metrics,
        fiduciary_self=fiduciary_self
    )






