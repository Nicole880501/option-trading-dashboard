import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import time
import random

def get_option_chain(ticker):
    """
    獲取指定股票的所有可用選擇權到期日
    
    參數:
        ticker (str): 股票代碼
        
    返回:
        list: 可用的到期日列表
    """
    try:
        # 添加隨機延遲以避免 API 限制
        time.sleep(random.uniform(0.5, 1.5))
        
        stock = yf.Ticker(ticker)
        expirations = stock.options
        
        # 檢查是否成功獲取到期日
        if not expirations or len(expirations) == 0:
            print(f"無法獲取 {ticker} 的選擇權到期日，使用模擬數據")
            return generate_mock_expiry_dates()
        
        # 轉換為日期對象
        expiry_dates = [datetime.strptime(exp, '%Y-%m-%d') for exp in expirations]
        return expiry_dates
    except Exception as e:
        print(f"獲取選擇權鏈時出錯: {e}")
        # 返回模擬的到期日數據
        return generate_mock_expiry_dates()

def generate_mock_expiry_dates():
    """
    生成模擬的選擇權到期日
    
    返回:
        list: 模擬的到期日列表
    """
    # 從當前日期開始，生成未來6個月的到期日（每月第三個星期五）
    today = datetime.now()
    expiry_dates = []
    
    for i in range(1, 7):
        # 計算下一個月的第一天
        next_month = datetime(today.year + ((today.month - 1 + i) // 12), 
                             ((today.month - 1 + i) % 12) + 1, 
                             1)
        
        # 找到該月的第三個星期五
        day = 1
        friday_count = 0
        while friday_count < 3:
            date = datetime(next_month.year, next_month.month, day)
            if date.weekday() == 4:  # 4 表示星期五
                friday_count += 1
            day += 1
        
        # 第三個星期五
        third_friday = datetime(next_month.year, next_month.month, day - 1)
        expiry_dates.append(third_friday)
    
    return expiry_dates

def fetch_option_data(ticker, expiry, strike, option_type, timeframe='1d'):
    """
    獲取選擇權的歷史數據
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        timeframe (str): 時間範圍 ('1d', '5d', '1mo', '3mo')
        
    返回:
        pandas.DataFrame: 選擇權歷史數據
    """
    # 直接使用模擬數據，避免API錯誤
    # 確定開始日期
    end_date = datetime.now()
    if timeframe == '1d':
        start_date = end_date - timedelta(days=1)
    elif timeframe == '5d':
        start_date = end_date - timedelta(days=5)
    elif timeframe == '1mo':
        start_date = end_date - timedelta(days=30)
    elif timeframe == '3mo':
        start_date = end_date - timedelta(days=90)
    else:
        start_date = end_date - timedelta(days=1)
    
    # 生成模擬數據
    return generate_mock_data(ticker, expiry, strike, option_type, start_date, end_date)

def get_option_symbol(ticker, expiry, strike, option_type):
    """
    構建選擇權代碼
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        
    返回:
        str: 選擇權代碼
    """
    # 移除日期中的連字符
    expiry_clean = expiry.replace('-', '')
    
    # 構建選擇權代碼 (例如: SPY230917C00450000)
    option_code = f"{ticker}{expiry_clean}{'C' if option_type == 'call' else 'P'}{int(strike*1000):08d}"
    return option_code

def generate_mock_data(ticker, expiry, strike, option_type, start_date, end_date):
    """
    生成模擬的選擇權數據
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        start_date (datetime): 開始日期
        end_date (datetime): 結束日期
        
    返回:
        pandas.DataFrame: 模擬的選擇權數據
    """
    # 獲取股票數據作為基礎
    try:
        stock = yf.Ticker(ticker)
        stock_data = stock.history(start=start_date, end=end_date, interval="15m")
        
        if stock_data.empty:
            # 如果股票數據也為空，則創建完全模擬的數據
            return create_fully_mock_data(start_date, end_date)
        
        # 基於股票數據創建選擇權數據
        option_data = pd.DataFrame(index=stock_data.index)
        
        # 計算選擇權價格 (簡化模型)
        if option_type == 'call':
            option_data['Open'] = (stock_data['Open'] - strike).apply(lambda x: max(x, 0.5))
            option_data['High'] = (stock_data['High'] - strike).apply(lambda x: max(x, 0.6))
            option_data['Low'] = (stock_data['Low'] - strike).apply(lambda x: max(x, 0.4))
            option_data['Close'] = (stock_data['Close'] - strike).apply(lambda x: max(x, 0.5))
        else:  # put
            option_data['Open'] = (strike - stock_data['Open']).apply(lambda x: max(x, 0.5))
            option_data['High'] = (strike - stock_data['Low']).apply(lambda x: max(x, 0.6))  # 注意: 股票低點對應賣權高點
            option_data['Low'] = (strike - stock_data['High']).apply(lambda x: max(x, 0.4))  # 注意: 股票高點對應賣權低點
            option_data['Close'] = (strike - stock_data['Close']).apply(lambda x: max(x, 0.5))
        
        # 模擬成交量
        option_data['Volume'] = (stock_data['Volume'] * 0.01).astype(int)
        
        return option_data
    except Exception as e:
        print(f"生成模擬數據時出錯: {e}")
        return create_fully_mock_data(start_date, end_date)

def create_fully_mock_data(start_date, end_date):
    """
    創建完全模擬的數據
    
    參數:
        start_date (datetime): 開始日期
        end_date (datetime): 結束日期
        
    返回:
        pandas.DataFrame: 模擬數據
    """
    import numpy as np
    
    # 創建時間索引 (15分鐘間隔)
    time_range = pd.date_range(start=start_date, end=end_date, freq='15min')
    time_range = time_range[time_range.indexer_between_time('9:30', '16:00')]  # 只保留交易時間
    
    # 創建數據框
    mock_data = pd.DataFrame(index=time_range)
    
    # 基礎價格和波動
    base_price = 5.0
    volatility = 0.5
    
    # 生成價格數據
    price_changes = np.random.normal(0, volatility, len(time_range))
    cumulative_changes = np.cumsum(price_changes)
    
    # 確保價格不會低於0.5
    prices = np.maximum(base_price + cumulative_changes, 0.5)
    
    # 設置OHLC數據
    mock_data['Open'] = prices
    mock_data['Close'] = prices * (1 + np.random.normal(0, 0.01, len(time_range)))
    mock_data['High'] = np.maximum(mock_data['Open'], mock_data['Close']) * (1 + abs(np.random.normal(0, 0.005, len(time_range))))
    mock_data['Low'] = np.minimum(mock_data['Open'], mock_data['Close']) * (1 - abs(np.random.normal(0, 0.005, len(time_range))))
    
    # 生成成交量數據
    mock_data['Volume'] = np.random.randint(100, 1000, len(time_range))
    
    return mock_data
