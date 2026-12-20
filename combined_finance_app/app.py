"""
COMBINED FINANCIAL CRISIS & RECOVERY SIMULATOR (v2 - Expanded Module 2)
Modules 1, 2, and 3 unified with a Dashboard Homepage & SQLite Database (finance.db)

Run:  py app.py   (or python app.py)
Open: http://127.0.0.1:5000
"""
from flask import Flask, render_template, request, jsonify
import sqlite3
import json
import math

from market import get_market
from advice import build_advice, level_for

app = Flask(__name__)
app.secret_key = "financial-crisis-student-project-change-this-key"
DB_NAME = "finance.db"

ACTION_NAMES = {"1": "Reduce expenses", "2": "Increase revenue", "3": "Add investment"}

CRISIS_CATALOG = {
    "1": {
        "name": "Market Demand Drop (-20% Sales)",
        "category": "Revenue Shock",
        "description": "Customer demand falls sharply due to market slowdown or new competitors, cutting monthly income by 20%.",
    },
    "2": {
        "name": "Inflation & Utility Spike (+15% Expenses)",
        "category": "Cost Shock",
        "description": "Electricity, fuel, and supplier costs jump across the board, increasing total monthly expenses by 15%.",
    },
    "3": {
        "name": "Unexpected Loan / Debt Repayment",
        "category": "Debt & Liquidity Shock",
        "description": "A sudden loan installment or penalty is added directly to your monthly fixed expenses.",
    },
    "4": {
        "name": "Severe Economic Recession (-35% Sales & +10% Costs)",
        "category": "Double-Hit Macro Crisis",
        "description": "A major downturn hits both sides at once: sales drop by 35% while operating costs rise by 10%.",
    },
    "5": {
        "name": "Supply Chain & Raw Material Disruption (+25% Expenses)",
        "category": "Operations Shock",
        "description": "Import restrictions or supplier shortages force you to pay 25% more for raw materials and logistics.",
    },
    "6": {
        "name": "Major Client Loss / Tax Penalty (One-Time Cash Hit + 15% Sales Drop)",
        "category": "Client & Compliance Shock",
        "description": "Losing a key client reduces monthly sales by 15% and adds an immediate monthly compliance/legal expense.",
    },
    "7": {
        "name": "Custom Crisis Simulator (Your Own % Drop & Cost Rise)",
        "category": "Custom Stress Test",
        "description": "Set your own custom percentage drop in income, percentage rise in expenses, and extra monthly cost.",
    },
}


# ==========================================
# DATABASE SETUP & HELPERS (SQLite)
# ==========================================
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create finance.db and the simulator table automatically on startup."""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS simulator_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            company_json TEXT,
            crisis_json TEXT,
            crisis_log_json TEXT,
            m3_start_json TEXT,
            m3_last_json TEXT,
            m3_log_json TEXT
        )
    """)
    # Ensure column exists if upgrading from an older finance.db
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(simulator_state)").fetchall()]
    if "crisis_log_json" not in cols:
        conn.execute("ALTER TABLE simulator_state ADD COLUMN crisis_log_json TEXT")

    conn.execute("INSERT OR IGNORE INTO simulator_state (id) VALUES (1)")
    conn.commit()
    conn.close()


def read_state_row():
    conn = get_db()
    row = conn.execute("SELECT * FROM simulator_state WHERE id = 1").fetchone()
    conn.close()
    return {
        "company": json.loads(row["company_json"]) if row["company_json"] else None,
        "crisis_data": json.loads(row["crisis_json"]) if row["crisis_json"] else None,
        "crisis_log": json.loads(row["crisis_log_json"]) if row["crisis_log_json"] else [],
        "m3_start": json.loads(row["m3_start_json"]) if row["m3_start_json"] else None,
        "m3_last": json.loads(row["m3_last_json"]) if row["m3_last_json"] else None,
        "m3_log": json.loads(row["m3_log_json"]) if row["m3_log_json"] else [],
    }


def save_state_field(field_name, value):
    conn = get_db()
    serialized = json.dumps(value) if value is not None else None
    conn.execute(f"UPDATE simulator_state SET {field_name} = ? WHERE id = 1", (serialized,))
    conn.commit()
    conn.close()


# ==========================================
# WEBSITE PAGE ROUTES
# ==========================================
@app.route("/", methods=["GET"])
def dashboard():
    return render_template("dashboard.html")


@app.route("/company-setup", methods=["GET"])
def module1_page():
    return render_template("module1.html")


@app.route("/crisis-simulator", methods=["GET"])
def module2_page():
    return render_template("module2.html")


@app.route("/recovery-planner", methods=["GET"])
def module3_page():
    return render_template("module3.html")


@app.route("/api/dashboard-summary", methods=["GET"])
def dashboard_summary():
    db_state = read_state_row()
    company = db_state["company"]
    crisis = db_state["crisis_data"]
    level = level_for(crisis["profit"]) if crisis else None
    return jsonify({
        "company": company,
        "crisis": crisis,
        "level": level,
        "crisis_count": len(db_state["crisis_log"]),
        "log_count": len(db_state["m3_log"]),
    })


@app.route("/api/reset", methods=["POST"])
def reset_database():
    save_state_field("company_json", None)
    save_state_field("crisis_json", None)
    save_state_field("crisis_log_json", [])
    save_state_field("m3_start_json", None)
    save_state_field("m3_last_json", None)
    save_state_field("m3_log_json", [])
    return jsonify({"ok": True})


# ==========================================
# MODULE 1 - COMPANY REGISTRATION (Hanzala)
# ==========================================
def company_setup(data):
    try:
        name = str(data.get("name", "")).strip()
        business = str(data.get("business", "")).strip()
        employees = int(data.get("employees") or 0)
        investment = float(data.get("investment") or 0)
        sales = float(data.get("sales") or 0)
        other_income = float(data.get("other_income") or 0)
        salaries = float(data.get("salaries") or 0)
        rent = float(data.get("rent") or 0)
        bills = float(data.get("bills") or 0)
        other_expenses = float(data.get("other_expenses") or 0)
    except (TypeError, ValueError):
        raise ValueError("Please enter valid numbers in all financial fields.")

    if not name or not business:
        raise ValueError("Company name and business type are required.")

    amounts = [investment, sales, other_income, salaries, rent, bills, other_expenses]
    if employees < 0 or any(not math.isfinite(x) or x < 0 for x in amounts):
        raise ValueError("Employees and financial amounts cannot be negative.")

    total_income = sales + other_income
    total_expenses = salaries + rent + bills + other_expenses
    profit = total_income - total_expenses

    if profit > 0:
        status = "Financially Stable"
    elif profit == 0:
        status = "Break Even"
    else:
        status = "Financial Warning"

    company = {
        "name": name,
        "business": business,
        "employees": employees,
        "income": total_income,
        "expenses": total_expenses,
        "profit": profit,
        "investment": investment,
    }
    return company, status


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    try:
        company, status = company_setup(data)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    save_state_field("company_json", company)
    save_state_field("crisis_json", None)
    save_state_field("crisis_log_json", [])
    save_state_field("m3_last_json", None)
    save_state_field("m3_log_json", [])

    return jsonify({**company, "company": company["name"], "status": status})


@app.route("/company", methods=["GET"])
def get_company():
    state = read_state_row()
    return jsonify({
        "company": state["company"],
        "crisis_data": state["crisis_data"],
        "crisis_log": state["crisis_log"],
        "catalog": CRISIS_CATALOG,
    })


# ==========================================
# MODULE 2 - EXPANDED CRISIS MANAGEMENT
# ==========================================
def read_amount(value, label, allow_zero=True):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("Please enter a valid number for " + label + ".")
    if not math.isfinite(number) or number < 0 or (not allow_zero and number <= 0):
        msg = "cannot be negative." if allow_zero else "must be greater than zero."
        raise ValueError(label.capitalize() + " " + msg)
    return number


def crisis_management(base_state, choice, loan=0, custom_sales_drop=0, custom_cost_rise=0):
    """Apply one of the 7 crisis scenarios to the chosen baseline (original or stacked)."""
    choice = str(choice)
    if choice not in CRISIS_CATALOG:
        raise ValueError("Please select a valid crisis scenario.")

    income = float(base_state["income"])
    expenses = float(base_state["expenses"])
    extra_note = ""

    if choice == "1":
        income = income * 0.80
        extra_note = "Sales dropped by 20%"
    elif choice == "2":
        expenses = expenses * 1.15
        extra_note = "Expenses rose by 15%"
    elif choice == "3":
        loan_val = read_amount(loan, "loan payment", allow_zero=False)
        expenses = expenses + loan_val
        extra_note = f"Added Rs. {loan_val:,.0f} monthly loan payment"
    elif choice == "4":
        income = income * 0.65
        expenses = expenses * 1.10
        extra_note = "Recession hit: -35% sales and +10% expenses"
    elif choice == "5":
        expenses = expenses * 1.25
        extra_note = "Supply chain shock: +25% operating costs"
    elif choice == "6":
        penalty_val = read_amount(loan, "penalty / client loss cost", allow_zero=False)
        income = income * 0.85
        expenses = expenses + penalty_val
        extra_note = f"Lost major client (-15% sales) + Rs. {penalty_val:,.0f} extra cost"
    elif choice == "7":
        drop_pct = read_amount(custom_sales_drop, "sales drop percentage", allow_zero=True)
        rise_pct = read_amount(custom_cost_rise, "expense increase percentage", allow_zero=True)
        extra_cost = read_amount(loan, "extra fixed cost", allow_zero=True)
        if drop_pct > 100:
            raise ValueError("Sales drop percentage cannot exceed 100%.")
        if drop_pct == 0 and rise_pct == 0 and extra_cost == 0:
            raise ValueError("Enter at least one non-zero value for your custom crisis.")
        income = income * (1.0 - drop_pct / 100.0)
        expenses = expenses * (1.0 + rise_pct / 100.0) + extra_cost
        extra_note = f"Custom shock: -{drop_pct:.1f}% sales, +{rise_pct:.1f}% costs, +Rs. {extra_cost:,.0f} fixed cost"

    new_profit = income - expenses
    if new_profit < 0:
        level = "HIGH"
    elif new_profit < 50000:
        level = "MEDIUM"
    else:
        level = "LOW"

    crisis_data = {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "profit": round(new_profit, 2),
        "scenario_name": CRISIS_CATALOG[choice]["name"],
        "note": extra_note,
    }
    return crisis_data, level


@app.route("/crisis", methods=["POST"])
def apply_crisis():
    data = request.get_json(silent=True) or {}
    state = read_state_row()
    company = state["company"]

    if not company:
        try:
            income = read_amount(data.get("income"), "income")
            expenses = read_amount(data.get("expenses"), "expenses")
        except ValueError as error:
            return jsonify({"error": "Save company details in Module 1 first, "
                                     "or enter income and expenses. " + str(error)}), 400
        company = {
            "name": "Manual entry",
            "business": "General",
            "employees": 0,
            "investment": 0,
            "income": income,
            "expenses": expenses,
            "profit": income - expenses,
        }
        save_state_field("company_json", company)

    # Support either "single" (reset to original company) or "stack" (compound onto existing crisis)
    mode = str(data.get("mode", "single"))
    if mode == "stack" and state["crisis_data"]:
        base_state = state["crisis_data"]
        log = list(state["crisis_log"])
    else:
        base_state = company
        log = []

    try:
        crisis_data, level = crisis_management(
            base_state,
            data.get("choice"),
            loan=data.get("loan", 0),
            custom_sales_drop=data.get("custom_sales_drop", 0),
            custom_cost_rise=data.get("custom_cost_rise", 0),
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    # Calculate emergency cash runway based on initial investment / cash reserve
    investment = float(company.get("investment") or 0)
    monthly_burn = max(0.0, -crisis_data["profit"])
    if monthly_burn == 0:
        runway_text = "Infinite (company is still profitable or breaking even)"
    elif investment <= 0:
        runway_text = "0 months (no initial cash reserve recorded in Module 1)"
    else:
        months = investment / monthly_burn
        runway_text = f"{months:.1f} months before initial investment (Rs. {investment:,.0f}) runs out"

    log.append({
        "scenario": crisis_data["scenario_name"],
        "note": crisis_data["note"],
        "profit_after": crisis_data["profit"],
        "level": level,
    })

    save_state_field("crisis_json", crisis_data)
    save_state_field("crisis_log_json", log)

    return jsonify({
        "original": {
            "income": company["income"],
            "expenses": company["expenses"],
            "profit": company["profit"],
        },
        "before_step": {
            "income": base_state["income"],
            "expenses": base_state["expenses"],
            "profit": base_state["profit"],
        },
        "income": crisis_data["income"],
        "expenses": crisis_data["expenses"],
        "profit": crisis_data["profit"],
        "profit_drop": round(company["profit"] - crisis_data["profit"], 2),
        "level": level,
        "scenario_name": crisis_data["scenario_name"],
        "note": crisis_data["note"],
        "runway": runway_text,
        "crisis_log": log,
    })


@app.route("/crisis/clear", methods=["POST"])
def clear_crisis():
    """Clear active crisis in Module 2 back to the clean Module 1 company state."""
    save_state_field("crisis_json", None)
    save_state_field("crisis_log_json", [])
    save_state_field("m3_start_json", None)
    save_state_field("m3_last_json", None)
    save_state_field("m3_log_json", [])
    return jsonify({"ok": True})


# ==========================================
# MODULE 3 - RECOVERY SIMULATOR (Janbaz)
# ==========================================
def recovery_simulator(crisis_data, choice, amount):
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("Please enter a valid recovery amount.")
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Recovery amount must be greater than zero.")

    income = float(crisis_data["income"])
    expenses = float(crisis_data["expenses"])

    if str(choice) == "1":
        if amount > expenses:
            raise ValueError("Expense reduction cannot be greater than current expenses.")
        expenses = expenses - amount
    elif str(choice) == "2":
        income = income + amount
    elif str(choice) == "3":
        income = income + amount
    else:
        raise ValueError("Please select a valid recovery strategy.")

    final_profit = income - expenses
    if final_profit > 0:
        status = "Company Successfully Recovered!"
    elif final_profit == 0:
        status = "Company Reached Break-Even!"
    else:
        status = "Company Is Still In Crisis!"

    return {"income": income, "expenses": expenses, "profit": final_profit}, status


def sync_state():
    db_state = read_state_row()
    current = db_state["crisis_data"]
    if not current:
        return None, None, None

    if current != db_state["m3_last"]:
        save_state_field("m3_start_json", current)
        save_state_field("m3_log_json", [])
        save_state_field("m3_last_json", current)
        db_state = read_state_row()

    company = db_state["company"] or {
        "name": "Manual entry",
        "income": current["income"],
        "expenses": current["expenses"],
        "profit": current["profit"],
    }
    return company, db_state["m3_start"], current


@app.route("/state", methods=["GET"])
def state():
    company, start, current = sync_state()
    if not current:
        return jsonify({"has_crisis": False})
    db_state = read_state_row()
    return jsonify({
        "has_crisis": True,
        "company": company,
        "crisis_start": start,
        "current": current,
        "level": level_for(current["profit"]),
        "log": db_state["m3_log"],
    })


@app.route("/state/manual", methods=["POST"])
def manual_state():
    data = request.get_json(silent=True) or {}
    try:
        income = float(data.get("income"))
        expenses = float(data.get("expenses"))
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter valid numbers for income and expenses."}), 400
    if not (math.isfinite(income) and math.isfinite(expenses)) or income < 0 or expenses < 0:
        return jsonify({"error": "Income and expenses cannot be negative."}), 400
    save_state_field("crisis_json", {"income": income, "expenses": expenses, "profit": income - expenses})
    save_state_field("m3_last_json", None)
    return jsonify({"ok": True})


@app.route("/market", methods=["GET"])
def market():
    return jsonify(get_market(force=request.args.get("refresh") == "1"))


@app.route("/advice", methods=["GET"])
def advice():
    company, start, current = sync_state()
    if not current:
        return jsonify({"error": "Apply a crisis in Module 2 first."}), 400
    analysis, suggestions = build_advice(company, start, current, get_market())
    return jsonify({"analysis": analysis, "suggestions": suggestions})


@app.route("/recovery", methods=["POST"])
def apply_recovery():
    company, start, current = sync_state()
    if not current:
        return jsonify({"error": "Please apply a crisis before testing recovery."}), 400

    data = request.get_json(silent=True) or {}
    choice = str(data.get("choice"))
    try:
        updated, status = recovery_simulator(current, choice, data.get("amount", 0))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db_state = read_state_row()
    log = db_state["m3_log"]
    log.append({
        "action": ACTION_NAMES[choice],
        "amount": float(data.get("amount")),
        "profit_after": updated["profit"],
    })

    save_state_field("crisis_json", updated)
    save_state_field("m3_last_json", updated)
    save_state_field("m3_log_json", log)

    return jsonify({
        "before": current,
        "income": updated["income"],
        "expenses": updated["expenses"],
        "profit": updated["profit"],
        "status": status,
        "action": ACTION_NAMES[choice],
        "amount": float(data.get("amount")),
    })


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
