import streamlit as st
import pandas as pd
import requests

from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote


# =====================================
# 1. 페이지 설정
# =====================================

st.set_page_config(
    page_title="광진구 날씨",
    page_icon="🌤️",
    layout="wide",
)

SEOUL_TZ = ZoneInfo("Asia/Seoul")

LOCATION = "서울 광진구"
NX = 62
NY = 126

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(
            135deg,
            #dff5ff 0%,
            #f5f9ff 50%,
            #fff1d6 100%
        );
    }

    .block-container {
        max-width: 1100px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    .weather-title {
        font-size: 2.6rem;
        font-weight: 800;
        color: #183b56;
        text-align: center;
        margin-bottom: 0.2rem;
    }

    .weather-subtitle {
        text-align: center;
        color: #486581;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }

    .main-weather {
        background: rgba(255, 255, 255, 0.78);
        border-radius: 25px;
        padding: 28px;
        text-align: center;
        box-shadow: 0 8px 25px rgba(31, 70, 100, 0.08);
        margin-bottom: 1.5rem;
    }

    .main-temp {
        font-size: 4.5rem;
        font-weight: 800;
        color: #183b56;
        line-height: 1.2;
    }

    .main-condition {
        font-size: 1.4rem;
        color: #486581;
        margin: 10px 0 20px 0;
    }

    .main-label {
        font-size: 1rem;
        color: #627d98;
    }

    .main-date {
        font-size: 1rem;
        color: #486581;
        margin-bottom: 15px;
    }

    .forecast-card {
        background: rgba(255, 255, 255, 0.85);
        border-radius: 18px;
        padding: 16px 12px;
        text-align: center;
        min-height: 185px;
        box-shadow: 0 5px 15px rgba(31, 70, 100, 0.06);
        margin-bottom: 10px;
    }

    .forecast-time {
        font-weight: 700;
        color: #334e68;
        font-size: 1rem;
    }

    .forecast-icon {
        font-size: 2.5rem;
        margin: 8px 0;
    }

    .forecast-temp {
        font-size: 1.7rem;
        font-weight: 800;
        color: #183b56;
    }

    .forecast-condition {
        font-size: 0.95rem;
        color: #486581;
        margin: 6px 0;
    }

    .forecast-pop {
        font-size: 0.9rem;
        color: #627d98;
    }

    .section-title {
        color: #183b56;
        font-size: 1.45rem;
        font-weight: 800;
        margin-top: 1.5rem;
        margin-bottom: 0.8rem;
    }

    .footer {
        text-align: center;
        color: #627d98;
        font-size: 0.85rem;
        margin-top: 2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================
# 2. 날씨 상태에 따른 디자인
# =====================================

def get_weather_info(sky, pty):
    """
    기상청 하늘상태(SKY), 강수형태(PTY)를
    이모지와 날씨 설명으로 변환한다.
    """

    sky = str(sky)
    pty = str(pty)

    if pty == "1":
        return "🌧️", "비", "rain"

    if pty == "2":
        return "🌨️", "비/눈", "snow"

    if pty == "3":
        return "❄️", "눈", "snow"

    if pty == "4":
        return "🌦️", "소나기", "rain"

    if sky == "1":
        return "☀️", "맑음", "sunny"

    if sky == "3":
        return "⛅", "구름 많음", "cloudy"

    if sky == "4":
        return "☁️", "흐림", "cloudy"

    return "🌤️", "날씨 정보 없음", "cloudy"


def apply_weather_theme(theme):
    """날씨에 따라 페이지 배경색을 변경한다."""

    themes = {
        "sunny": """
            linear-gradient(
                135deg,
                #fff3b0 0%,
                #ffe0b2 50%,
                #fff8e1 100%
            )
        """,
        "cloudy": """
            linear-gradient(
                135deg,
                #dce6f1 0%,
                #eaf0f7 50%,
                #f5f7fa 100%
            )
        """,
        "rain": """
            linear-gradient(
                135deg,
                #b7c9e2 0%,
                #d6e2f0 50%,
                #edf2f7 100%
            )
        """,
        "snow": """
            linear-gradient(
                135deg,
                #e0f2fe 0%,
                #f0f9ff 50%,
                #ffffff 100%
            )
        """,
    }

    background = themes.get(theme, themes["cloudy"])

    st.markdown(
        f"""
        <style>
        .stApp {{
            background: {background};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# =====================================
# 3. API 키 확인
# =====================================

try:
    API_KEY = st.secrets["kma_api"]

    if not API_KEY:
        st.error("Secrets에 kma_api 값이 비어 있습니다.")
        st.stop()

    # URL 인코딩된 인증키도 처리
    API_KEY = unquote(str(API_KEY).strip())

except Exception:
    st.error(
        "기상청 API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Secrets에 kma_api가 등록되어 있는지 확인해 주세요."
    )
    st.stop()


# =====================================
# 4. 최신 예보 발표 시각 계산
# =====================================

def get_latest_base_time(now):
    """
    단기예보 발표 시각:
    02, 05, 08, 11, 14, 17, 20, 23시

    발표 후 자료가 생성되는 시간을 고려해
    현재 시각에서 10분을 뺀 뒤 최신 발표 시각을 찾는다.
    """

    available_time = now - timedelta(minutes=10)

    base_times = [
        "0200",
        "0500",
        "0800",
        "1100",
        "1400",
        "1700",
        "2000",
        "2300",
    ]

    for base_time in reversed(base_times):
        hour = int(base_time[:2])

        candidate = available_time.replace(
            hour=hour,
            minute=0,
            second=0,
            microsecond=0,
        )

        if candidate <= available_time:
            return candidate.strftime("%Y%m%d"), base_time

    previous_day = available_time - timedelta(days=1)

    return previous_day.strftime("%Y%m%d"), "2300"


# =====================================
# 5. 기상청 단기예보 API 호출
# =====================================

@st.cache_data(ttl=600, show_spinner=False)
def fetch_weather(api_key, base_date, base_time):
    """기상청 단기예보 데이터를 가져온다."""

    params = {
        "serviceKey": api_key,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": NX,
        "ny": NY,
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=20,
    )

    response.raise_for_status()

    result = response.json()

    header = (
        result.get("response", {})
        .get("header", {})
    )

    result_code = str(header.get("resultCode", ""))

    if result_code != "00":
        message = header.get(
            "resultMsg",
            "알 수 없는 API 오류",
        )

        raise ValueError(
            f"기상청 API 오류: {result_code} - {message}"
        )

    items = (
        result.get("response", {})
        .get("body", {})
        .get("items", {})
        .get("item", [])
    )

    if not items:
        raise ValueError(
            "기상청에서 예보 데이터를 제공하지 않았습니다."
        )

    data = pd.DataFrame(items)

    required_columns = [
        "fcstDate",
        "fcstTime",
        "category",
        "fcstValue",
    ]

    for column in required_columns:
        if column not in data.columns:
            raise ValueError(
                f"API 응답에 {column} 항목이 없습니다."
            )

    data["fcstDate"] = data["fcstDate"].astype(str)
    data["fcstTime"] = data["fcstTime"].astype(str)
    data["category"] = data["category"].astype(str)

    return data


# =====================================
# 6. 예보 데이터 정리
# =====================================

def get_forecast_value(data, forecast_date, forecast_time, category):
    """특정 날짜, 시간, 항목의 예보값을 가져온다."""

    selected = data[
        (data["fcstDate"] == forecast_date)
        & (data["fcstTime"] == forecast_time)
        & (data["category"] == category)
    ]

    if selected.empty:
        return None

    return selected.iloc[0]["fcstValue"]


def get_daily_temperature(data, forecast_date):
    """하루의 최고·최저 기온을 가져온다."""

    maximum = get_forecast_value(
        data,
        forecast_date,
        "1500",
        "TMX",
    )

    minimum = get_forecast_value(
        data,
        forecast_date,
        "0600",
        "TMN",
    )

    # TMX/TMN이 없으면 시간별 기온으로 계산
    day_data = data[
        (data["fcstDate"] == forecast_date)
        & (data["category"] == "TMP")
    ]

    if not day_data.empty:
        temperatures = pd.to_numeric(
            day_data["fcstValue"],
            errors="coerce",
        ).dropna()

        if maximum is None and not temperatures.empty:
            maximum = temperatures.max()

        if minimum is None and not temperatures.empty:
            minimum = temperatures.min()

    return maximum, minimum


def get_nearest_forecast(data, forecast_date, target_time):
    """
    목표 시각과 가장 가까운 예보를 선택한다.
    같은 날짜의 예보만 사용한다.
    """

    day_data = data[
        (data["fcstDate"] == forecast_date)
        & (data["category"] == "TMP")
    ].copy()

    if day_data.empty:
        return None

    day_data["hour"] = (
        day_data["fcstTime"]
        .str[:2]
        .astype(int)
    )

    day_data["distance"] = (
        day_data["hour"] - target_time
    ).abs()

    nearest = day_data.sort_values(
        ["distance", "hour"]
    ).iloc[0]

    return str(nearest["fcstTime"])


def format_temperature(value):
    """기온을 보기 좋은 문자열로 변환한다."""

    if value is None:
        return "정보 없음"

    try:
        return f"{float(value):.1f}°"
    except (ValueError, TypeError):
        return "정보 없음"


def get_weather_data(data, forecast_date, forecast_time):
    """시간별 예보를 한 번에 정리한다."""

    temperature = get_forecast_value(
        data,
        forecast_date,
        forecast_time,
        "TMP",
    )

    sky = get_forecast_value(
        data,
        forecast_date,
        forecast_time,
        "SKY",
    )

    pty = get_forecast_value(
        data,
        forecast_date,
        forecast_time,
        "PTY",
    )

    pop = get_forecast_value(
        data,
        forecast_date,
        forecast_time,
        "POP",
    )

    # 정보가 없는 경우 기본값
    sky = sky if sky is not None else "0"
    pty = pty if pty is not None else "0"

    icon, condition, theme = get_weather_info(
        sky,
        pty,
    )

    return {
        "temperature": temperature,
        "icon": icon,
        "condition": condition,
        "pop": pop,
        "theme": theme,
    }


# =====================================
# 7. 앱 실행
# =====================================

now = datetime.now(SEOUL_TZ)

base_date, base_time = get_latest_base_time(now)

try:
    with st.spinner("광진구의 날씨를 불러오는 중이에요..."):
        weather_df = fetch_weather(
            API_KEY,
            base_date,
            base_time,
        )

except requests.exceptions.Timeout:
    st.error(
        "기상청 서버 응답이 지연되고 있어요. "
        "잠시 후 다시 시도해 주세요."
    )
    st.stop()

except requests.exceptions.RequestException:
    st.error(
        "기상청 API 서버에 연결할 수 없습니다. "
        "인터넷 연결이나 API 서비스 상태를 확인해 주세요."
    )
    st.stop()

except ValueError as error:
    st.error(str(error))
    st.stop()

except Exception:
    st.error(
        "날씨 정보를 불러오는 중 오류가 발생했습니다. "
        "API 키와 Streamlit Secrets 설정을 확인해 주세요."
    )
    st.stop()


# =====================================
# 8. 현재 날씨 디자인 적용
# =====================================

today = now.date()

today_str = today.strftime("%Y%m%d")

# 현재 시각과 가장 가까운 예보를 사용
current_forecast_time = get_nearest_forecast(
    weather_df,
    today_str,
    now.hour,
)

if current_forecast_time is None:
    # 오늘 예보가 없으면 정오 예보를 시도
    current_forecast_time = "1200"

current_weather = get_weather_data(
    weather_df,
    today_str,
    current_forecast_time,
)

apply_weather_theme(current_weather["theme"])


# =====================================
# 9. 상단 제목
# =====================================

st.markdown(
    '<div class="weather-title">🌤️ 오늘의 날씨</div>',
    unsafe_allow_html=True,
)

st.markdown(
    f'<div class="weather-subtitle">'
    f'{LOCATION} · {now.strftime("%Y년 %m월 %d일")}'
    f'</div>',
    unsafe_allow_html=True,
)


# =====================================
# 10. 오늘 최고·최저 기온
# =====================================

today_max, today_min = get_daily_temperature(
    weather_df,
    today_str,
)

st.markdown(
    f"""
    <div class="main-weather">
        <div class="main-date">
            {today.strftime("%Y년 %m월 %d일")} 오늘의 날씨
        </div>

        <div class="main-temp">
            {format_temperature(today_max)}
            <span style="font-size: 1.5rem;">/</span>
            {format_temperature(today_min)}
        </div>

        <div class="main-condition">
            {current_weather["icon"]}
            {current_weather["condition"]}
        </div>

        <div class="main-label">
            최고 기온 / 최저 기온
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# =====================================
# 11. 오늘부터 3일간 예보
# =====================================

st.markdown(
    '<div class="section-title">📅 3일간 시간별 예보</div>',
    unsafe_allow_html=True,
)

st.caption(
    "아침 9시 · 정오 12시 · 저녁 6시 예보를 보여줘요."
)

target_times = [
    (9, "아침 9시"),
    (12, "정오 12시"),
    (18, "저녁 6시"),
]

forecast_dates = [
    today + timedelta(days=i)
    for i in range(3)
]

for forecast_date in forecast_dates:

    date_str = forecast_date.strftime("%Y%m%d")

    if forecast_date == today:
        date_label = "오늘"
    elif forecast_date == today + timedelta(days=1):
        date_label = "내일"
    else:
        date_label = "모레"

    st.markdown(
        f'<div class="section-title">'
        f'{date_label} · {forecast_date.strftime("%m월 %d일")}'
        f'</div>',
        unsafe_allow_html=True,
    )

    columns = st.columns(3)

    for column, (target_hour, time_label) in zip(
        columns,
        target_times,
    ):

        forecast_time = get_nearest_forecast(
            weather_df,
            date_str,
            target_hour,
        )

        if forecast_time is None:
            with column:
                st.warning(
                    f"{time_label} 예보를 불러올 수 없어요."
                )
            continue

        weather = get_weather_data(
            weather_df,
            date_str,
            forecast_time,
        )

        temperature = format_temperature(
            weather["temperature"]
        )

        pop = weather["pop"]

        if pop is None:
            pop_text = "강수확률 정보 없음"
        else:
            pop_text = f"강수확률 {pop}%"


        with column:
            st.markdown(
                f"""
                <div class="forecast-card">
                    <div class="forecast-time">
                        {time_label}
                    </div>

                    <div class="forecast-icon">
                        {weather["icon"]}
                    </div>

                    <div class="forecast-temp">
                        {temperature}
                    </div>

                    <div class="forecast-condition">
                        {weather["condition"]}
                    </div>

                    <div class="forecast-pop">
                        {pop_text}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# =====================================
# 12. 날씨 정보 안내
# =====================================

st.markdown(
    """
    <div class="footer">
        기상청 단기예보 API 기반 · 광진구 날씨 정보<br>
        예보는 기상청 발표 시각에 따라 변경될 수 있어요.
    </div>
    """,
    unsafe_allow_html=True,
)
