import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import random

def get_tw_option_chain(ticker):
    """
    獲取台灣選擇權的到期日
    
    參數:
        ticker (str): 股票代碼
        
    返回:
        list: 可用的到期日列表
    """
    # 台灣選擇權到期日規則：
    # 1. 台指選擇權(TX)：每月第三個星期三
    # 2. 小型台指選擇權(MTX)：每月第三個星期三
    # 3. 電子選擇權(TE)：每月第二個星期三
    # 4. 金融選擇權(TF)：每月第二個星期三
    # 5. 股票選擇權：每月第二個星期三和第四個星期三
    
    today = datetime.now()
    expiry_dates = []
    
    # 判斷是哪種類型的選擇權
    if ticker in ["TX", "MTX"]:
        # 台指選擇權、小型台指選擇權：每月第三個星期三
        for i in range(1, 7):
            expiry_dates.extend(get_third_wednesday_of_month(today, i))
    elif ticker in ["TE", "TF"]:
        # 電子選擇權、金融選擇權：每月第二個星期三
        for i in range(1, 7):
            expiry_dates.extend(get_second_wednesday_of_month(today, i))
    else:
        # 股票選擇權：每月第二個和第四個星期三
        for i in range(1, 7):
            expiry_dates.extend(get_second_wednesday_of_month(today, i))
            expiry_dates.extend(get_fourth_wednesday_of_month(today, i))
    
    return sorted(expiry_dates)

def get_second_wednesday_of_month(today, months_ahead):
    """獲取指定月份的第二個星期三"""
    next_month = datetime(today.year + ((today.month - 1 + months_ahead) // 12), 
                         ((today.month - 1 + months_ahead) % 12) + 1, 
                         1)
    
    # 找到該月的第二個星期三
    day = 1
    wednesday_count = 0
    while wednesday_count < 2:
        date = datetime(next_month.year, next_month.month, day)
        if date.weekday() == 2:  # 2 表示星期三
            wednesday_count += 1
        day += 1
    
    # 第二個星期三
    return [datetime(next_month.year, next_month.month, day - 1)]

def get_third_wednesday_of_month(today, months_ahead):
    """獲取指定月份的第三個星期三"""
    next_month = datetime(today.year + ((today.month - 1 + months_ahead) // 12), 
                         ((today.month - 1 + months_ahead) % 12) + 1, 
                         1)
    
    # 找到該月的第三個星期三
    day = 1
    wednesday_count = 0
    while wednesday_count < 3:
        date = datetime(next_month.year, next_month.month, day)
        if date.weekday() == 2:  # 2 表示星期三
            wednesday_count += 1
        day += 1
    
    # 第三個星期三
    return [datetime(next_month.year, next_month.month, day - 1)]

def get_fourth_wednesday_of_month(today, months_ahead):
    """獲取指定月份的第四個星期三"""
    next_month = datetime(today.year + ((today.month - 1 + months_ahead) // 12), 
                         ((today.month - 1 + months_ahead) % 12) + 1, 
                         1)
    
    # 找到該月的第四個星期三
    day = 1
    wednesday_count = 0
    while wednesday_count < 4:
        date = datetime(next_month.year, next_month.month, day)
        if date.weekday() == 2:  # 2 表示星期三
            wednesday_count += 1
        day += 1
        # 檢查是否已經超出當月天數
        if day > 31:  # 保守估計，任何月份不會超過31天
            return []  # 如果該月沒有第四個星期三，返回空列表
    
    # 第四個星期三
    return [datetime(next_month.year, next_month.month, day - 1)]

def fetch_tw_option_data(ticker, expiry, strike, option_type, timeframe='1d'):
    """
    獲取台灣選擇權的歷史數據
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        timeframe (str): 時間範圍 ('1d', '5d', '1mo', '3mo')
        
    返回:
        pandas.DataFrame: 選擇權歷史數據
    """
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
    return generate_tw_mock_data(ticker, expiry, strike, option_type, start_date, end_date)

def generate_tw_mock_data(ticker, expiry, strike, option_type, start_date, end_date):
    """
    生成台灣選擇權的模擬數據
    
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
    # 獲取基準價格
    current_price = get_tw_stock_price(ticker)
    
    # 創建時間索引 (15分鐘間隔)
    time_range = pd.date_range(start=start_date, end=end_date, freq='15min')
    # 只保留交易時間 (台灣股市 9:00-13:30)
    time_range = time_range[time_range.indexer_between_time('9:00', '13:30')]
    
    # 創建數據框
    mock_data = pd.DataFrame(index=time_range)
    
    # 基礎價格和波動
    base_price = 0.0
    if option_type == 'call':
        base_price = max(0.5, current_price - strike)
    else:  # put
        base_price = max(0.5, strike - current_price)
    
    volatility = base_price * 0.1  # 10%的波動率
    
    # 生成價格數據
    price_changes = np.random.normal(0, volatility, len(time_range))
    cumulative_changes = np.cumsum(price_changes)
    
    # 確保價格不會低於0.01
    prices = np.maximum(base_price + cumulative_changes, 0.01)
    
    # 設置OHLC數據
    mock_data['Open'] = prices
    mock_data['Close'] = prices * (1 + np.random.normal(0, 0.01, len(time_range)))
    mock_data['High'] = np.maximum(mock_data['Open'], mock_data['Close']) * (1 + abs(np.random.normal(0, 0.005, len(time_range))))
    mock_data['Low'] = np.minimum(mock_data['Open'], mock_data['Close']) * (1 - abs(np.random.normal(0, 0.005, len(time_range))))
    
    # 生成成交量數據 (台灣選擇權成交量通常較小)
    mock_data['Volume'] = np.random.randint(10, 500, len(time_range))
    
    return mock_data

def get_tw_stock_price(ticker):
    """
    獲取台灣股票的當前價格
    
    參數:
        ticker (str): 股票代碼
        
    返回:
        float: 股票價格
    """
    # 為常見的台灣股票和指數提供模擬價格
    tw_stock_prices = {
        # 台指期貨和選擇權
        "TX": 19500.0,  # 台指期
        "MTX": 19500.0, # 小型台指
        "TE": 21000.0,  # 電子選擇權
        "TF": 1350.0,   # 金融選擇權
        
        # 常見台灣股票
        "2330": 650.0,  # 台積電
        "2317": 110.0,  # 鴻海
        "2412": 120.0,  # 中華電
        "2454": 520.0,  # 聯發科
        "2308": 32.0,   # 台達電
        "2881": 28.0,   # 富邦金
        "2882": 25.0,   # 國泰金
        "1301": 60.0,   # 台塑
        "2303": 45.0,   # 聯電
        "2002": 25.0    # 中鋼
    }
    
    # 如果是已知的股票代碼，返回預設價格，否則返回隨機價格
    if ticker in tw_stock_prices:
        # 添加一些隨機波動
        return tw_stock_prices[ticker] * (1 + random.uniform(-0.02, 0.02))
    else:
        # 對於未知的股票代碼，返回隨機價格
        return random.uniform(20.0, 500.0)

def get_tw_index_futures_price():
    """
    獲取台指期的當前價格
    
    返回:
        float: 台指期價格
    """
    # 模擬台指期價格 (大約19000~20000點)
    return 19500.0 * (1 + random.uniform(-0.02, 0.02))

def get_tw_option_symbol(ticker, expiry, strike, option_type):
    """
    構建台灣選擇權代碼
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        
    返回:
        str: 選擇權代碼
    """
    # 台灣選擇權代碼格式: 股票代碼+月份代碼+履約價+C/P
    # 例如: 2330R4650C (台積電, 10月, 650履約價, 買權)
    
    # 解析到期日
    expiry_date = datetime.strptime(expiry, '%Y-%m-%d')
    
    # 月份代碼 (A-L 代表 1-12 月)
    month_codes = {
        1: 'A', 2: 'B', 3: 'C', 4: 'D', 5: 'E', 6: 'F',
        7: 'G', 8: 'H', 9: 'I', 10: 'J', 11: 'K', 12: 'L'
    }
    
    month_code = month_codes[expiry_date.month]
    
    # 選擇權類型代碼
    type_code = 'C' if option_type == 'call' else 'P'
    
    # 構建選擇權代碼
    option_code = f"{ticker}{month_code}{int(strike)}{type_code}"
    
    return option_code

def generate_tw_option_details(ticker, expiry, strike, option_type):
    """
    生成台灣選擇權的詳細資料
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日 (YYYY-MM-DD)
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        
    返回:
        dict: 選擇權詳細資料
    """
    # 獲取基準價格
    current_price = get_tw_stock_price(ticker)
    
    # 計算模擬的選擇權價格和希臘字母
    days_to_expiry = (datetime.strptime(expiry, '%Y-%m-%d') - datetime.now()).days
    if days_to_expiry < 0:
        days_to_expiry = 30  # 使用預設值
    
    if option_type == "call":
        price = max(0.5, current_price - strike)
        in_the_money = current_price > strike
    else:
        price = max(0.5, strike - current_price)
        in_the_money = current_price < strike
    
    # 創建模擬數據 (台灣選擇權的格式)
    mock_data = {
        "商品代碼": get_tw_option_symbol(ticker, expiry, strike, option_type),
        "標的證券": f"{ticker} ({get_tw_stock_name(ticker)})",
        "交易日期": datetime.now().strftime('%Y-%m-%d'),
        "到期日": expiry,
        "履約價": strike,
        "選擇權類型": "買權" if option_type == "call" else "賣權",
        "理論價格": round(price, 2),
        "買進價格": round(price * 1.05, 2),
        "賣出價格": round(price * 0.95, 2),
        "成交量": int(500 * price),
        "未平倉量": int(2000 * price),
        "隱含波動率": round(0.3 + (0.1 if in_the_money else -0.1), 2),
        "價內/價外": "價內" if in_the_money else "價外",
        "Delta": round(0.6 if in_the_money else 0.4, 2),
        "Gamma": round(0.05, 2),
        "Theta": round(-0.03, 2),
        "Vega": round(0.1, 2),
        "Rho": round(0.01, 2)
    }
    
    return mock_data

def get_tw_stock_name(ticker):
    """
    獲取台灣股票或指數的名稱
    
    參數:
        ticker (str): 股票代碼或指數代碼
        
    返回:
        str: 股票或指數名稱
    """
    # 台灣股票和指數名稱
    tw_names = {
        # 台指期貨和選擇權
        "TX": "台指期",
        "MTX": "小型台指",
        "TE": "電子選擇權",
        "TF": "金融選擇權",
        
        # 常見台灣股票
        "2330": "台積電",
        "2317": "鴻海",
        "2412": "中華電",
        "2454": "聯發科",
        "2308": "台達電",
        "2881": "富邦金",
        "2882": "國泰金",
        "1301": "台塑",
        "2303": "聯電",
        "2002": "中鋼"
    }
    
    return tw_names.get(ticker, "未知")

def generate_tw_strikes_around_price(ticker):
    """
    根據當前股價或指數生成一系列合理的履約價
    
    參數:
        ticker (str): 股票代碼或指數代碼
        
    返回:
        list: 履約價列表
    """
    # 獲取基準價格
    current_price = get_tw_stock_price(ticker)
    
    # 根據不同類型的標的設置不同的履約價間距
    if ticker == "TX":
        # 台指期選擇權：每50點一個履約價
        step = 50.0
        # 台指期通常範圍較大，上下10%
        lower_bound = current_price * 0.9
        upper_bound = current_price * 1.1
    elif ticker == "MTX":
        # 小型台指選擇權：每50點一個履約價
        step = 50.0
        lower_bound = current_price * 0.9
        upper_bound = current_price * 1.1
    elif ticker == "TE":
        # 電子選擇權：每25點一個履約價
        step = 25.0
        lower_bound = current_price * 0.9
        upper_bound = current_price * 1.1
    elif ticker == "TF":
        # 金融選擇權：每10點一個履約價
        step = 10.0
        lower_bound = current_price * 0.9
        upper_bound = current_price * 1.1
    else:
        # 一般股票選擇權的履約價間距
        if current_price < 50:
            step = 1.0
        elif current_price < 100:
            step = 2.5
        elif current_price < 200:
            step = 5.0
        elif current_price < 500:
            step = 10.0
        else:
            step = 25.0
        
        # 一般股票選擇權上下20%
        lower_bound = current_price * 0.8
        upper_bound = current_price * 1.2
    
    # 找到範圍內最接近的步長倍數作為起點
    start_strike = round(lower_bound / step) * step
    
    # 生成履約價序列
    strikes = []
    strike = start_strike
    while strike <= upper_bound:
        strikes.append(strike)
        strike += step
    
    return strikes
