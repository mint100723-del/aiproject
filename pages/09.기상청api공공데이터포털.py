import streamlit as st
import pandas as pd
import requests

from datetime import datetime, timedelta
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

# 기상청 단기예보 격자 좌표
NX = 62
NY = 126

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)


# =====================================
# 2. 제목
# =====================================

st.title("🌤️ 광진구 날씨")

st.caption(
    "기상청 단기예보 API를 활용한 날씨 정보"
)

st.divider()


# =====================================
# 3. API 키 불러오기
# =====================================

try:
    API_KEY = st.secrets["kma_api"]

    if not API_KEY:
        st.error(
            "Streamlit Secrets에 kma_api 값이 비어 있습니다."
        )
        st.stop()

    API_KEY = unquote(str(API_KEY).strip())

except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Secrets에 "
        "kma_api가 등록되어 있는지 확인해 주세요."
    )
    st.stop()


# =====================================
# 4. 최신 예보 발표 시각 계산
# =====================================

def get_latest_base_time(now):
    """
    기상청 단기예보 발표 시각을 계산한다.

    발표 시각:
    02, 05, 08, 11, 14, 17, 20, 23시

    발표 후 자료가 생성되는 시간을 고려해
    현재 시각에서 10분을 뺀 뒤 계산한다.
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
            return (
                candidate.strftime("%Y%m%d"),
                base_time,
            )

    previous_day = available_time - timedelta(days=1)

    return (
        previous_day.strftime("%Y%m%d"),
        "2300",
    )


# =====================================
# 5. 기상청 API 호출
# =====================================

@st.cache_data(ttl=600, show_spinner=False)
def fetch_weather(api_key, base_date, base_time):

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

    response_data = result.get("response", {})
    header = response_data.get("header", {})

    result_code = str(
        header.get("resultCode", "")
    )

    if result_code != "00":
        message = header.get(
            "resultMsg",
            "알 수 없는 API 오류",
        )

        raise ValueError(
            f"기상청 API 오류: {result_code} - {message}"
        )

    items = (
        response_data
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

    data["fcstDate"] = (
        data["fcstDate"].astype(str)
    )

    data["fcstTime"] = (
        data["fcstTime"].astype(str).str.zfill(4)
    )

    data["category"] = (
        data["category"].astype(str)
    )

    return data


# =====================================
# 6. 특정 날짜·시간의 예보값 가져오기
# =====================================

def get_forecast_value(
    data,
    forecast_date,
    forecast_time,
    category,
):

    selected = data[
        (data["fcstDate"] == forecast_date)
        & (data["fcstTime"] == forecast_time)
        & (data["category"] == category)
    ]

    if selected.empty:
        return None

    return selected.iloc[0]["fcstValue"]


# =====================================
# 7. 오늘 최고·최저 기온 계산
# =====================================

def get_daily_temperature(data, forecast_date):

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

    # 최고·최저 기온이 제공되지 않으면
    # 해당 날짜의 시간별 기온으로 계산한다.

    day_data = data[
        (data["fcstDate"] == forecast_date)
        & (data["category"] == "TMP")
    ]

    if not day_data.empty:

        temperatures = pd.to_numeric(
            day_data["fcstValue"],
            errors="coerce",
        ).dropna()

        if not temperatures.empty:

            if maximum is None:
                maximum = temperatures.max()

            if minimum is None:
                minimum = temperatures.min()

    return maximum, minimum


# =====================================
# 8. 가장 가까운 시간 예보 찾기
# =====================================

def get_nearest_forecast(
    data,
    forecast_date,
    target_hour,
):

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
        day_data["hour"] - target_hour
    ).abs()

    nearest = day_data.sort_values(
        ["distance", "hour"]
    ).iloc[0]

    return str(nearest["fcstTime"])


# =====================================
# 9. 날씨 상태 변환
# =====================================

def get_weather_info(sky, pty):

    sky = str(sky)
    pty = str(pty)

    if pty == "1":
        return "🌧️", "비"

    if pty == "2":
        return "🌨️", "비 또는 눈"

    if pty == "3":
        return "❄️", "눈"

    if pty == "4":
        return "🌦️", "소나기"

    if sky == "1":
        return "☀️", "맑음"

    if sky == "3":
        return "⛅", "구름 많음"

    if sky == "4":
        return "☁️", "흐림"

    return "🌤️", "날씨 정보 없음"


# =====================================
# 10. 예보 정보 정리
# =====================================

def get_weather_data(
    data,
    forecast_date,
    forecast_time,
):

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

    sky = sky if sky is not None else "0"
    pty = pty if pty is not None else "0"

    icon, condition = get_weather_info(
        sky,
        pty,
    )

    return {
        "temperature": temperature,
        "icon": icon,
        "condition": condition,
        "pop": pop,
    }


# =====================================
# 11. 기온 표시
# =====================================

def format_temperature(value):

    if value is None:
        return "정보 없음"

    try:
        return f"{float(value):.1f}°"

    except (ValueError, TypeError):
        return "정보 없음"


# =====================================
# 12. API 데이터 불러오기
# =====================================

now = datetime.now(SEOUL_TZ)

base_date, base_time = get_latest_base_time(now)

try:

    with st.spinner(
        "광진구 날씨를 불러오는 중이에요..."
    ):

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
        "API 키와 Secrets 설정을 확인해 주세요."
    )

    st.stop()


# =====================================
# 13. 오늘 날씨 정보
# =====================================

today = now.date()

today_str = today.strftime("%Y%m%d")

current_forecast_time = get_nearest_forecast(
    weather_df,
    today_str,
    now.hour,
)

if current_forecast_time is None:
    current_forecast_time = "1200"

current_weather = get_weather_data(
    weather_df,
    today_str,
    current_forecast_time,
)

today_max, today_min = get_daily_temperature(
    weather_df,
    today_str,
)


# =====================================
# 14. 오늘의 날씨 화면
# =====================================

st.subheader(
    f"📍 {LOCATION} · {today.strftime('%Y년 %m월 %d일')}"
)

st.markdown("## 오늘의 기온")

col1, col2 = st.columns(2)

with col1:
    st.metric(
        label="🔥 오늘 최고 기온",
        value=format_temperature(today_max),
    )

with col2:
    st.metric(
        label="❄️ 오늘 최저 기온",
        value=format_temperature(today_min),
    )

st.info(
    f"{current_weather['icon']} "
    f"오늘의 날씨: {current_weather['condition']}"
)

st.divider()


# =====================================
# 15. 3일간 예보
# =====================================

st.subheader("📅 3일간 시간별 예보")

st.caption(
    "아침 9시 · 정오 12시 · 저녁 6시"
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
        f"### {date_label} · "
        f"{forecast_date.strftime('%m월 %d일')}"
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

        with column:

            if forecast_time is None:

                st.warning(
                    f"{time_label} 예보 없음"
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
                pop_text = "정보 없음"
            else:
                pop_text = f"{pop}%"

            # Streamlit 기본 요소만 사용
            # HTML 태그를 사용하지 않는다.

            with st.container(border=True):

                st.markdown(f"#### {time_label}")

                st.markdown(
                    f"## {weather['icon']}"
                )

                st.metric(
                    label="기온",
                    value=temperature,
                )

                st.write(
                    f"**날씨:** {weather['condition']}"
                )

                st.write(
                    f"**강수확률:** {pop_text}"
                )

st.divider()


# =====================================
# 16. 하단 안내
# =====================================

st.caption(
    "기상청 단기예보 API 기반 · 광진구 날씨 정보"
)

st.caption(
    "예보는 기상청 발표 시각에 따라 변경될 수 있어요."
)
