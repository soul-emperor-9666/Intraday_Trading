#1. Importing settings and parameters
import json
from pathlib import Path
import csv
from niftystocks import ns
import yfinance as yf
from python.functions import download_data
from python.functions import refine_data
from python.functions import plot_graph
from python.strategies.ma_crossover import ma_crossover
def main():
    
    cwd=Path.cwd()
    Path(cwd/"data"/"raw").mkdir(parents=True, exist_ok=True)
    Path(cwd/"data"/"processed").mkdir(parents=True, exist_ok=True)
    Path(cwd/"results").mkdir(parents=True, exist_ok=True)

    with open(cwd/"config"/"settings.json") as f:
        settings=json.load(f)

    start=settings["data"]["start_date"]
    end=settings["data"]["end_date"]
    interval=settings["data"]["interval"]

    #2. Dowload data
    #Dowloading tickers symbols and saving it in csv file
    
    tickers=ns.get_nifty50_with_ns()
    #Handling edge cases- 1. TATAMOTORS demerged into TMPV and TMCV 2. HDFC changed to HDFCBANK
    if "TATAMOTORS.NS" in tickers:
        tickers.remove("TATAMOTORS.NS")
    tickers.append("TMPV.NS")
    tickers.append("TMCV.NS")

    if "HDFC.NS" in tickers:
        tickers.remove("HDFC.NS")
    tickers.append("HDFCBANK.NS")

    tickers=sorted(list(set(tickers)))
    with open(cwd/"config"/"Tickers.csv",mode="w",newline="",encoding="utf-8" ) as f:
        writer=csv.writer(f)
        writer.writerows([ticker] for ticker in tickers)

    #Loading ticker symbols stored in file
    with open(cwd/"config"/"Tickers.csv",mode="r",newline="",encoding="utf-8") as f:
        reader=csv.reader(f)
        tickers=[]
        for row in reader:
            tickers.append(row[0])

    #Dowloading data from yfinance
    
    for ticker in tickers:
        download_data(ticker,start,end,interval,cwd/"data"/"raw"/f'{ticker}.csv')
    #Handling edge cases: WIPRO was delisted on 30th sept 2026 and BSE was included
    tickers.append("WIPRO.NS")
    tickers.append("BSE.NS")
    tickers=sorted(list(set(tickers)))

    download_data("WIPRO.NS",start,"2026-09-30",interval,cwd/"data"/"raw"/"WIPRO.NS.csv")
    download_data("BSE.NS","2026-09-30",end,interval,cwd/"data"/"raw"/"BSE.NS.csv")
    
    #3. Refining the data
    ticker_candles={ticker:0 for ticker in tickers} 
    for ticker in tickers:
        refine_data(cwd/"data"/"raw"/f"{ticker}.csv",cwd/"data"/"processed"/f"{ticker}.csv",ticker_candles)
    #4.1. ma_crossover
    ma_crossover(ticker_candles,start,end, settings)
    plot_graph(cwd/"results"/"ma_crossover.csv",cwd/"results"/"ma_crossover.png")
if __name__=="__main__":
    main()
