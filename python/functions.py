import yfinance as yf
import csv
from datetime import datetime,timedelta
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import statistics
cwd=Path.cwd()
def download_data(ticker: str,start: str,end: str,interval: str,filepath: str):
    df=yf.download(ticker,start,end,interval=interval)
    ohlc=df[["Open","High","Low","Close"]]
    ohlc.to_csv(filepath)
def refine_data(filepath_read: str,filepath_write: str,ticker_candles: dict):
    data=[]
    with open(filepath_read,mode="r",newline="",encoding="utf-8") as f:
        
        reader=csv.reader(f)
        headers=next(reader)
        headers[0]="Datetime"
        next(reader)
        next(reader)
        data.append(headers)
        for row in reader:
            data.append([row[0],f"{float(row[1]):09.1f}",f"{float(row[2]):09.1f}",f"{float(row[3]):09.1f}",f"{float(row[4]):09.1f}"])
    with open(filepath_write,mode="w",newline="",encoding="utf-8") as f:
        i=0
        j=0
        writer=csv.writer(f)
        for row in data:
            if "0000000.0" not in row and "000000nan" not in row:
                writer.writerow(row)
                i+=1
            else:
                j+=1
    print(f"Written {i} rows, deleted {j} rows for {Path(filepath_read).name}.")
    ticker_candles[Path(filepath_read).stem] = i

def add_date(date_str: str,days: int) ->str: 
    date=datetime.strptime(date_str,"%Y-%m-%d")
    date=date+timedelta(days)
    date_str=date.strftime("%Y-%m-%d")
    return date_str
def is_weekend(date_str: str) ->bool:
    date=datetime.strptime(date_str, "%Y-%m-%d")
    return date.weekday() >= 5
def get_line(filepath: str,n: int) ->list:
    with open(filepath,"rb") as f:
        header_length=len(f.readline())
        row_length=len(f.readline())
        offset=header_length+(n-1)*row_length
        f.seek(offset)
        return f.readline().decode("utf-8").replace('"','').replace(",", " ").split()
def date_cmp(date_string_1: str,date_string_2: str) ->int:
    date1=datetime.strptime(date_string_1,"%Y-%m-%d")
    date2=datetime.strptime(date_string_2,"%Y-%m-%d")
    if (date1>date2):
        return 1
    elif (date1<date2):
        return -1
    else:
        return 0
def get_data_by_date(ticker: str,date_str: str,candles: int) ->dict:
    left=1
    right=candles-1
    data=[]
    while (left<=right):
        mid=int((left+right)/2)
        result=date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid)[0],date_str)
        if result==-1:
            left=mid+1
        elif result==1:
            right=mid-1
        else:
            while mid>1 and (date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid-1)[0],date_str))==0:
                mid-=1
            while mid<candles and (date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid)[0],date_str))==0:
                data.append(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid))
                mid+=1
            break
    return {candle[1][:5]:{"Open":float(candle[2]),"High":float(candle[3]),"Low":float(candle[4]),"Close":float(candle[5])} for candle in data} 
def brokerage_amount(buy_value: float, sell_value: float, settings: dict) ->float:
    friction=settings["friction"]
    brokerage=min(friction['brokerage_per_order'],friction['brokerage_pct']*buy_value/100)+min(friction['brokerage_per_order'],friction['brokerage_pct']*sell_value/100) 
    return brokerage
def friction_amount(buy_value: float,sell_value: float,brokerage: float, settings: dict) ->float:
    friction=settings["friction"]
    stt=round(friction['stt']*sell_value/100)
    nse=friction['nse_exchange_transaction_charges']*(buy_value+sell_value)/100
    sebi=friction['sebi_turnover_charges']*(buy_value+sell_value)/100
    stamp_duty=round(friction["stamp_duty"]*buy_value/100)
    gst=friction["gst"]*(brokerage+nse+sebi)/100
    return round(brokerage+stt+nse+sebi+stamp_duty+gst,2)




def plot_graph(filepath, output_filepath):
    with open(filepath, mode="r", newline="", encoding="utf-8") as f:
        next(f, None)
        next(f, None)
        reader = csv.reader(f)
        
        dates = []
        capital = []
        friction = []
        pnl = []
        
        for row in reader:
            if row:
                dates.append(datetime.strptime(row[0], "%Y-%m-%d"))
                capital.append(float(row[1]))
                friction.append(float(row[2]))
                pnl.append(float(row[3]))

    # Assign green for profit (>= 0) and red for loss (< 0)
    pnl_colors = ["green" if val >= 0 else "red" for val in pnl]

    # Create 3 stacked subplots sharing the same date x-axis
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, sharex=True, figsize=(10, 9))

    # 1. Top graph: Capital
    ax1.plot(dates, capital, color="tab:blue")
    ax1.set_ylabel("Capital")
    ax1.set_title("Capital, Net PnL & Friction")
    ax1.grid(True, alpha=0.3)

    # 2. Middle graph: Net PnL bars
    ax2.bar(dates, pnl, color=pnl_colors)
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_ylabel("Net PnL")
    ax2.grid(True, alpha=0.3)

    # 3. Bottom graph: Friction bars
    ax3.bar(dates, friction, color="gold")
    ax3.set_ylabel("Friction")
    ax3.grid(True, alpha=0.3)

    # Format the shared x-axis dates cleanly on the bottom chart
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate()

    plt.tight_layout()

    # Ensure the destination directory exists
    Path(output_filepath).parent.mkdir(parents=True, exist_ok=True)

    # Save the figure and free up memory
    plt.savefig(output_filepath, dpi=300, bbox_inches="tight")
    plt.close(fig)

def run_metrics(trades: list,settings: dict):
    #Loading data
    start=settings["data"]["start_date"]
    end=settings["data"]["end_date"]
    #1. Total return
    total_return=(trades[-1][2]-trades[1][2])*100/trades[1][2]
    
    #2.Compound Annual Growth Rate
    day_count=(datetime.strptime(end,"%Y-%m-%d")-datetime.strptime(start,"%Y-%m-%d")).days
    if day_count!=0:
        cagr=((trades[-1][2]/trades[1][2])**(365/day_count)-1)*100
    else:
        cagr=0
    #3. Win rate and reelated
    temp_trade_log={}
    Winning_trades=[]
    Losing_trades=[]
    friction=[]
    for trade in trades[1:]:
        friction.append(trade[5])
        key=f"{trade[0]}{trade[6]}"
        if trade[-1] == "Bought":
            temp_trade_log[key] = -(trade[4] + trade[5])
        else:
            temp_trade_log[key] += (trade[4] - trade[5])
            if temp_trade_log[key]>0.0:
                Winning_trades.append(round(temp_trade_log[key],2))
            else:
                Losing_trades.append(round(temp_trade_log[key],2))
            del temp_trade_log[key]
    win_rate=len(Winning_trades)*100/(len(Winning_trades)+len(Losing_trades))
    avg_win=statistics.mean(Winning_trades) if Winning_trades else 0.0
    avg_loss=abs(statistics.mean(Losing_trades)) if Losing_trades else 0.0

    print("Total return : ",total_return)
    print("Compound Annual Growth Rate : ",cagr)
    print("Win Rate : ",win_rate)
    print("Average Win : ",avg_win)
    print("Average Loss : ",avg_loss)
    if avg_loss!=0.0: print("Payoff Ratio : ",avg_win/avg_loss)
    if abs(sum(Losing_trades))!=0.0: print("Profit factor : ",sum(Winning_trades)/abs(sum(Losing_trades)))
    print("Expectancy per trade : ",win_rate*avg_win/100-(1-win_rate/100)*avg_loss)
    if sum(Winning_trades)!=0.0: print("Friction drag % : ",sum(friction)*100/sum(Winning_trades))

if __name__=="__main__":
    plot_graph(cwd/"results"/"ma_crossover.csv",cwd/"results"/"ma_crossover.png")
