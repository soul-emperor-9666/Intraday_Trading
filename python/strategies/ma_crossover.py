import sys
from pathlib import Path
# Adds the parent folder to Python's search path
sys.path.append(str(Path(__file__).resolve().parent.parent))

cwd=Path.cwd()
from collections import deque

import csv


from functions import get_data_by_date
from functions import friction_amount
from functions import brokerage_amount
from functions import add_date
from functions import is_weekend
from functions import run_metrics

def average(arr: deque[float],n: int) ->float:
    amount=0
    arr=list(arr)
    for i in arr[::-1][:n]:
        amount+=float(i)
    return amount/n
def ma_crossover(ticker_candles: dict,start: str,end: str, settings: dict):
    #Loading paramerters
    capital=settings["portfolio"]["initial_capital"]
    equity_stop=settings["portfolio"]["equity_stop"]
    long_window=settings["ma_crossover"]["long_window"]
    short_window=settings["ma_crossover"]["short_window"]
    max_open_positions=settings["portfolio"]["max_open_positions"]
    slippage_pct=settings["friction"]["slippage_pct"]
    capital_risk_pct_per_trade=settings["portfolio"]["capital_risk_pct_per_trade"]

    #preparing for day start
    current_date=start
    timestamps=["09:15","10:15","11:15","12:15","13:15","14:15","15:15",]
    ticker_deque={ticker:deque(maxlen=long_window) for ticker in ticker_candles.keys()}
    last_known_value={}
    trade_log=[["Date","Capital","Friction","Net PnL"],[current_date,capital,0,0]]
    trades=[["Date","Time","Portfolio size","Quantity","Price","Friction","Ticker","Reason"]]
    while current_date!=end:
        if is_weekend(current_date):
            current_date=add_date(current_date,1)
            continue
        max_capital_per_stock=int(capital/max_open_positions)
        data={ticker:get_data_by_date(ticker,current_date,ticker_candles[ticker]) for ticker in ticker_candles.keys()}
        positions_held={}
        friction=0
        total_buy=0
        total_sell=0
        for timestamp in timestamps:
            value_held=0
            for ticker in list(positions_held.keys()):
                if timestamp in data[ticker].keys():
                    last_known_value[ticker]=data[ticker][timestamp]["Open"]
                value_held+=positions_held[ticker]*last_known_value[ticker]
            favourable_positions={}
            ticker_score=[]
            for ticker in ticker_candles.keys():
                if len(ticker_deque[ticker])==long_window:
                    crossover_strength=(average(ticker_deque[ticker],short_window)-average(ticker_deque[ticker],long_window))*100/average(ticker_deque[ticker],long_window)
                    ticker_score.append((ticker,crossover_strength))
            ticker_score.sort(key=lambda x: x[1], reverse=True)
            for ticker,score in ticker_score:
                if len(favourable_positions)<max_open_positions and score>settings["ma_crossover"]["score_floor"] and score<settings["ma_crossover"]["score_ceiling"]:
                    favourable_positions[ticker]=score
            #trading with the data analyzed
            #SELL
            #Case1. Manatory Square Off
            if timestamp==settings["strategy"]["square_off_time"]:
                for ticker in list(positions_held.keys()):
                    if timestamp in data[ticker].keys():
                        sell_value=data[ticker][timestamp]["Close"]*(1-slippage_pct/100)*positions_held[ticker]
                        capital+=sell_value
                        total_sell+=sell_value
                        value_held-=sell_value
                        friction+=brokerage_amount(0,sell_value,settings)
                        trades.append([current_date,timestamp,round(capital+value_held,2),positions_held[ticker],round(sell_value,2),friction_amount(0,sell_value,brokerage_amount(0,sell_value,settings),settings),ticker,"Last Candle"])
                        del positions_held[ticker]
            #Case2. Stop Loss hit
            for ticker in list(positions_held.keys()):
                if average(ticker_deque[ticker],short_window)<average(ticker_deque[ticker],long_window) and timestamp in data[ticker].keys():
                    sell_value=data[ticker][timestamp]["Close"]*(1-slippage_pct/100)*positions_held[ticker]
                    capital+=sell_value
                    total_sell+=sell_value
                    value_held-=sell_value
                    friction+=brokerage_amount(0,sell_value,settings)
                    trades.append([current_date,timestamp,round(capital+value_held,2),positions_held[ticker],round(sell_value,2),friction_amount(0,sell_value,brokerage_amount(0,sell_value,settings),settings),ticker,"Stop Loss Hit"])
                    del positions_held[ticker]
                        
                
            #HOLD
            
            #BUY
            if capital+value_held>equity_stop:
                for ticker in favourable_positions.keys():
                    if timestamp in data[ticker].keys() and ticker not in positions_held.keys() and timestamp!="15:15" and len(positions_held)<max_open_positions:
                        try:
                            quantity=int(min(abs((capital*capital_risk_pct_per_trade/100)/(data[ticker][timestamp]["Open"]-average(ticker_deque[ticker],short_window))),abs(max_capital_per_stock/data[ticker][timestamp]["Open"])))
                        except ZeroDivisionError:
                            quantity=0
                        if quantity>0:
                            buy_value=data[ticker][timestamp]["Open"]*quantity*(1+slippage_pct/100)
                            friction+=brokerage_amount(buy_value,0,settings)
                            total_buy+=buy_value
                            value_held+=buy_value
                            capital-=buy_value
                            positions_held[ticker]=quantity
                            trades.append([current_date,timestamp,round(capital+value_held,2),positions_held[ticker],round(buy_value,2),friction_amount(buy_value,0,brokerage_amount(buy_value,0,settings),settings),ticker,"Bought"])
            #Updating moving crossover and preparing for next candle
            for ticker in ticker_candles.keys():
                if timestamp in data[ticker].keys():
                    ticker_deque[ticker].append(data[ticker][timestamp]["Close"])
                    last_known_value[ticker]=data[ticker][timestamp]["Close"]
            
        #SELL mandatory SquareOff
        for ticker in list(positions_held.keys()):
            sell_value=last_known_value[ticker]*(1-slippage_pct/100)*positions_held[ticker]
            capital+=sell_value
            total_sell+=sell_value
            value_held-=sell_value
            friction+=brokerage_amount(0,sell_value,settings)
            trades.append([current_date,timestamp,round(capital+value_held,2),positions_held[ticker],round(sell_value,2),friction_amount(0,sell_value,brokerage_amount(0,sell_value,settings),settings),ticker,"End of Day Square Off"])
            del positions_held[ticker]
        friction=friction_amount(total_buy,total_sell,friction,settings)
        capital=round(capital-friction,2)
        trade_log.append([current_date,capital,round(friction),round(capital-trade_log[-1][1],2)])
        print(current_date,capital)
        current_date=add_date(current_date,1)

    #Logging the trade results
    with open(cwd/"results"/"ma_crossover.csv",mode="w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerows(trade_log)
    with open(cwd/"results"/"trades_ma_crossover.csv",mode="w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f)
            writer.writerows(trades)
    #Running metrics
    run_metrics(trades,settings)
    

