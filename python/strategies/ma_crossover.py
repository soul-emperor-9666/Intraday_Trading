import sys
from pathlib import Path
import json
cwd=Path.cwd()
from collections import deque
import csv

# Adds the parent folder ("project/") to Python's search path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from functions import get_data_by_date
from functions import friction_amount
from functions import add_date

def average(arr,n):
    sum=0
    arr=list(arr)
    for i in arr[::-1][:n]:
        sum+=float(i)
    return sum/n
def ma_crossover(ticker_candles,start,end):
    #Loading paramerters
    with open(cwd/"config"/"settings.json","r") as f:
        settings=json.load(f)
    capital=settings["portfolio"]["initial_capital"]
    max_open_positions=settings["portfolio"]["max_open_positions"]
    short_window=settings["ma_crossover"]["short_window"]
    long_window=settings["ma_crossover"]["long_window"]

    current_date=start
    timestamps=['09:15','10:15','11:15','12:15','13:15','14:15','15:15']
    ticker_deque={ticker:deque(maxlen=long_window) for ticker in ticker_candles.keys()}
    trade_log=[["Date","Capital","Friction","Net PnL"],[current_date,capital,0,0]]
    while current_date!=end:
        data={ticker:get_data_by_date(ticker,current_date,ticker_candles[ticker]) for ticker in ticker_candles.keys()}
        #daily preparations
        total_buy=0
        total_sell=0
        occupied_positions={}
        
        last_known_price={}

        for timestamp in timestamps:
            favourable_positions={}
            ticker_score={}
            for ticker in ticker_candles.keys():
                if len(ticker_deque[ticker])==long_window:
                    crossover_strength=(average(ticker_deque[ticker],short_window)-average(ticker_deque[ticker],long_window))*100/average(ticker_deque[ticker],long_window)
                    ticker_score[crossover_strength]=ticker
            for score in sorted(ticker_score.keys(),reverse=True):
                if score>0.5 and score<1.0 and len(favourable_positions)<max_open_positions:
                    favourable_positions[ticker_score[score]]=score
            #trading with the data analyzed
            #SELL
            for ticker in list(occupied_positions.keys()):
                #Case1. Mandatory square off
                if data[ticker] and timestamp==list(data[ticker].keys())[-1]:
                    sell_price=occupied_positions[ticker]*(1-settings["friction"]["slippage_pct"]/100)*data[ticker][timestamp]["Open"]
                    total_sell+=sell_price
                    capital+=sell_price
                    del occupied_positions[ticker]
                    continue
                '''#Case2. Ticker no longer in top position
                elif ticker not in favourable_positions.keys():
                    if timestamp in data[ticker].keys():
                        sell_price=occupied_positions[ticker]*(1-settings["friction"]["slippage_pct"]/100)*data[ticker][timestamp]["Open"]
                        total_sell+=sell_price
                        capital+=sell_price
                        del occupied_positions[ticker]'''
                #Case2. Stop Loss hit
                if data[ticker] and timestamp in data[ticker] and  timestamp in data[ticker].keys() and average(ticker_deque[ticker],long_window)>=data[ticker][timestamp]["Open"]:
                    sell_price=occupied_positions[ticker]*(1-settings["friction"]["slippage_pct"]/100)*data[ticker][timestamp]["Open"]
                    total_sell+=sell_price
                    capital+=sell_price
                    del occupied_positions[ticker]
            #HOLD
            for ticker in occupied_positions.keys():
                if ticker in favourable_positions.keys():
                    pass
            #BUY
            if capital>=settings["portfolio"]["equity_stop"]:
                for ticker in favourable_positions.keys():
                    if ticker not in occupied_positions.keys() and len(occupied_positions.keys())<max_open_positions:
                        if timestamp in data[ticker].keys():
                            quantity=int(min(capital*settings["portfolio"]["capital_risk_per_trade"]/(100*(data[ticker][timestamp]["Open"]-average(ticker_deque[ticker],long_window))),capital/(max_open_positions*data[ticker][timestamp]["Open"])))
                            if quantity>0:
                                buy_value=int(quantity)*(1+settings["friction"]["slippage_pct"]/100)*data[ticker][timestamp]["Open"]
                                total_buy+=buy_value
                                capital-=buy_value
                                occupied_positions[ticker]=int(quantity)
                                last_known_price[ticker]=data[ticker][timestamp]["Open"] 
            #Updating moving crossover and preparing for next candle
            for ticker in ticker_candles.keys():
                if timestamp in data[ticker].keys():
                    ticker_deque[ticker].append(data[ticker][timestamp]["Close"])
                    last_known_price[ticker]=data[ticker][timestamp]["Close"]
        for ticker in list(occupied_positions.keys()):
            sell_price=occupied_positions[ticker]*(1-settings["friction"]["slippage_pct"]/100)*last_known_price[ticker]
            total_sell+=sell_price
            capital+=sell_price
            del occupied_positions[ticker]
        capital=round(capital-friction_amount(total_buy,total_sell),2)
        trade_log.append([current_date,capital,round(friction_amount(total_buy,total_sell),2),round(capital-trade_log[-1][1],2)])
        print(current_date,capital)
        current_date=add_date(current_date,1)
    with open(cwd/"results"/"ma_crossover.csv",mode="w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f,delimiter=" ")
        writer.writerows(trade_log)

