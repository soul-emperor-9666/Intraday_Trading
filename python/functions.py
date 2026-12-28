import yfinance as yf
import csv
from datetime import datetime,timedelta
from pathlib import Path
import json
cwd=Path.cwd()
def download_data(ticker,start,end,interval,filepath):
    df=yf.download(ticker,start,end,interval=interval)
    ohlc=df[["Open","High","Low","Close"]]
    ohlc.to_csv(filepath)
def refine_data(filepath_read,filepath_write,dict):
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
        writer=csv.writer(f,delimiter=" ")
        for row in data:
            if 0 not in row:
                writer.writerow(row)
                i+=1
            else:
                j+=1
    print(f"Written {i} rows, deleted {j} rows for {str(filepath_read).split('\\')[-1]}.")
    dict[str(filepath_read).split('\\')[-1][:-4]]=i
def add_date(date_str,days):
    date=datetime.strptime(date_str,"%Y-%m-%d")
    date=date+timedelta(days)
    date_str=date.strftime("%Y-%m-%d")
    return date_str
def get_line(filepath,n):
    with open(filepath,"rb") as f:
        header_length=len(f.readline())
        row_length=len(f.readline())
        offset=header_length+(n-1)*row_length
        f.seek(offset)
        return f.readline().decode("utf-8").replace('"','').split()
def date_cmp(d1,d2):
    date1=datetime.strptime(d1,"%Y-%m-%d")
    date2=datetime.strptime(d2,"%Y-%m-%d")
    if (date1>date2):
        return 1
    elif (date1<date2):
        return -1
    else:
        return 0
def get_data_by_date(ticker,date,candles):
    left=1
    right=candles-1
    data=[]
    while (left<=right):
        mid=int((left+right)/2)
        result=date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid)[0],date)
        if result==-1:
            left=mid+1
        elif result==1:
            right=mid-1
        else:
            while mid>1 and (date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid-1)[0],date))==0:
                mid-=1
            while mid<candles and (date_cmp(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid)[0],date))==0:
                data.append(get_line(cwd/"data"/"processed"/f"{ticker}.csv",mid))
                mid+=1
            break
    return {candle[1][:5]:{"Open":float(candle[2]),"High":float(candle[3]),"Low":float(candle[4]),"Close":float(candle[5])} for candle in data} 
def friction_amount(buy_value,sell_value):
    with open(cwd/"config"/"settings.json") as f:
        settings=json.load(f)
        friction=settings["friction"]
        brokerage=min(friction['brokerage_per_order'],friction['brokerage_pct']*buy_value/100)+min(friction['brokerage_per_order'],friction['brokerage_pct']*sell_value/100) 
        stt=round(friction['stt']*sell_value/100)
        nse=friction['nse_exchange_transaction_charges']*(buy_value+sell_value)/100
        sebi=friction['sebi_turnover_charges']*(buy_value+sell_value)/100
        stamp_duty=round(friction["stamp_duty"]*buy_value/100)
        gst=friction["gst"]*(brokerage+nse+sebi)/100
        return round(brokerage+stt+nse+sebi+stamp_duty+gst,2)
import csv
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import csv
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def plot_graph(filepath, output_filepath):
    with open(filepath, mode="r", newline="", encoding="utf-8") as f:
        next(f, None)
        next(f, None)
        reader = csv.reader(f, delimiter=" ")
        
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


if __name__=="__main__":
    plot_graph(cwd/"results"/"ma_crossover.csv",cwd/"results"/"ma_crossover.png")
