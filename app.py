import dash
from dash import dcc, html, Input, Output, State, callback, ALL, MATCH
from dash.exceptions import PreventUpdate
import json
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import time
import random

from components.option_data import fetch_option_data, get_option_chain
from components.tw_option_data import (fetch_tw_option_data, get_tw_option_chain, 
                                      generate_tw_strikes_around_price, generate_tw_option_details)
from components.charts import create_price_chart, create_volume_chart
from components.agents import SimpleMovingAverageAgent, VolatilityAgent

# 初始化 Dash 應用程式
app = dash.Dash(__name__, 
                external_stylesheets=[dbc.themes.BOOTSTRAP],
                suppress_callback_exceptions=True)
app.title = "選擇權看盤軟體"

# 定義應用程式佈局
app.layout = html.Div([
    dbc.Container([
        # 標題區
        html.H1("選擇權看盤軟體", className="text-center my-4"),
        
        # 搜尋與控制區
        dbc.Row([
            # 市場選擇
            dbc.Col([
                html.Label("市場"),
                dcc.Dropdown(
                    id="market-dropdown",
                    options=[
                        {"label": "美國", "value": "us"},
                        {"label": "台灣", "value": "tw"}
                    ],
                    value="us",
                    clearable=False
                ),
            ], width=2),
            
            # 股票代碼輸入
            dbc.Col([
                html.Label("股票代碼"),
                dbc.Input(id="ticker-input", type="text", value="", placeholder="輸入股票代碼 (例如: SPY, 2330)"),
            ], width=2),
            
            # 到期日選擇
            dbc.Col([
                html.Label("到期日"),
                dcc.Dropdown(id="expiry-dropdown", placeholder="選擇到期日"),
            ], width=2),
            
            # 履約價選擇
            dbc.Col([
                html.Label("履約價"),
                dcc.Dropdown(id="strike-dropdown", placeholder="選擇履約價"),
            ], width=2),
            
            # 選擇權類型
            dbc.Col([
                html.Label("選擇權類型"),
                dcc.Dropdown(
                    id="option-type-dropdown",
                    options=[
                        {"label": "買權 (Call)", "value": "call"},
                        {"label": "賣權 (Put)", "value": "put"}
                    ],
                    value="call",
                    clearable=False
                ),
            ], width=2),
            
            # 搜尋按鈕
            dbc.Col([
                html.Br(),
                dbc.Button("搜尋", id="search-button", color="primary", className="mt-2", n_clicks=0),
            ], width=2),
        ], className="mb-4"),
        
        # 當前標的資產價格與信息
        dbc.Row([
            dbc.Col([
                html.H5("當前標的資產信息", className="mb-3"),
                dbc.Card([
                    dbc.CardHeader([
                        dbc.Row([
                            dbc.Col(html.Div(id="ticker-display", children="--"), width=6),
                            dbc.Col(html.Div(id="last-update", className="text-muted text-right", style={"textAlign": "right"}), width=6)
                        ])
                    ]),
                    dbc.CardBody([
                        html.Div(id="current-price-info", className="text-center", children=[
                            html.H3("--", id="current-price"),
                            html.Div(id="price-change"),
                            html.Hr(),
                            html.Div(id="price-details", className="mt-3")
                        ])
                    ])
                ], className="price-info-card"),
                dcc.Interval(id="price-update-interval", interval=30000, n_intervals=0),  # 每30秒更新一次
            ], width=12),
        ], className="mb-4"),
        
        # 追蹤的選擇權列表
        dbc.Row([
            dbc.Col([
                html.H5("已追蹤的選擇權"),
                html.Div(id="tracked-options-container", children=[
                    dbc.ListGroup(id="tracked-options-list", children=[])
                ]),
                dbc.Button("新增當前選擇權", id="add-option-button", color="success", className="mt-2", n_clicks=0),
            ], width=12),
        ], className="mb-4"),
        
        # 圖表顯示區域
        dbc.Row([
            dbc.Col([
                html.H5("價格圖表"),
                dcc.Graph(id="price-chart"),
                dcc.Interval(id="chart-update-interval", interval=5000, n_intervals=0),  # 每5秒更新一次
            ], width=12),
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                html.H5("成交量圖表"),
                dcc.Graph(id="volume-chart"),
            ], width=12),
        ], className="mb-4"),
        
        # 圖表類型選擇
        dbc.Row([
            dbc.Col([
                html.Label("圖表類型"),
                dcc.Dropdown(
                    id="chart-type-dropdown",
                    options=[
                        {"label": "線圖", "value": "line"},
                        {"label": "蠟燭圖", "value": "candle"},
                        {"label": "OHLC圖", "value": "ohlc"}
                    ],
                    value="line",
                    clearable=False
                ),
            ], width=4),
            
            # 時間範圍選擇
            dbc.Col([
                html.Label("時間範圍"),
                dcc.Dropdown(
                    id="timeframe-dropdown",
                    options=[
                        {"label": "1天", "value": "1d"},
                        {"label": "5天", "value": "5d"},
                        {"label": "1個月", "value": "1mo"},
                        {"label": "3個月", "value": "3mo"}
                    ],
                    value="1d",
                    clearable=False
                ),
            ], width=4),
            
            # 更新按鈕
            dbc.Col([
                html.Br(),
                dbc.Button("更新圖表", id="update-chart-button", color="info", className="mt-2", n_clicks=0),
            ], width=4),
        ], className="mb-4"),
        
        # 市場分析代理區域
        dbc.Row([
            dbc.Col([
                html.H5("市場分析代理"),
                dbc.Card([
                    dbc.CardHeader("選擇分析代理"),
                    dbc.CardBody([
                        dcc.Dropdown(
                            id="agent-dropdown",
                            options=[
                                {"label": "移動平均線分析", "value": "sma"},
                                {"label": "波動率分析", "value": "volatility"}
                            ],
                            value="sma",
                            clearable=False
                        ),
                        html.Div(id="agent-params", className="mt-3", children=[
                            # 預設顯示SMA參數（初始狀態）
                            html.Div([
                                html.Label("短期移動平均線週期"),
                                dbc.Input(id="sma-short-input", type="number", value=5, min=1, max=200),
                                html.Label("長期移動平均線週期", className="mt-2"),
                                dbc.Input(id="sma-long-input", type="number", value=20, min=1, max=200),
                            ]),
                            # 隱藏的波動率參數（初始狀態）
                            html.Div([
                                html.Label("歷史波動率計算天數"),
                                dbc.Input(id="volatility-days-input", type="number", value=20, min=5, max=252),
                                html.Label("波動率閾值 (%)", className="mt-2"),
                                dbc.Input(id="volatility-threshold-input", type="number", value=30, min=1, max=100),
                            ], style={'display': 'none'}),
                        ]),
                        dbc.Button("執行分析", id="run-agent-button", color="warning", className="mt-3", n_clicks=0),
                    ]),
                ]),
            ], width=6),
            
            # 分析結果顯示區
            dbc.Col([
                html.H5("分析結果"),
                dbc.Card([
                    dbc.CardHeader("結果"),
                    dbc.CardBody([
                        html.Div(id="agent-results")
                    ]),
                ]),
            ], width=6),
        ], className="mb-4"),
        
        # 資料表格顯示區
        dbc.Row([
            dbc.Col([
                html.H5("選擇權詳細資料"),
                html.Div(id="option-details-table")
            ], width=12),
        ]),
    ], fluid=True)
])

# 根據股票代碼和市場更新到期日選項
@app.callback(
    [Output("expiry-dropdown", "options", allow_duplicate=True),
     Output("expiry-dropdown", "value", allow_duplicate=True)],  # 添加清除當前值的輸出
    [Input("search-button", "n_clicks"),
     Input("ticker-input", "value"),
     Input("market-dropdown", "value")],
    prevent_initial_call=True
)
def update_expiry_options(n_clicks, ticker, market):
    # 如果沒有輸入股票代碼，返回空列表
    if not ticker:
        return [], None
    
    # 根據選擇的市場獲取到期日
    if market == "us":
        # 美國市場選擇權 - 第三個星期五
        today = datetime.now()
        default_expirations = []
        for i in range(1, 7):
            # 計算下一個月的第三個星期五
            next_month = datetime(today.year + ((today.month - 1 + i) // 12), 
                                ((today.month - 1 + i) % 12) + 1, 
                                1)
            day = 1
            friday_count = 0
            while friday_count < 3:
                date = datetime(next_month.year, next_month.month, day)
                if date.weekday() == 4:  # 4 表示星期五
                    friday_count += 1
                day += 1
            third_friday = datetime(next_month.year, next_month.month, day - 1)
            default_expirations.append(third_friday)
    else:
        # 台灣市場選擇權 - 第三個星期三
        default_expirations = get_tw_option_chain(ticker)
    
    options = [{"label": exp.strftime("%Y-%m-%d"), "value": exp.strftime("%Y-%m-%d")} for exp in default_expirations]
    
    # 當市場變更時，返回第一個選項作為預設值
    default_value = options[0]["value"] if options else None
    
    return options, default_value

# 當市場變更時清空股票代碼
@app.callback(
    Output("ticker-input", "value", allow_duplicate=True),
    Input("market-dropdown", "value"),
    prevent_initial_call=True
)
def update_default_ticker(market):
    # 清空股票代碼，讓用戶自行輸入
    return ""

# 根據股票代碼、市場和到期日更新履約價選項
@app.callback(
    [Output("strike-dropdown", "options", allow_duplicate=True),
     Output("strike-dropdown", "value", allow_duplicate=True)],  # 添加清除當前值的輸出
    [Input("expiry-dropdown", "value"),
     Input("ticker-input", "value"),
     Input("market-dropdown", "value")],
    prevent_initial_call=True
)
def update_strike_options(expiry_date, ticker, market):
    if not expiry_date or not ticker:
        # 如果沒有選擇到期日或沒有輸入股票代碼，返回空列表
        return [], None
    
    if market == "us":
        # 美國市場選擇權
        current_price = 100.0
        if ticker in ["SPY", "QQQ", "DIA"]:
            current_price = {"SPY": 450.0, "QQQ": 380.0, "DIA": 350.0}.get(ticker, 100.0)
        elif ticker in ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]:
            current_price = {"AAPL": 180.0, "MSFT": 350.0, "GOOGL": 140.0, "AMZN": 130.0, "META": 300.0}.get(ticker, 100.0)
        
        # 生成美國市場的模擬履約價
        options = generate_mock_strikes_around_price(current_price)
    else:
        # 台灣市場選擇權
        # 生成台灣市場的模擬履約價
        strikes = generate_tw_strikes_around_price(ticker)
        options = [{"label": str(strike), "value": strike} for strike in strikes]
    
    # 當市場或到期日變更時，返回接近當前價格的選項作為預設值
    default_value = options[len(options)//2]["value"] if options else None
    
    return options, default_value

def generate_mock_strikes_around_price(price):
    """
    根據當前價格生成一系列合理的履約價
    
    參數:
        price (float): 當前價格
        
    返回:
        list: 履約價選項列表
    """
    # 生成當前價格上下20%範圍內的履約價
    strikes = []
    step = price * 0.05  # 5%的步長
    
    for i in range(-4, 5):
        strike = round(price * (1 + i * 0.05), 1)
        if strike > 0:
            strikes.append(strike)
    
    # 添加一些更遠的價格
    strikes.append(round(price * 0.75, 1))
    strikes.append(round(price * 1.25, 1))
    
    # 排序
    strikes = sorted(strikes)
    
    # 轉換為選項格式
    return [{"label": str(strike), "value": strike} for strike in strikes]

def generate_mock_strikes(ticker):
    """
    生成模擬的履約價選項
    
    參數:
        ticker (str): 股票代碼
        
    返回:
        list: 模擬的履約價選項列表
    """
    try:
        # 嘗試獲取股票價格作為基準
        stock = yf.Ticker(ticker)
        current_price = stock.history(period="1d").iloc[-1].Close
    except:
        # 如果無法獲取股票價格，使用預設值
        current_price = 100.0
    
    # 生成當前價格上下20%範圍內的履約價
    base_price = round(current_price, 0)
    strikes = []
    for i in range(-10, 11, 2):
        strike = round(base_price * (1 + i * 0.02), 1)
        if strike > 0:
            strikes.append(strike)
    
    # 轉換為選項格式
    return [{"label": str(strike), "value": strike} for strike in strikes]

# 追蹤選擇權列表
tracked_options = []

# 添加選擇權到追蹤列表
@app.callback(
    Output("tracked-options-list", "children"),
    Input("add-option-button", "n_clicks"),
    [State("ticker-input", "value"),
     State("expiry-dropdown", "value"),
     State("strike-dropdown", "value"),
     State("option-type-dropdown", "value"),
     State("market-dropdown", "value"),  # 添加市場選擇
     State("tracked-options-list", "children")]
)
def add_option_to_tracked(n_clicks, ticker, expiry, strike, option_type, market, current_list):
    if n_clicks == 0 or not all([ticker, expiry, strike, option_type]):
        return current_list
    
    # 根據市場構建選擇權ID
    if market == "us":
        option_id = f"{ticker}-{expiry}-{strike}-{option_type}"
    else:  # "tw"
        option_id = f"{market}-{ticker}-{expiry}-{strike}-{option_type}"
    
    option_display = f"{ticker} {expiry} {strike} {'買權' if option_type == 'call' else '賣權'} {'(台灣)' if market == 'tw' else '(美國)'}"
    
    # 檢查是否已經在列表中
    for item in current_list:
        try:
            if item["props"]["id"]["index"] == option_id:
                return current_list
        except:
            continue
    
    # 將選擇權添加到全局追蹤列表
    global tracked_options
    tracked_options.append({
        "id": option_id,
        "market": market,
        "ticker": ticker,
        "expiry": expiry,
        "strike": strike,
        "type": option_type
    })
    
    # 添加到顯示列表
    new_item = dbc.ListGroupItem(
        option_display,
        id={"type": "tracked-option", "index": option_id},
        action=True,
        n_clicks=0
    )
    
    return current_list + [new_item]

# 處理點擊追蹤列表項目的事件
@app.callback(
    [Output("ticker-input", "value", allow_duplicate=True),
     Output("expiry-dropdown", "value", allow_duplicate=True),
     Output("strike-dropdown", "value", allow_duplicate=True),
     Output("option-type-dropdown", "value", allow_duplicate=True),
     Output("market-dropdown", "value", allow_duplicate=True),  # 添加市場選擇
     Output("update-chart-button", "n_clicks", allow_duplicate=True),
     Output("price-chart", "figure", allow_duplicate=True),
     Output("volume-chart", "figure", allow_duplicate=True),
     Output("option-details-table", "children", allow_duplicate=True)],  # 直接更新圖表和詳細資料
    Input({"type": "tracked-option", "index": ALL}, "n_clicks"),
    [State({"type": "tracked-option", "index": ALL}, "id"),
     State("update-chart-button", "n_clicks"),
     State("chart-type-dropdown", "value"),
     State("timeframe-dropdown", "value")],
    prevent_initial_call=True
)
def handle_tracked_option_click(n_clicks_list, id_list, current_clicks, chart_type, timeframe):
    # 檢查是否有點擊事件
    if not n_clicks_list or all(n is None or n == 0 for n in n_clicks_list):
        raise PreventUpdate
    
    # 找出被點擊的項目
    ctx = dash.callback_context
    if not ctx.triggered:
        raise PreventUpdate
    
    # 獲取觸發回調的元素ID
    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
    try:
        # 將字符串形式的ID轉換為字典
        triggered_id = json.loads(triggered_id)
        option_id = triggered_id['index']
    except:
        raise PreventUpdate
    
    # 解析選擇權ID以獲取相關信息
    parts = option_id.split('-')
    if len(parts) < 4:
        raise PreventUpdate
    
    if len(parts) == 5:  # 台灣市場選擇權 (market-ticker-expiry-strike-type)
        market, ticker, expiry, strike, option_type = parts
    else:  # 美國市場選擇權 (ticker-expiry-strike-type)
        market = "us"
        ticker, expiry, strike, option_type = parts
    
    # 將履約價轉換為浮點數
    try:
        strike = float(strike)
    except:
        strike = 0.0
    
    # 增加更新圖表按鈕的點擊次數
    new_clicks = (current_clicks or 0) + 1
    
    # 直接生成圖表和詳細資料
    try:
        # 根據市場獲取選擇權數據
        if market == "us":
            option_data = fetch_option_data(ticker, expiry, strike, option_type, timeframe)
            details = generate_option_details(ticker, expiry, strike, option_type)
        else:  # "tw"
            option_data = fetch_tw_option_data(ticker, expiry, strike, option_type, timeframe)
            details = generate_tw_option_details(ticker, expiry, strike, option_type)
        
        # 創建價格圖表
        price_fig = create_price_chart(option_data, chart_type, 
                              f"{ticker} {expiry} {strike} {'買權' if option_type == 'call' else '賣權'}")
        
        # 創建成交量圖表
        volume_fig = create_volume_chart(option_data, 
                                f"{ticker} {expiry} {strike} {'買權' if option_type == 'call' else '賣權'} 成交量")
        
    except Exception as e:
        print(f"生成圖表時出錯: {e}")
        price_fig = go.Figure().update_layout(title=f"獲取數據時出錯: {str(e)}")
        volume_fig = go.Figure().update_layout(title=f"獲取數據時出錯: {str(e)}")
        details = f"獲取詳細資料時出錯: {str(e)}"
    
    # 返回選擇權的詳細信息和更新後的圖表
    return ticker, expiry, strike, option_type, market, new_clicks, price_fig, volume_fig, details

# 生成選擇權詳細資料的輔助函數
def generate_option_details(ticker, expiry, strike, option_type):
    try:
        # 使用模擬數據生成詳細資料
        # 計算模擬的選擇權價格和希臘字母
        days_to_expiry = (datetime.strptime(expiry, '%Y-%m-%d') - datetime.now()).days
        if days_to_expiry < 0:
            days_to_expiry = 30  # 使用預設值
        
        # 獲取基準價格
        current_price = 100.0
        if ticker in ["SPY", "QQQ", "DIA"]:
            current_price = {"SPY": 450.0, "QQQ": 380.0, "DIA": 350.0}.get(ticker, 100.0)
        elif ticker in ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]:
            current_price = {"AAPL": 180.0, "MSFT": 350.0, "GOOGL": 140.0, "AMZN": 130.0, "META": 300.0}.get(ticker, 100.0)
        
        if option_type == "call":
            price = max(0.5, current_price - strike)
            in_the_money = current_price > strike
        else:
            price = max(0.5, strike - current_price)
            in_the_money = current_price < strike
        
        # 創建模擬數據
        mock_data = {
            "contractSymbol": f"{ticker}{expiry.replace('-', '')}{'C' if option_type == 'call' else 'P'}{int(strike*1000):08d}",
            "lastTradeDate": datetime.now().strftime('%Y-%m-%d'),
            "strike": strike,
            "lastPrice": round(price, 2),
            "bid": round(price * 0.95, 2),
            "ask": round(price * 1.05, 2),
            "change": round(price * 0.03 * (1 if in_the_money else -1), 2),
            "percentChange": round(3.0 * (1 if in_the_money else -1), 2),
            "volume": int(1000 * price),
            "openInterest": int(5000 * price),
            "impliedVolatility": round(0.3 + (0.1 if in_the_money else -0.1), 2),
            "inTheMoney": in_the_money,
            "contractSize": "REGULAR",
            "currency": "USD",
            "delta": round(0.6 if in_the_money else 0.4, 2),
            "gamma": round(0.05, 2),
            "theta": round(-0.03, 2),
            "vega": round(0.1, 2),
            "rho": round(0.01, 2)
        }
        
        # 創建資料表格
        table_header = [
            html.Thead(html.Tr([
                html.Th("參數"),
                html.Th("數值")
            ]))
        ]
        
        rows = []
        for key, value in mock_data.items():
            rows.append(html.Tr([
                html.Td(key),
                html.Td(f"{value}")
            ]))
        
        table_body = [html.Tbody(rows)]
        
        return dbc.Table(table_header + table_body, bordered=True, striped=True, hover=True)
    except Exception as e:
        return f"生成詳細資料時出錯: {str(e)}"

# 更新價格圖表
@app.callback(
    Output("price-chart", "figure", allow_duplicate=True),
    [Input("update-chart-button", "n_clicks"),
     Input("chart-update-interval", "n_intervals")],
    [State("ticker-input", "value"),
     State("expiry-dropdown", "value"),
     State("strike-dropdown", "value"),
     State("option-type-dropdown", "value"),
     State("market-dropdown", "value"),  # 添加市場選擇
     State("chart-type-dropdown", "value"),
     State("timeframe-dropdown", "value")],
    prevent_initial_call=True
)
def update_price_chart(n_clicks, n_intervals, ticker, expiry, strike, option_type, market, chart_type, timeframe):
    # 檢查是否由點擊追蹤列表項目觸發
    ctx = dash.callback_context
    if not ctx.triggered:
        raise PreventUpdate
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    if 'tracked-option' in trigger_id:
        # 如果是由點擊追蹤列表項目觸發，不執行此回調
        raise PreventUpdate
    
    if not all([ticker, expiry, strike, option_type]):
        # 返回空圖表
        return go.Figure().update_layout(title="請選擇選擇權合約")
    
    try:
        # 根據市場獲取選擇權數據
        if market == "us":
            option_data = fetch_option_data(ticker, expiry, strike, option_type, timeframe)
        else:  # "tw"
            option_data = fetch_tw_option_data(ticker, expiry, strike, option_type, timeframe)
        
        # 創建價格圖表
        fig = create_price_chart(option_data, chart_type, 
                                f"{ticker} {expiry} {strike} {'買權' if option_type == 'call' else '賣權'}")
        return fig
    except Exception as e:
        print(f"更新價格圖表時出錯: {e}")
        return go.Figure().update_layout(title=f"獲取數據時出錯: {str(e)}")

# 更新成交量圖表
@app.callback(
    Output("volume-chart", "figure", allow_duplicate=True),
    [Input("update-chart-button", "n_clicks"),
     Input("chart-update-interval", "n_intervals")],
    [State("ticker-input", "value"),
     State("expiry-dropdown", "value"),
     State("strike-dropdown", "value"),
     State("option-type-dropdown", "value"),
     State("market-dropdown", "value"),  # 添加市場選擇
     State("timeframe-dropdown", "value")],
    prevent_initial_call=True
)
def update_volume_chart(n_clicks, n_intervals, ticker, expiry, strike, option_type, market, timeframe):
    # 檢查是否由點擊追蹤列表項目觸發
    ctx = dash.callback_context
    if not ctx.triggered:
        raise PreventUpdate
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    if 'tracked-option' in trigger_id:
        # 如果是由點擊追蹤列表項目觸發，不執行此回調
        raise PreventUpdate
    
    if not all([ticker, expiry, strike, option_type]):
        # 返回空圖表
        return go.Figure().update_layout(title="請選擇選擇權合約")
    
    try:
        # 根據市場獲取選擇權數據
        if market == "us":
            option_data = fetch_option_data(ticker, expiry, strike, option_type, timeframe)
        else:  # "tw"
            option_data = fetch_tw_option_data(ticker, expiry, strike, option_type, timeframe)
        
        # 創建成交量圖表
        fig = create_volume_chart(option_data, 
                                f"{ticker} {expiry} {strike} {'買權' if option_type == 'call' else '賣權'} 成交量")
        return fig
    except Exception as e:
        print(f"更新成交量圖表時出錯: {e}")
        return go.Figure().update_layout(title=f"獲取數據時出錯: {str(e)}")

# 根據選擇的代理顯示參數設置
@app.callback(
    [Output("agent-params", "children", allow_duplicate=True)],
    Input("agent-dropdown", "value"),
    prevent_initial_call=True
)
def update_agent_params(agent_type):
    if agent_type == "sma":
        return [html.Div([
            # SMA參數
            html.Div([
                html.Label("短期移動平均線週期"),
                dbc.Input(id="sma-short-input", type="number", value=5, min=1, max=200),
                html.Label("長期移動平均線週期", className="mt-2"),
                dbc.Input(id="sma-long-input", type="number", value=20, min=1, max=200),
            ]),
            # 隱藏的波動率參數
            html.Div([
                html.Label("歷史波動率計算天數"),
                dbc.Input(id="volatility-days-input", type="number", value=20, min=5, max=252),
                html.Label("波動率閾值 (%)", className="mt-2"),
                dbc.Input(id="volatility-threshold-input", type="number", value=30, min=1, max=100),
            ], style={'display': 'none'}),
        ])]
    elif agent_type == "volatility":
        return [html.Div([
            # 隱藏的SMA參數
            html.Div([
                html.Label("短期移動平均線週期"),
                dbc.Input(id="sma-short-input", type="number", value=5, min=1, max=200),
                html.Label("長期移動平均線週期", className="mt-2"),
                dbc.Input(id="sma-long-input", type="number", value=20, min=1, max=200),
            ], style={'display': 'none'}),
            # 波動率參數
            html.Div([
                html.Label("歷史波動率計算天數"),
                dbc.Input(id="volatility-days-input", type="number", value=20, min=5, max=252),
                html.Label("波動率閾值 (%)", className="mt-2"),
                dbc.Input(id="volatility-threshold-input", type="number", value=30, min=1, max=100),
            ]),
        ])]
    return [html.Div()]

# 執行代理分析
@app.callback(
    Output("agent-results", "children"),
    Input("run-agent-button", "n_clicks"),
    [State("agent-dropdown", "value"),
     State("ticker-input", "value"),
     State("expiry-dropdown", "value"),
     State("strike-dropdown", "value"),
     State("option-type-dropdown", "value"),
     State("sma-short-input", "value"),
     State("sma-long-input", "value"),
     State("volatility-days-input", "value"),
     State("volatility-threshold-input", "value")]
)
def run_agent_analysis(n_clicks, agent_type, ticker, expiry, strike, option_type,
                       sma_short, sma_long, vol_days, vol_threshold):
    if n_clicks == 0 or not all([ticker, expiry, strike, option_type]):
        return "請選擇選擇權合約並點擊「執行分析」按鈕"
    
    try:
        # 獲取選擇權數據
        option_data = fetch_option_data(ticker, expiry, strike, option_type, "3mo")  # 使用較長時間範圍進行分析
        
        if agent_type == "sma":
            agent = SimpleMovingAverageAgent(short_window=sma_short, long_window=sma_long)
            result = agent.analyze(option_data)
            return html.Div([
                html.H6(f"移動平均線分析結果 ({sma_short}日/{sma_long}日)"),
                html.P(result["summary"]),
                html.Ul([html.Li(point) for point in result["points"]])
            ])
        elif agent_type == "volatility":
            agent = VolatilityAgent(window=vol_days, threshold=vol_threshold)
            result = agent.analyze(option_data)
            return html.Div([
                html.H6(f"波動率分析結果 ({vol_days}日)"),
                html.P(result["summary"]),
                html.Ul([html.Li(point) for point in result["points"]])
            ])
    except Exception as e:
        return f"分析時出錯: {str(e)}"

# 顯示選擇權詳細資料
@app.callback(
    Output("option-details-table", "children", allow_duplicate=True),
    [Input("search-button", "n_clicks"),
     Input("ticker-input", "value"),
     Input("expiry-dropdown", "value"),
     Input("strike-dropdown", "value"),
     Input("option-type-dropdown", "value"),
     Input("market-dropdown", "value")],  # 添加市場選擇
    prevent_initial_call=True
)
def display_option_details(n_clicks, ticker, expiry, strike, option_type, market):
    # 檢查是否由點擊追蹤列表項目觸發
    ctx = dash.callback_context
    if not ctx.triggered:
        raise PreventUpdate
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    if 'tracked-option' in trigger_id:
        # 如果是由點擊追蹤列表項目觸發，不執行此回調
        raise PreventUpdate
    
    if not all([ticker, expiry, strike, option_type]):
        return "請選擇選擇權合約"
    
    # 根據市場生成詳細資料
    if market == "us":
        return generate_option_details(ticker, expiry, strike, option_type)
    else:  # "tw"
        tw_details = generate_tw_option_details(ticker, expiry, strike, option_type)
        
        # 創建資料表格
        table_header = [
            html.Thead(html.Tr([
                html.Th("參數"),
                html.Th("數值")
            ]))
        ]
        
        rows = []
        for key, value in tw_details.items():
            rows.append(html.Tr([
                html.Td(key),
                html.Td(f"{value}")
            ]))
        
        table_body = [html.Tbody(rows)]
        
        return dbc.Table(table_header + table_body, bordered=True, striped=True, hover=True)

def generate_mock_option_details(ticker, expiry, strike, option_type):
    """
    生成模擬的選擇權詳細資料
    
    參數:
        ticker (str): 股票代碼
        expiry (str): 到期日
        strike (float): 履約價
        option_type (str): 選擇權類型 ('call' 或 'put')
        
    返回:
        dash_bootstrap_components.Table: 模擬的選擇權詳細資料表格
    """
    try:
        # 嘗試獲取股票價格作為基準
        stock = yf.Ticker(ticker)
        current_price = stock.history(period="1d").iloc[-1].Close
    except:
        # 如果無法獲取股票價格，使用預設值
        current_price = 100.0
    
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
    
    # 創建模擬數據
    mock_data = {
        "contractSymbol": f"{ticker}{expiry.replace('-', '')}{'C' if option_type == 'call' else 'P'}{int(strike*1000):08d}",
        "lastTradeDate": datetime.now().strftime('%Y-%m-%d'),
        "strike": strike,
        "lastPrice": round(price, 2),
        "bid": round(price * 0.95, 2),
        "ask": round(price * 1.05, 2),
        "change": round(price * 0.03 * (1 if in_the_money else -1), 2),
        "percentChange": round(3.0 * (1 if in_the_money else -1), 2),
        "volume": int(1000 * price),
        "openInterest": int(5000 * price),
        "impliedVolatility": round(0.3 + (0.1 if in_the_money else -0.1), 2),
        "inTheMoney": in_the_money,
        "contractSize": "REGULAR",
        "currency": "USD",
        "delta": round(0.6 if in_the_money else 0.4, 2),
        "gamma": round(0.05, 2),
        "theta": round(-0.03, 2),
        "vega": round(0.1, 2),
        "rho": round(0.01, 2)
    }
    
    # 創建資料表格
    table_header = [
        html.Thead(html.Tr([
            html.Th("參數"),
            html.Th("數值")
        ]))
    ]
    
    rows = []
    for key, value in mock_data.items():
        rows.append(html.Tr([
            html.Td(key),
            html.Td(f"{value}")
        ]))
    
    table_body = [html.Tbody(rows)]
    
    return dbc.Table(table_header + table_body, bordered=True, striped=True, hover=True)

# 更新當前標的資產價格信息
@app.callback(
    [Output("ticker-display", "children"),
     Output("last-update", "children"),
     Output("current-price", "children"),
     Output("current-price", "style"),
     Output("price-change", "children"),
     Output("price-change", "style"),
     Output("price-details", "children")],
    [Input("search-button", "n_clicks"),
     Input("price-update-interval", "n_intervals"),
     Input("market-dropdown", "value")],  # 添加市場選擇
    [State("ticker-input", "value")]
)
def update_current_price(n_clicks, n_intervals, market, ticker):
    if not ticker:
        return "--", "最後更新: --", "--", {}, "", {}, ""
    
    # 獲取當前時間
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    last_update_text = f"最後更新: {now}"
    
    # 如果是自動更新（而非搜尋按鈕觸發），則有25%的機率跳過API調用以減輕負載
    if n_clicks == 0 and n_intervals > 0 and random.random() < 0.25:
        mock_result = generate_mock_price_info(ticker, market)
        return ticker.upper(), last_update_text, *mock_result
    
    # 處理台灣市場
    if market == "tw":
        from components.tw_option_data import get_tw_stock_price, get_tw_stock_name, get_tw_index_futures_price
        
        # 獲取台灣股票價格和名稱
        try:
            current_price = get_tw_stock_price(ticker)
            stock_name = get_tw_stock_name(ticker)
            
            # 獲取台指期價格（無論是什麼標的都顯示台指期價格作為參考）
            tx_price = get_tw_index_futures_price()
            
            # 模擬價格變化
            price_change = random.uniform(-current_price*0.03, current_price*0.03)
            price_change_pct = (price_change / current_price) * 100
            
            # 設置價格顯示顏色
            price_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
            
            # 創建價格變化顯示
            change_text = f"{price_change:.2f} ({price_change_pct:.2f}%)"
            change_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
            
            # 模擬其他數據
            market_cap = current_price * 1000000000
            volume = int(current_price * 100000)
            day_low = current_price - abs(price_change)
            day_high = current_price + abs(price_change)
            
            # 顯示標的名稱，如果不是台指期相關，則同時顯示台指期價格
            if ticker in ["TX", "MTX", "TE", "TF"]:
                ticker_display = f"{stock_name} ({ticker})"
            else:
                ticker_display = f"{stock_name} ({ticker}) - 台指期: {tx_price:.2f}點"
            
            details = html.Div([
                dbc.Row([
                    dbc.Col(html.Div(f"市值: NT${format_large_number(market_cap)}"), width=4),
                    dbc.Col(html.Div(f"成交量: {format_large_number(volume)}"), width=4),
                    dbc.Col(html.Div(f"日內範圍: NT${day_low:.2f} - NT${day_high:.2f}"), width=4)
                ])
            ])
            
            return ticker_display, last_update_text, f"NT${current_price:.2f}", price_style, change_text, change_style, details
        except Exception as e:
            print(f"獲取台灣股票價格時出錯: {e}")
            mock_result = generate_mock_price_info(ticker, market)
            return ticker.upper(), last_update_text, *mock_result
    
    # 處理美國市場
    try:
        # 添加隨機延遲以避免 API 限制
        time.sleep(random.uniform(0.2, 0.8))
        
        # 獲取股票當前價格和相關信息
        stock = yf.Ticker(ticker)
        info = stock.info
        hist = stock.history(period="2d")
        
        if hist.empty:
            # 如果無法獲取數據，使用模擬數據
            mock_result = generate_mock_price_info(ticker, market)
            return ticker.upper(), last_update_text, *mock_result
        
        # 獲取當前價格
        current_price = hist['Close'].iloc[-1]
        
        # 計算價格變化
        if len(hist) > 1:
            prev_close = hist['Close'].iloc[-2]
            price_change = current_price - prev_close
            price_change_pct = (price_change / prev_close) * 100
        else:
            price_change = 0
            price_change_pct = 0
        
        # 設置價格顯示顏色
        price_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
        
        # 創建價格變化顯示
        change_text = f"{price_change:.2f} ({price_change_pct:.2f}%)"
        change_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
        
        # 獲取其他相關信息
        try:
            # 嘗試獲取公司名稱
            company_name = info.get('shortName', ticker.upper())
            ticker_display = f"{company_name} ({ticker.upper()})"
            
            market_cap = info.get('marketCap', None)
            market_cap_str = f"市值: ${format_large_number(market_cap)}" if market_cap else ""
            
            volume = hist['Volume'].iloc[-1]
            volume_str = f"成交量: {format_large_number(volume)}"
            
            day_range = f"日內範圍: ${hist['Low'].iloc[-1]:.2f} - ${hist['High'].iloc[-1]:.2f}"
            
            details = html.Div([
                dbc.Row([
                    dbc.Col(html.Div(market_cap_str), width=4),
                    dbc.Col(html.Div(volume_str), width=4),
                    dbc.Col(html.Div(day_range), width=4)
                ])
            ])
        except Exception as e:
            print(f"獲取詳細信息時出錯: {e}")
            ticker_display = ticker.upper()
            details = html.Div("無法獲取詳細信息")
        
        return ticker_display, last_update_text, f"${current_price:.2f}", price_style, change_text, change_style, details
    except Exception as e:
        print(f"獲取當前價格時出錯: {e}")
        mock_result = generate_mock_price_info(ticker, market)
        return ticker.upper(), last_update_text, *mock_result

def generate_mock_price_info(ticker, market="us"):
    """
    生成模擬的價格信息
    
    參數:
        ticker (str): 股票代碼
        market (str): 市場，"us" 或 "tw"
        
    返回:
        tuple: (價格, 價格樣式, 變化文本, 變化樣式, 詳細信息)
    """
    import random
    
    if market == "tw":
        # 處理台灣市場
        from components.tw_option_data import get_tw_stock_price, get_tw_stock_name, get_tw_index_futures_price
        
        try:
            # 獲取台灣股票價格和名稱
            base_price = get_tw_stock_price(ticker)
            stock_name = get_tw_stock_name(ticker)
            price_symbol = "NT$"
            
            # 獲取台指期價格
            tx_price = get_tw_index_futures_price()
        except:
            # 如果獲取台灣股票價格失敗，使用預設值
            base_price = 100.0
            price_symbol = "NT$"
            tx_price = 19500.0
    else:
        # 處理美國市場
        base_price = 100.0
        if ticker in ["SPY", "QQQ", "DIA"]:
            base_price = {"SPY": 450.0, "QQQ": 380.0, "DIA": 350.0}.get(ticker, 100.0)
        elif ticker in ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]:
            base_price = {"AAPL": 180.0, "MSFT": 350.0, "GOOGL": 140.0, "AMZN": 130.0, "META": 300.0}.get(ticker, 100.0)
        price_symbol = "$"
        tx_price = None  # 美國市場不需要台指期價格
    
    current_price = base_price * (1 + random.uniform(-0.02, 0.02))
    
    # 生成價格變化
    price_change = current_price * random.uniform(-0.01, 0.01)
    price_change_pct = (price_change / current_price) * 100
    
    # 設置價格顯示顏色
    price_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
    
    # 創建價格變化顯示
    change_text = f"{price_change:.2f} ({price_change_pct:.2f}%)"
    change_style = {"color": "#28a745" if price_change >= 0 else "#dc3545"}
    
    # 生成其他相關信息
    market_cap = base_price * 1e9  # 假設市值
    volume = int(base_price * 1e6)  # 假設成交量
    
    day_low = current_price * 0.99
    day_high = current_price * 1.01
    
    details = html.Div([
        dbc.Row([
            dbc.Col(html.Div(f"市值: {price_symbol}{format_large_number(market_cap)}"), width=4),
            dbc.Col(html.Div(f"成交量: {format_large_number(volume)}"), width=4),
            dbc.Col(html.Div(f"日內範圍: {price_symbol}{day_low:.2f} - {price_symbol}{day_high:.2f}"), width=4)
        ])
    ])
    
    # 如果是台灣市場且不是台指期相關，則在顯示名稱中加入台指期價格
    if market == "tw" and ticker not in ["TX", "MTX", "TE", "TF"]:
        ticker_display = f"{ticker.upper()} (模擬數據) - 台指期: {tx_price:.2f}點"
    else:
        ticker_display = f"{ticker.upper()} (模擬數據)"
    
    return f"{price_symbol}{current_price:.2f}", price_style, change_text, change_style, details

def format_large_number(num):
    """
    格式化大數字為易讀形式
    
    參數:
        num (int/float): 要格式化的數字
        
    返回:
        str: 格式化後的字符串
    """
    if num is None:
        return "N/A"
    
    if num >= 1e12:
        return f"{num/1e12:.2f}T"
    elif num >= 1e9:
        return f"{num/1e9:.2f}B"
    elif num >= 1e6:
        return f"{num/1e6:.2f}M"
    elif num >= 1e3:
        return f"{num/1e3:.2f}K"
    else:
        return f"{num:.2f}"

# 主程式入口
if __name__ == "__main__":
    app.run_server(debug=True)
