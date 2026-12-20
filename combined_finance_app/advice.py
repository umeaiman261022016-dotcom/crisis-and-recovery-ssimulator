"""
Analyses Module 1 (company) + Module 2 (crisis result) and builds suggestions
that use the real market figures from market.py.
"""
import math

SAFE_PROFIT = 50000   # same LOW / MEDIUM boundary used in Module 2


def rs(value):
    return "Rs. {:,.0f}".format(value)


def level_for(profit):
    if profit < 0:
        return "HIGH"
    if profit < SAFE_PROFIT:
        return "MEDIUM"
    return "LOW"


def difficulty(pct):
    if pct <= 5:
        return "Easy"
    if pct <= 12:
        return "Moderate"
    if pct <= 20:
        return "Hard"
    return "Very hard"


def pct_change(old, new):
    return 0.0 if not old else (new - old) / old * 100.0


def build_advice(company, start, current, market):
    items = market["items"]
    rate = items["policy_rate"]["value"]
    infl = items["inflation"]["value"]
    rate_src = "{} {}% ({}, {})".format(items["policy_rate"]["label"], rate,
                                        items["policy_rate"]["source"], items["policy_rate"]["as_of"])
    infl_src = "Inflation {}% ({}, {})".format(infl, items["inflation"]["source"], items["inflation"]["as_of"])
    sectors = market["sectors"]
    sector_src = "Price rises: " + ", ".join("{} +{}%".format(s["name"].lower(), s["value"])
                                             for s in sectors["items"]) + \
                 " ({}, {})".format(sectors["source"], sectors["as_of"])

    income = float(current["income"])
    expenses = float(current["expenses"])
    profit = float(current["profit"])

    analysis = {
        "original": {k: company[k] for k in ("income", "expenses", "profit")},
        "crisis_start": start,
        "current": {"income": income, "expenses": expenses, "profit": profit},
        "level": level_for(profit),
        "income_change_pct": round(pct_change(company["income"], income), 1),
        "expense_change_pct": round(pct_change(company["expenses"], expenses), 1),
        "profit_lost": company["profit"] - profit,
        "cost_ratio": round(expenses / income * 100, 1) if income else None,
    }

    if profit < 0:
        target = -profit
        target_name = "break even"
    elif profit < SAFE_PROFIT:
        target = SAFE_PROFIT - profit
        target_name = "reach the safe profit level of " + rs(SAFE_PROFIT)
    else:
        target = 0.0
        target_name = ""

    analysis["target"] = target
    analysis["target_name"] = target_name

    suggestions = []

    if target == 0:
        reserve = expenses * 3
        mtb = items["mtb_12m"]
        suggestions.append({
            "id": "buffer", "title": "Build a three-month cash reserve",
            "badge": "Recommended",
            "why": "Your business is at LOW crisis level. A reserve of {} (three months of expenses) "
                   "protects you from the next shock. A 12-month government T-bill currently yields "
                   "{}%, which is above inflation of {}%, so idle cash can still keep its value."
                   .format(rs(reserve), mtb["value"], infl),
            "evidence": [infl_src, "{} {}% ({}, {})".format(mtb["label"], mtb["value"], mtb["source"], mtb["as_of"])],
            "steps": None,
        })
        return analysis, suggestions

    cut = math.ceil(target)
    if cut <= expenses:
        pct = cut / expenses * 100
        suggestions.append({
            "id": "cut", "title": "Cut costs by " + rs(cut), "badge": difficulty(pct),
            "why": "To {} you must trim {}, which is {:.1f}% of your monthly expenses. Fuel, power and transport "
                   "prices are rising, so do not count on bills falling: look at costs you control, such as "
                   "waste, supplier terms and overtime.".format(target_name, rs(cut), pct),
            "evidence": [sector_src],
            "steps": [{"choice": "1", "amount": cut}],
        })
    else:
        suggestions.append({
            "id": "cut", "title": "Cutting costs alone is not enough", "badge": "Not possible alone",
            "why": "The gap of {} is bigger than all your monthly expenses ({}). You need more income as well."
                   .format(rs(target), rs(expenses)),
            "evidence": [], "steps": None,
        })

    raise_amt = math.ceil(target)
    infl_gain = income * infl / 100.0
    pct_inc = raise_amt / income * 100 if income else 0
    covers = infl_gain >= target
    suggestions.append({
        "id": "revenue", "title": "Raise revenue by " + rs(raise_amt), "badge": difficulty(pct_inc),
        "why": "This needs {:.1f}% more income. Inflation is {}%, so a price rise of that size would add about {} "
               "a month. {} Some customers may buy less after a price rise, so test it on a few products first."
               .format(pct_inc, infl, rs(infl_gain),
                       "That alone would close the gap." if covers else "That covers part of the gap, not all of it."),
        "evidence": [infl_src],
        "steps": [{"choice": "2", "amount": raise_amt}],
    })

    need6 = math.ceil(target) * 6
    interest = need6 * rate / 100.0
    real_rate = rate - infl
    suggestions.append({
        "id": "borrow", "title": "Use a loan only as a bridge", "badge": "Risky",
        "why": "Covering six months of this shortfall needs about {}. At the policy rate of {}% that costs at least "
               "{} in interest per year (bank loans are usually priced above the policy rate). After inflation "
               "the real rate is only about {:.2f}%, so borrowing is cheap on paper but still adds a fixed "
               "monthly payment to a business that is already short of cash. Use it to buy time for a real fix, "
               "not as the fix.".format(rs(need6), rate, rs(interest), real_rate),
        "evidence": [rate_src, infl_src],
        "steps": None,
    })

    price_part = min(infl_gain, target)
    price_part = math.ceil(price_part) if price_part > 0 else 0
    cost_part = max(0, math.ceil(target) - price_part)
    steps = []
    if price_part > 0:
        steps.append({"choice": "2", "amount": price_part})
    if cost_part > 0 and cost_part <= expenses:
        steps.append({"choice": "1", "amount": cost_part})
    if steps:
        parts = []
        if price_part > 0:
            parts.append("raise prices in line with inflation (about {})".format(rs(price_part)))
        if cost_part > 0:
            parts.append("cut costs by {} ({:.1f}% of expenses)".format(rs(cost_part), cost_part / expenses * 100))
        suggestions.insert(0, {
            "id": "plan", "title": "Combined plan: " + " and ".join(parts), "badge": "Recommended",
            "why": "Spreading the fix over price and cost is easier than asking one lever to do everything. "
                   "Together these steps close the gap to {}.".format(target_name),
            "evidence": [infl_src, sector_src],
            "steps": steps,
        })

    return analysis, suggestions
