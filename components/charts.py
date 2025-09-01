import plotly.graph_objects as go
import pandas as pd

def create_price_chart(data, chart_type='line', title='選擇權價格圖表'):
    """
    創建價格圖表
    
    參數:
        data (pandas.DataFrame): 包含價格數據的DataFrame
        chart_type (str): 圖表類型 ('line', 'candle', 'ohlc')
        title (str): 圖表標題
        
    返回:
        plotly.graph_objects.Figure: 價格圖表
    """
    fig = go.Figure()
    
    if chart_type == 'line':
        # 線圖
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['Close'],
            mode='lines',
            name='收盤價',
            line=dict(color='#17BECF', width=2)
        ))
    elif chart_type == 'candle':
        # 蠟燭圖
        fig.add_trace(go.Candlestick(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='K線圖',
            increasing_line_color='#FF0000',  # 紅色表示上漲
            decreasing_line_color='#00FF00'   # 綠色表示下跌
        ))
    elif chart_type == 'ohlc':
        # OHLC圖
        fig.add_trace(go.Ohlc(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='OHLC',
            increasing_line_color='#FF0000',
            decreasing_line_color='#00FF00'
        ))
    
    # 設置圖表佈局
    fig.update_layout(
        title=title,
        xaxis_title='時間',
        yaxis_title='價格',
        xaxis_rangeslider_visible=False,
        template='plotly_white',
        height=500,
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    # 添加網格線
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='LightGrey'
    )
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='LightGrey'
    )
    
    return fig

def create_volume_chart(data, title='選擇權成交量圖表'):
    """
    創建成交量圖表
    
    參數:
        data (pandas.DataFrame): 包含成交量數據的DataFrame
        title (str): 圖表標題
        
    返回:
        plotly.graph_objects.Figure: 成交量圖表
    """
    fig = go.Figure()
    
    # 添加成交量柱狀圖
    colors = ['#17BECF' if row['Close'] >= row['Open'] else '#7F7F7F' for _, row in data.iterrows()]
    
    fig.add_trace(go.Bar(
        x=data.index,
        y=data['Volume'],
        name='成交量',
        marker_color=colors
    ))
    
    # 設置圖表佈局
    fig.update_layout(
        title=title,
        xaxis_title='時間',
        yaxis_title='成交量',
        template='plotly_white',
        height=300,
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    # 添加網格線
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='LightGrey'
    )
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='LightGrey'
    )
    
    return fig

def add_technical_indicator(fig, data, indicator_type, params=None):
    """
    向圖表添加技術指標
    
    參數:
        fig (plotly.graph_objects.Figure): 現有圖表
        data (pandas.DataFrame): 價格數據
        indicator_type (str): 指標類型 ('sma', 'ema', 'bollinger', 'rsi')
        params (dict): 指標參數
        
    返回:
        plotly.graph_objects.Figure: 添加了指標的圖表
    """
    if params is None:
        params = {}
    
    if indicator_type == 'sma':
        # 簡單移動平均線
        window = params.get('window', 20)
        sma = data['Close'].rolling(window=window).mean()
        fig.add_trace(go.Scatter(
            x=data.index,
            y=sma,
            mode='lines',
            name=f'SMA ({window})',
            line=dict(color='#FF8C00', width=1.5)
        ))
    
    elif indicator_type == 'ema':
        # 指數移動平均線
        window = params.get('window', 20)
        ema = data['Close'].ewm(span=window, adjust=False).mean()
        fig.add_trace(go.Scatter(
            x=data.index,
            y=ema,
            mode='lines',
            name=f'EMA ({window})',
            line=dict(color='#9370DB', width=1.5)
        ))
    
    elif indicator_type == 'bollinger':
        # 布林帶
        window = params.get('window', 20)
        std_dev = params.get('std_dev', 2)
        
        sma = data['Close'].rolling(window=window).mean()
        rolling_std = data['Close'].rolling(window=window).std()
        
        upper_band = sma + (rolling_std * std_dev)
        lower_band = sma - (rolling_std * std_dev)
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=sma,
            mode='lines',
            name=f'SMA ({window})',
            line=dict(color='#FF8C00', width=1.5)
        ))
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=upper_band,
            mode='lines',
            name='上軌',
            line=dict(color='rgba(250, 128, 114, 0.7)', width=1),
            fill=None
        ))
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=lower_band,
            mode='lines',
            name='下軌',
            line=dict(color='rgba(250, 128, 114, 0.7)', width=1),
            fill='tonexty',
            fillcolor='rgba(250, 128, 114, 0.1)'
        ))
    
    elif indicator_type == 'rsi':
        # 相對強弱指數
        window = params.get('window', 14)
        
        # 計算RSI
        delta = data['Close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        avg_gain = gain.rolling(window=window).mean()
        avg_loss = loss.rolling(window=window).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        # 創建新的子圖表
        fig.add_trace(go.Scatter(
            x=data.index,
            y=rsi,
            mode='lines',
            name=f'RSI ({window})',
            line=dict(color='#8A2BE2', width=1.5),
            yaxis="y2"
        ))
        
        # 添加RSI參考線
        fig.add_shape(
            type="line",
            x0=data.index[0],
            y0=70,
            x1=data.index[-1],
            y1=70,
            line=dict(color="red", width=1, dash="dash"),
            yref="y2"
        )
        
        fig.add_shape(
            type="line",
            x0=data.index[0],
            y0=30,
            x1=data.index[-1],
            y1=30,
            line=dict(color="green", width=1, dash="dash"),
            yref="y2"
        )
        
        # 更新佈局以包含第二個Y軸
        fig.update_layout(
            yaxis2=dict(
                title="RSI",
                overlaying="y",
                side="right",
                range=[0, 100]
            )
        )
    
    return fig
