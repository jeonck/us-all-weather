import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

# --- 기본 설정 ---
st.set_page_config(layout="wide", page_title="미국형 올웨더 포트폴리오 분석", page_icon="🇺🇸")

# --- 포트폴리오 및 ETF 정보 ---
PORTFOLIOS = {
    "중도형 (Moderate)": {
        "미국 주식": 0.30,
        "미국 장기채": 0.40,
        "미국 중기채": 0.15,
        "금": 0.075,
        "원자재": 0.075,
    },
    "공격형 (Aggressive)": {
        "미국 주식": 0.40,
        "미국 장기채": 0.35,
        "미국 중기채": 0.10,
        "금": 0.075,
        "원자재": 0.075,
    },
    "보수형 (Conservative)": {
        "미국 주식": 0.20,
        "미국 장기채": 0.45,
        "미국 중기채": 0.20,
        "금": 0.075,
        "원자재": 0.075,
    }
}

# yfinance에서 사용할 티커 (미국 주식)
ETFS = {
    "미국 주식": "SPY",  # SPDR S&P 500 ETF Trust
    "미국 장기채": "TLT",  # iShares 20+ Year Treasury Bond ETF
    "미국 중기채": "IEF",  # iShares 7-10 Year Treasury Bond ETF
    "금": "GLD",      # SPDR Gold Shares
    "원자재": "DBC"    # Invesco DB Commodity Index Tracking Fund
}

ETF_NAMES = {
    "미국 주식": "SPDR S&P 500 ETF",
    "미국 장기채": "iShares 20+ Year Treasury Bond ETF",
    "미국 중기채": "iShares 7-10 Year Treasury Bond ETF",
    "금": "SPDR Gold Shares",
    "원자재": "Invesco DB Commodity Index Tracking Fund"
}


# --- 함수 정의 ---
@st.cache_data
def get_historical_data(tickers, start_date, end_date):
    """yfinance를 통해 여러 티커의 과거 데이터를 다운로드합니다."""
    try:
        data = yf.download(tickers, start=start_date, end=end_date, progress=False)

        if data.empty:
            st.warning("다운로드된 데이터가 없습니다. 티커 또는 기간을 확인해주세요.")
            return pd.DataFrame()

        # Check if it's a multi-level column DataFrame (multiple tickers)
        if isinstance(data.columns, pd.MultiIndex):
            # Select 'Close' for all tickers (as it's now auto-adjusted)
            if 'Close' in data.columns.get_level_values(0):
                close_data = data['Close']
            else:
                st.error("다운로드된 데이터의 MultiIndex에 'Close' 레벨이 없습니다.")
                return pd.DataFrame()
        else:
            # Assume it's a single ticker DataFrame
            if 'Close' in data.columns:
                close_data = data['Close']
            else:
                st.error("다운로드된 데이터에 'Close' 컬럼이 없습니다.")
                return pd.DataFrame()

        return close_data
    except Exception as e:
        st.error(f"데이터를 다운로드하는 중 오류가 발생했습니다: {e}")
        return pd.DataFrame()

# --- Streamlit 앱 UI ---
st.title("🇺🇸 미국형 올웨더 포트폴리오 분석기")
st.markdown("""
**레이 달리오의 올웨더 포트폴리오를 기반**으로, 투자 성향에 따라 자산 비율을 조정하여 백테스트합니다.
- **주식, 채권, 금, 원자재** 등 다양한 자산군에 분산 투자하여 시장 상황에 관계없이 안정적인 수익을 추구합니다.
- 모든 ETF는 미국 시장에 상장되어 있습니다.
""")

# --- 사용자 입력 ---
# 투자 성향 선택
profile_options = list(PORTFOLIOS.keys())
selected_profile = st.selectbox(
    "투자 성향을 선택하세요:",
    profile_options,
    index=0  # 기본값 '중도형'
)

# 분석 기간 선택
period_options = {"1년": 365, "3년": 3*365, "5년": 5*365, "10년": 10*365, "최대": None}
selected_period_label = st.selectbox(
    "분석 기간을 선택하세요:",
    list(period_options.keys()),
    index=2 # 기본값 '5년'
)
# 선택된 포트폴리오 가중치
weights = PORTFOLIOS[selected_profile]
asset_labels = list(weights.keys())
asset_weights = list(weights.values())
tickers_to_download = [ETFS[asset] for asset in asset_labels]

comparison_ticker = "FTEC"
tickers_to_download.append(comparison_ticker)

# 기간 계산
if period_options[selected_period_label] is None:
    start_date = None
    history_period = 'max'
    end_date = datetime.today()
else:
    days = period_options[selected_period_label]
    end_date = datetime.today()
    start_date = end_date - timedelta(days=days)
    history_period = None

# 데이터 가져오기
data = get_historical_data(tickers_to_download, start_date.strftime('%Y-%m-%d') if start_date else None, end_date.strftime('%Y-%m-%d'))

if not data.empty:
    # 데이터 처리: 누락된 값을 채워서 데이터 유실 방지
    data = data.ffill().bfill()

    # 티커 이름을 자산 클래스 이름으로 변경
    ticker_to_asset_map = {v: k for k, v in ETFS.items()}
    # FTEC은 비교 종목이므로 별도로 처리
    ticker_to_asset_map[comparison_ticker] = comparison_ticker
    data.columns = data.columns.map(ticker_to_asset_map)

    # 데이터가 짧은 자산에 대한 안내 표시
    for asset in data.columns:
        first_valid_date = data[asset].first_valid_index()
        if first_valid_date and start_date and first_valid_date > start_date + timedelta(days=30):
            st.info(f"참고: '{asset}'의 데이터는 {first_valid_date.strftime('%Y-%m-%d')}부터 사용 가능합니다. 이전 기간의 성과는 해당 시점의 데이터로 채워져 계산됩니다.")

    # --- 1. 자산 배분 시각화 ---
    st.header(f"'{selected_profile}' 자산 배분")

    pie_col, desc_col = st.columns([1, 1.2])
    with pie_col:
        # 파이 차트에는 포트폴리오 자산만 표시
        portfolio_asset_labels = [f"{ETF_NAMES[k]} ({k})" for k in asset_labels]
        portfolio_asset_weights = asset_weights

        fig_pie = go.Figure(data=[go.Pie(
            labels=portfolio_asset_labels,
            values=portfolio_asset_weights,
            hole=.3,
            pull=[0.05 if w > 0 else 0 for w in portfolio_asset_weights]
        )])
        fig_pie.update_traces(textinfo='percent+label', textfont_size=12)
        fig_pie.update_layout(
            showlegend=False,
            height=400,
            margin=dict(t=0, b=0, l=0, r=0)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with desc_col:
        st.markdown("#### 추천 ETF 및 비율")
        for asset, weight in weights.items():
            st.markdown(f"- **{asset}**: {weight:.1%} (_{ETF_NAMES.get(asset, asset)}_)")

    # --- 2. 포트폴리오 성과 백테스트 ---
    st.header("포트폴리오 성과 백테스트")

    # 수익률 계산
    returns = data.pct_change().dropna()

    # 포트폴리오 일일 수익률 (안정성 개선)
    # comparison_ticker는 포트폴리오 가중치에 포함되지 않으므로 제외
    portfolio_returns_data = returns.drop(columns=[comparison_ticker], errors='ignore')
    portfolio_weights_series = pd.Series(weights)
    portfolio_returns = (portfolio_returns_data * portfolio_weights_series[portfolio_returns_data.columns]).sum(axis=1)

    # 누적 수익률 계산
    # 개별 자산
    cumulative_returns = (1 + returns).cumprod()
    # 포트폴리오
    portfolio_cumulative_returns = (1 + portfolio_returns).cumprod()

    # --- 차트 시각화 ---
    fig_line = go.Figure()

    # 포트폴리오 누적 수익률 추가
    fig_line.add_trace(go.Scatter(
        x=portfolio_cumulative_returns.index,
        y=portfolio_cumulative_returns,
        name='내 포트폴리오',
        line=dict(color='gold', width=4)
    ))

    # FTEC 누적 수익률 추가
    if comparison_ticker in cumulative_returns.columns:
                    fig_line.add_trace(go.Scatter(
                        x=cumulative_returns.index,
                        y=cumulative_returns[comparison_ticker],
                        name=f"{comparison_ticker} Performance",
                        line=dict(color='#0000CD', width=2, dash='dot')
                    ))
    # 개별 자산 누적 수익률 추가 (FTEC 제외)
    for asset in cumulative_returns.columns:
        if asset != comparison_ticker:
            fig_line.add_trace(go.Scatter(
                x=cumulative_returns.index,
                y=cumulative_returns[asset],
                name=f"{ETF_NAMES.get(asset, asset)} ({asset})",
                line=dict(width=1.5),
                visible='legendonly' # 기본적으로 숨김 처리
            ))

    fig_line.update_layout(
        title=f"'{selected_profile}' 포트폴리오 및 {comparison_ticker} 누적 수익률 ({selected_period_label})",
        yaxis_title='누적 수익률 (초기 투자금 = 1)',
        xaxis_title=None,
        template='plotly_dark',
        height=600,
        hovermode="x unified",
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(255, 255, 255, 0.1)", # Slightly transparent background
            bordercolor="rgba(255, 255, 255, 0.2)",
            borderwidth=1
        ),
        margin=dict(l=0, r=0, t=50, b=50) # Set left and right margins to 0
    )
    st.plotly_chart(fig_line, use_container_width=True)

else:
    st.warning("선택된 기간에 대한 데이터를 가져올 수 없습니다. 더 짧은 기간을 선택하거나 나중에 다시 시도해주세요.")
