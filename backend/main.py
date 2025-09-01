from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
from scipy.interpolate import interp1d
import yfinance as yf
import numpy as np
from fastapi.responses import JSONResponse

app = FastAPI()

# ----------------- CORS -----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"], # Allow all methods for simplicity during development
    allow_headers=["*"], # Allow all headers
)

# ----------------- Funkcje -----------------
def filter_dates(dates):
    today = datetime.today().date()
    cutoff_date = today + timedelta(days=45)
    sorted_dates = sorted(datetime.strptime(date, "%Y-%m-%d").date() for date in dates)

    arr = []
    for i, date in enumerate(sorted_dates):
        if date >= cutoff_date:
            arr = [d.strftime("%Y-%m-%d") for d in sorted_dates[:i+1]]
            break

    if arr:
        if arr[0] == today.strftime("%Y-%m-%d"):
            return arr[1:]
        return arr

    raise ValueError("No date 45 days or more in the future found.")

def yang_zhang(price_data, window=30, trading_periods=252, return_last_only=True):
    log_ho = (price_data['High'] / price_data['Open']).apply(np.log)
    log_lo = (price_data['Low'] / price_data['Open']).apply(np.log)
    log_co = (price_data['Close'] / price_data['Open']).apply(np.log)
    
    log_oc = (price_data['Open'] / price_data['Close'].shift(1)).apply(np.log)
    log_oc_sq = log_oc**2
    
    log_cc = (price_data['Close'] / price_data['Close'].shift(1)).apply(np.log)
    log_cc_sq = log_cc**2
    
    rs = log_ho * (log_ho - log_co) + log_lo * (log_lo - log_co)
    
    close_vol = log_cc_sq.rolling(window=window).sum() * (1.0 / (window - 1.0))
    open_vol = log_oc_sq.rolling(window=window).sum() * (1.0 / (window - 1.0))
    window_rs = rs.rolling(window=window).sum() * (1.0 / (window - 1.0))

    k = 0.34 / (1.34 + ((window + 1) / (window - 1)))
    result = (open_vol + k * close_vol + (1 - k) * window_rs).apply(np.sqrt) * np.sqrt(trading_periods)

    return result.iloc[-1] if return_last_only else result.dropna()

def build_term_structure(days, ivs):
    days = np.array(days)
    ivs = np.array(ivs)
    sort_idx = days.argsort()
    days = days[sort_idx]
    ivs = ivs[sort_idx]

    spline = interp1d(days, ivs, kind='linear', fill_value="extrapolate")

    def term_spline(dte):
        if dte < days[0]:
            return ivs[0]
        elif dte > days[-1]:
            return ivs[-1]
        else:
            return float(spline(dte))

    return term_spline

def get_current_price(ticker):
    todays_data = ticker.history(period='1d')
    if not todays_data.empty:
        # Use .iloc[0] for positional access to avoid the FutureWarning
        return todays_data['Close'].iloc[0]
    return None

def compute_recommendation(ticker):
    try:
        ticker = ticker.strip().upper()
        if not ticker:
            return {"error": "No stock symbol provided."}

        stock = yf.Ticker(ticker)
        # Check if stock has options at all
        try:
            # Accessing options property directly can sometimes trigger an error if no options
            if not stock.options: 
                 return {"error": f"No options found for stock symbol '{ticker}'."}
        except IndexError: # yfinance can raise IndexError if there are no options
             return {"error": f"No options found for stock symbol '{ticker}'."}
        
        # Ensure exp_dates are strings for filter_dates
        exp_dates = filter_dates(list(stock.options))
        
        if not exp_dates:
            return {"error": f"No eligible option expiration dates found for '{ticker}' (at least 45 days out)."}

        options_chains = {exp_date: stock.option_chain(exp_date) for exp_date in exp_dates}

        underlying_price = get_current_price(stock)
        if underlying_price is None:
            return {"error": "Unable to retrieve underlying stock price."}

        atm_iv = {}
        straddle = None
        
        # Iterate through expiration dates to find ATM IV and straddle for the nearest
        first_exp_date_processed = False
        for exp_date in exp_dates: # Use the filtered and sorted exp_dates
            chain = options_chains.get(exp_date)
            if not chain:
                continue

            calls = chain.calls
            puts = chain.puts
            if calls.empty or puts.empty:
                continue

            # Find ATM strike
            call_idx = (calls['strike'] - underlying_price).abs().idxmin()
            put_idx = (puts['strike'] - underlying_price).abs().idxmin()

            # Ensure the indices are valid before accessing
            if call_idx not in calls.index or put_idx not in puts.index:
                continue

            call_iv = calls.loc[call_idx, 'impliedVolatility']
            put_iv = puts.loc[put_idx, 'impliedVolatility']
            
            # Filter out infinite or NaN IVs
            if np.isinf(call_iv) or np.isnan(call_iv) or np.isinf(put_iv) or np.isnan(put_iv):
                continue

            atm_iv_value = (call_iv + put_iv) / 2.0
            atm_iv[exp_date] = atm_iv_value

            if not first_exp_date_processed:
                call_bid, call_ask = calls.loc[call_idx, ['bid', 'ask']]
                put_bid, put_ask = puts.loc[put_idx, ['bid', 'ask']]
                
                # Check for None values for bid/ask before averaging
                call_mid = (call_bid + call_ask) / 2 if call_bid is not None and call_ask is not None and not np.isnan(call_bid) and not np.isnan(call_ask) else None
                put_mid = (put_bid + put_ask) / 2 if put_bid is not None and put_ask is not None and not np.isnan(put_bid) and not np.isnan(put_ask) else None
                
                if call_mid is not None and put_mid is not None:
                    straddle = call_mid + put_mid
                first_exp_date_processed = True

        if not atm_iv:
            return {"error": "Could not determine ATM IV for any eligible expiration dates."}

        today = datetime.today().date()
        dtes, ivs = [], []
        # Sort by date for term structure building
        sorted_atm_iv_items = sorted(atm_iv.items())

        for exp_date_str, iv in sorted_atm_iv_items:
            days_to_expiry = (datetime.strptime(exp_date_str, "%Y-%m-%d").date() - today).days
            if days_to_expiry > 0: # Only consider future dates
                dtes.append(days_to_expiry)
                ivs.append(iv)
        
        if len(dtes) < 2:
            return {"error": "Not enough valid expiration dates to build a term structure for analysis."}


        term_spline = build_term_structure(dtes, ivs)
        
        # Ensure dtes[0] is not 0 for the slope calculation, or handle it
        # Assuming dtes[0] will be the nearest expiration date, which should be > 0 due to filter_dates and the check above
        if dtes[0] >= 45: # Handle cases where the closest DTE is already far out
             ts_slope_0_45 = 0 # Or some other sensible default if no 0-45 range
        else:
            ts_slope_0_45 = (term_spline(45) - term_spline(dtes[0])) / (45 - dtes[0])


        price_history = stock.history(period='3mo')
        if price_history.empty:
            return {"error": "Could not retrieve historical price data for volatility calculation."}
            
        # Ensure there's enough data for yang_zhang to compute (at least `window` + 1 rows)
        if len(price_history) < 31: # window=30, so need at least 31 rows
             return {"error": "Not enough historical data for volatility calculation."}

        # Calculate historical volatility using Yang-Zhang
        rv30 = yang_zhang(price_history)
        
        if np.isnan(rv30) or rv30 == 0:
            return {"error": "Could not calculate historical volatility (RV30)."}

        iv30_value = term_spline(30)
        
        if np.isnan(iv30_value) or iv30_value == 0:
            return {"error": "Could not calculate implied volatility (IV30)."}

        iv30_rv30_ratio = iv30_value / rv30

        avg_volume = price_history['Volume'].rolling(30).mean().dropna().iloc[-1] if not price_history.empty else 0
        expected_move = f"{round(straddle / underlying_price * 100, 2)}%" if straddle is not None else "N/A"

        return {
            'avg_volume': bool(avg_volume >= 1500000), # Cast to standard Python bool
            'iv30_rv30': bool(iv30_rv30_ratio >= 1.25), # Cast to standard Python bool
            'ts_slope_0_45': bool(ts_slope_0_45 <= -0.00406), # Cast to standard Python bool
            'expected_move': expected_move
        }

    except Exception as e:
        # It's good practice to log the actual exception for debugging
        print(f"Error in compute_recommendation: {e}")
        return {"error": f"Error occurred processing: {str(e)}"}

# ----------------- Endpoint POST -----------------
@app.post("/recommendation")
async def post_recommendation(req: Request):
    data = await req.json()
    symbol = data.get("symbol", "")
    return compute_recommendation(symbol)

# The OPTIONS method is typically handled by CORSMiddleware, but if explicitly needed:
@app.options("/recommendation")
async def options_recommendation():
    # This will be overridden by CORSMiddleware if it's working correctly
    # But if not, this acts as a fallback or explicit definition.
    # The CORSMiddleware is designed to add necessary Access-Control-* headers.
    return JSONResponse(status_code=200, content={})