import pandas as pd
import numpy as np

class BaseAgent:
    """
    分析代理的基類
    """
    def __init__(self):
        pass
    
    def analyze(self, data):
        """
        分析數據
        
        參數:
            data (pandas.DataFrame): 選擇權價格數據
            
        返回:
            dict: 分析結果
        """
        raise NotImplementedError("子類必須實現analyze方法")

class SimpleMovingAverageAgent(BaseAgent):
    """
    基於移動平均線的分析代理
    """
    def __init__(self, short_window=5, long_window=20):
        """
        初始化移動平均線代理
        
        參數:
            short_window (int): 短期移動平均線的窗口大小
            long_window (int): 長期移動平均線的窗口大小
        """
        super().__init__()
        self.short_window = short_window
        self.long_window = long_window
    
    def analyze(self, data):
        """
        基於移動平均線分析選擇權價格趨勢
        
        參數:
            data (pandas.DataFrame): 選擇權價格數據
            
        返回:
            dict: 分析結果
        """
        # 確保數據足夠
        if len(data) < self.long_window:
            return {
                "summary": f"數據點不足，需要至少 {self.long_window} 個數據點進行分析。",
                "points": ["數據不足以進行有效分析。"]
            }
        
        # 計算移動平均線
        data['SMA_short'] = data['Close'].rolling(window=self.short_window).mean()
        data['SMA_long'] = data['Close'].rolling(window=self.long_window).mean()
        
        # 去除NaN值並創建一個副本以避免SettingWithCopyWarning
        data = data.dropna().copy()
        
        if len(data) == 0:
            return {
                "summary": "計算移動平均線後沒有足夠的數據點。",
                "points": ["數據不足以進行有效分析。"]
            }
        
        # 檢測交叉點
        data['Signal'] = 0
        data.loc[data['SMA_short'] > data['SMA_long'], 'Signal'] = 1
        data.loc[data['SMA_short'] < data['SMA_long'], 'Signal'] = -1
        
        # 檢測信號變化
        data['Signal_Change'] = data['Signal'].diff()
        
        # 獲取最近的信號
        last_signal = data['Signal'].iloc[-1]
        recent_cross = data[data['Signal_Change'] != 0].iloc[-1] if any(data['Signal_Change'] != 0) else None
        
        # 計算趨勢強度
        recent_trend = data['Close'].iloc[-self.short_window:].mean() - data['Close'].iloc[-self.long_window:-self.short_window].mean()
        trend_strength = abs(recent_trend / data['Close'].mean()) * 100
        
        # 生成分析結果
        summary = ""
        points = []
        
        if last_signal == 1:
            summary = f"當前處於上升趨勢。短期均線({self.short_window}日)位於長期均線({self.long_window}日)上方。"
            points.append(f"趨勢強度: {trend_strength:.2f}%")
            
            if recent_cross is not None and recent_cross['Signal_Change'] == 2:
                # 獲取交叉點的索引位置而不是時間戳
                cross_idx = data[data['Signal_Change'] == 2].index.get_loc(recent_cross.name)
                days_since_cross = len(data) - cross_idx - 1
                points.append(f"黃金交叉發生於 {days_since_cross} 個交易時段前，這是看漲信號。")
            
            if trend_strength > 5:
                points.append("趨勢較強，可能會持續上漲。")
            else:
                points.append("趨勢較弱，可能會出現盤整或反轉。")
        
        elif last_signal == -1:
            summary = f"當前處於下降趨勢。短期均線({self.short_window}日)位於長期均線({self.long_window}日)下方。"
            points.append(f"趨勢強度: {trend_strength:.2f}%")
            
            if recent_cross is not None and recent_cross['Signal_Change'] == -2:
                # 獲取交叉點的索引位置而不是時間戳
                cross_idx = data[data['Signal_Change'] == -2].index.get_loc(recent_cross.name)
                days_since_cross = len(data) - cross_idx - 1
                points.append(f"死亡交叉發生於 {days_since_cross} 個交易時段前，這是看跌信號。")
            
            if trend_strength > 5:
                points.append("趨勢較強，可能會持續下跌。")
            else:
                points.append("趨勢較弱，可能會出現盤整或反轉。")
        
        else:
            summary = "無明確趨勢。"
            points.append("短期均線與長期均線接近，市場可能處於盤整狀態。")
        
        # 檢查價格與均線的關係
        last_price = data['Close'].iloc[-1]
        last_short_sma = data['SMA_short'].iloc[-1]
        last_long_sma = data['SMA_long'].iloc[-1]
        
        price_vs_short = (last_price - last_short_sma) / last_short_sma * 100
        price_vs_long = (last_price - last_long_sma) / last_long_sma * 100
        
        if abs(price_vs_short) > 3:
            if price_vs_short > 0:
                points.append(f"當前價格高於短期均線 {price_vs_short:.2f}%，可能超買。")
            else:
                points.append(f"當前價格低於短期均線 {abs(price_vs_short):.2f}%，可能超賣。")
        
        if abs(price_vs_long) > 5:
            if price_vs_long > 0:
                points.append(f"當前價格高於長期均線 {price_vs_long:.2f}%，整體趨勢向上。")
            else:
                points.append(f"當前價格低於長期均線 {abs(price_vs_long):.2f}%，整體趨勢向下。")
        
        return {
            "summary": summary,
            "points": points
        }

class VolatilityAgent(BaseAgent):
    """
    基於波動率的分析代理
    """
    def __init__(self, window=20, threshold=30):
        """
        初始化波動率代理
        
        參數:
            window (int): 計算歷史波動率的窗口大小
            threshold (float): 波動率閾值（百分比）
        """
        super().__init__()
        self.window = window
        self.threshold = threshold
    
    def analyze(self, data):
        """
        基於波動率分析選擇權價格
        
        參數:
            data (pandas.DataFrame): 選擇權價格數據
            
        返回:
            dict: 分析結果
        """
        # 確保數據足夠
        if len(data) < self.window:
            return {
                "summary": f"數據點不足，需要至少 {self.window} 個數據點進行分析。",
                "points": ["數據不足以進行有效分析。"]
            }
        
        # 計算每日回報率
        data['Returns'] = data['Close'].pct_change() * 100
        
        # 計算歷史波動率 (年化標準差)
        # 假設一年有252個交易日，每日有 6.5 小時交易時間，每15分鐘一個數據點
        trading_periods_per_day = 6.5 * 60 / 15  # 每日數據點數
        annualization_factor = np.sqrt(252 * trading_periods_per_day / self.window)
        
        rolling_std = data['Returns'].rolling(window=self.window).std()
        data['Volatility'] = rolling_std * annualization_factor
        
        # 去除NaN值並創建一個副本以避免SettingWithCopyWarning
        data = data.dropna().copy()
        
        if len(data) == 0:
            return {
                "summary": "計算波動率後沒有足夠的數據點。",
                "points": ["數據不足以進行有效分析。"]
            }
        
        # 獲取最近的波動率
        current_volatility = data['Volatility'].iloc[-1]
        avg_volatility = data['Volatility'].mean()
        
        # 計算波動率趨勢
        volatility_trend = data['Volatility'].iloc[-5:].mean() - data['Volatility'].iloc[-10:-5].mean()
        
        # 生成分析結果
        summary = ""
        points = []
        
        if current_volatility > self.threshold:
            summary = f"當前波動率較高 ({current_volatility:.2f}%)，超過設定閾值 {self.threshold}%。"
            points.append("高波動率環境下，選擇權價格可能會有較大幅度的變動。")
            
            if volatility_trend > 0:
                points.append(f"波動率呈上升趨勢 (+{volatility_trend:.2f}%)，市場不確定性增加。")
            else:
                points.append(f"波動率雖高但呈下降趨勢 ({volatility_trend:.2f}%)，市場可能逐漸趨於穩定。")
        else:
            summary = f"當前波動率處於正常水平 ({current_volatility:.2f}%)，低於設定閾值 {self.threshold}%。"
            
            if volatility_trend > 0:
                points.append(f"波動率呈上升趨勢 (+{volatility_trend:.2f}%)，市場不確定性可能增加。")
            else:
                points.append(f"波動率呈下降趨勢 ({volatility_trend:.2f}%)，市場相對穩定。")
        
        # 與平均波動率比較
        vol_vs_avg = (current_volatility - avg_volatility) / avg_volatility * 100
        if vol_vs_avg > 20:
            points.append(f"當前波動率高於平均水平 {vol_vs_avg:.2f}%，可能是市場情緒變化或重大事件的影響。")
        elif vol_vs_avg < -20:
            points.append(f"當前波動率低於平均水平 {abs(vol_vs_avg):.2f}%，市場相對平靜。")
        else:
            points.append("當前波動率接近歷史平均水平。")
        
        # 檢查價格與波動率的關係
        price_change = data['Close'].pct_change(self.window).iloc[-1] * 100
        if abs(price_change) > 10 and current_volatility > self.threshold:
            if price_change > 0:
                points.append(f"價格在高波動率環境下上漲了 {price_change:.2f}%，可能是突發利好消息導致。")
            else:
                points.append(f"價格在高波動率環境下下跌了 {abs(price_change):.2f}%，可能是突發利空消息導致。")
        
        return {
            "summary": summary,
            "points": points
        }

class CustomAgent(BaseAgent):
    """
    自定義分析代理的基類
    
    用戶可以繼承此類來實現自己的分析邏輯
    """
    def __init__(self, **kwargs):
        """
        初始化自定義代理
        
        參數:
            **kwargs: 自定義參數
        """
        super().__init__()
        self.params = kwargs
    
    def analyze(self, data):
        """
        自定義分析邏輯
        
        參數:
            data (pandas.DataFrame): 選擇權價格數據
            
        返回:
            dict: 分析結果
        """
        # 這裡應該由用戶實現自己的分析邏輯
        return {
            "summary": "這是一個自定義代理的示例。請實現您自己的分析邏輯。",
            "points": ["自定義分析點1", "自定義分析點2"]
        }
