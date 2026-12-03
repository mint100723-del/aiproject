
import streamlit as st
import requests
import time

# ==========================================
# 1. 페이지 기본 설정
# ==========================================

st.set_page_config(
    page_title="AI 소감문 작성소",
    page_icon="📝",
    layout="wide"
)

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.main-title {
    font-size: 38px;
    font-weight: 800;
    color: #263B70;
    text-align: center;
    padding: 15px;
}
.sub-title {
    text-align: center;
    color: #777777;
    font-size: 16px;
    margin-bottom: 30px;
}
.section-box {
    background-color: #F2F5FC;
    padding: 15px;
    border-radius: 12px;
    margin-top: 10px;
}
div.stButton > button[kind="primary"] {
    background-color: #334B85;
    color: white;
    border-radius: 10px;
    height: 50px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">📝 AI 소감문 작성소</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">교육 활동을 되돌아보고 나만의 소감문을 완성해 보세요.</div>',
    unsafe_allow_html=True
)

st.divider()

# ==========================================
# 3. 소감문 핵심 단어 30개
# ==========================================

WORD_CATEGORIES = {
    "🌱 1. 동기와 계기": [
        "문제의식",
        "관심사",
        "친숙함",
        "호기심",
        "막연함",
        "동기부여",
        "주안점"
    ],

    "🔍 2. 과정과 몰입": [
        "시행착오",
        "심층적",
        "다각도",
        "분석적",
        "치열함",
        "몰입",
        "유기적",
        "메커니즘"
    ],

    "💡 3. 깨달음과 변화": [
        "터득",
        "안목",
        "지평을 넓히다",
        "통찰력",
        "자기성찰",
        "패러다임 전환",
        "가치관",
        "괴리"
    ],

    "🚀 4. 적용과 다짐": [
        "지향",
        "지속가능성",
        "환기하다",
        "귀감",
        "실천적",
        "연계",
        "발판"
    ]
}

# ==========================================
# 4. 세션 상태 초기화
# ==========================================

if "generated_review" not in st.session_state:
    st.session_state.generated_review = ""

if "review_editor" not in st.session_state:
    st.session_state.review_editor = ""

if "actual_count" not in st.session_state:
    st.session_state.actual_count = 0

# ==========================================
# 5. 교육 정보 입력
# ==========================================

st.subheader("📌 1. 교육 정보 입력")

education_name = st.text_input(
    "교육명",
    placeholder="예: 인공지능과 미래 사회 교육"
)

target_count = st.number_input(
    "원하는 소감문 글자 수 (공백 제외)",
    min_value=50,
    max_value=5000,
    value=500,
    step=50
)

st.caption("※ 글자 수는 공백을 제외한 기준입니다.")

st.divider()

# ==========================================
# 6. 핵심 단어 선택
# ==========================================

st.subheader("🔑 2. 소감문 핵심 단어 선택")

st.info(
    "전체 30개 중 최소 5개, 최대 20개를 선택하세요. "
    "4개 영역에서 각각 최소 1개 이상 선택해야 합니다."
)

# 기존 선택 상태 확인
all_words = [
    word
    for words in WORD_CATEGORIES.values()
    for word in words
]

selected_before = [
    word
    for word in all_words
    if st.session_state.get("word_" + word, False)
]

selected_words = []
category_counts = {}

# 4개 영역 표시
for category, words in WORD_CATEGORIES.items():

    st.markdown(f"### {category}")

    category_selected = []

    columns = st.columns(2)

    for i, word in enumerate(words):

        key = "word_" + word

        is_checked = st.session_state.get(key, False)

        # 최대 20개까지 선택 가능
        disabled = (
            len(selected_before) >= 20
            and not is_checked
        )

        with columns[i % 2]:

            checked = st.checkbox(
                word,
                key=key,
                disabled=disabled
            )

            if checked:
                selected_words.append(word)
                category_selected.append(word)

    category_counts[category] = len(category_selected)

    st.caption(
        f"이 영역에서 선택한 단어: {len(category_selected)}개"
    )

    st.divider()

# ==========================================
# 7. 선택 현황 표시
# ==========================================

st.subheader("📊 단어 선택 현황")

count = len(selected_words)

st.progress(
    min(count / 20, 1.0)
)

st.markdown(
    f"### 현재 선택: **{count}개 / 20개**"
)

if count < 5:
    st.warning(
        f"최소 5개가 필요합니다. "
        f"{5-count}개 더 선택해주세요."
    )

elif count > 20:
    st.error("최대 20개까지만 선택할 수 있습니다.")

else:
    st.success("전체 단어 개수 조건을 충족했습니다!")

# 영역별 조건 확인
for category, number in category_counts.items():

    if number == 0:
        st.warning(
            f"{category} 영역에서 최소 1개를 선택해주세요."
        )

# ==========================================
# 8. 개인 소감 입력
# ==========================================

st.subheader("✏️ 3. 나의 간단한 소감 입력")

personal_opinion = st.text_area(
    "교육을 듣고 느낀 점이나 기억에 남는 내용을 적어주세요.",
    placeholder=(
        "예: 평소 인공지능에 관심이 많았는데 "
        "이번 교육을 통해 인공지능이 사회에서 "
        "어떻게 활용되는지 알게 되었다."
    ),
    height=150
)

st.caption(
    "개인 소감은 선택 사항입니다. "
    "입력하지 않아도 소감문을 작성할 수 있습니다."
)

st.divider()

# ==========================================
# 9. 공백 제외 글자 수 계산
# ==========================================

def count_characters(text):

    return sum(
        1 for char in text
        if not char.isspace()
    )


# ==========================================
# 10. Gemini API 연결
# ==========================================

def call_gemini(prompt, api_key):

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.5-flash:generateContent"
    )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.6,
            "maxOutputTokens": 8192
        }
    }

    try:

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=120
        )

        if response.status_code != 200:

            try:
                error_data = response.json()

                error_message = error_data.get(
                    "error", {}
                ).get(
                    "message",
                    "알 수 없는 API 오류"
                )

            except ValueError:
                error_message = "API 응답을 읽을 수 없습니다."

            return None, (
                f"Gemini API 오류 "
                f"({response.status_code}): {error_message}"
            )

        result = response.json()

        candidates = result.get("candidates", [])

        if not candidates:
            return None, (
                "AI가 답변을 생성하지 못했습니다. "
                "입력 내용을 확인하고 다시 시도해주세요."
            )

        parts = candidates[0].get(
            "content", {}
        ).get(
            "parts", []
        )

        generated = "\n".join(
            part["text"]
            for part in parts
            if "text" in part
        ).strip()

        if not generated:
            return None, "AI가 빈 답변을 반환했습니다."

        return generated, None

    except requests.exceptions.Timeout:

        return None, "AI 응답 시간이 초과되었습니다."

    except requests.exceptions.ConnectionError:

        return None, "인터넷 연결을 확인해주세요."

    except requests.exceptions.RequestException:

        return None, "API 연결 중 오류가 발생했습니다."

    except (ValueError, KeyError, TypeError):

        return None, "AI 응답을 처리하는 중 오류가 발생했습니다."


# ==========================================
# 11. 소감문 작성 프롬프트
# ==========================================

def make_prompt(
    education,
    target,
    words,
    opinion
):

    return f"""
너는 고등학생의 학생부 및 수행평가 소감문 작성을
도와주는 전문적인 글쓰기 도우미이다.

다음 정보를 바탕으로 소감문을 작성하라.

[교육명]
{education}

[목표 글자 수]
공백 제외 {target}자

[반드시 반영할 단어]
{", ".join(words)}

[개인 소감]
{opinion if opinion.strip() else "사용자가 별도의 개인 소감을 입력하지 않음."}

[작성 방식]

1. 학생부 및 수행평가에 적합한 진지하고 논리적인 문체를 사용한다.
2. 고등학생이 직접 작성한 것처럼 자연스럽게 작성한다.
3. 교육 참여 동기, 활동 과정, 깨달음, 앞으로의 다짐을 포함한다.
4. 선택한 단어를 의미에 맞게 자연스럽게 모두 반영한다.
5. 어려운 단어를 억지로 나열하지 않는다.
6. 개인 소감이 있다면 그 내용을 적극적으로 활용한다.
7. 개인 소감이 없다면 교육명과 선택 단어를 중심으로
   수정 가능한 소감문 초안을 작성한다.
8. 사용자가 제공하지 않은 구체적인 활동이나 경험을
   실제 있었던 일처럼 만들어내지 않는다.
9. 교육 내용에 대한 분석과 자신의 변화가 드러나게 작성한다.
10. 서론, 본론, 결론의 흐름이 자연스럽게 이어져야 한다.
11. 같은 표현을 반복하지 않는다.
12. 제목이나 작성 안내는 넣지 말고 본문만 출력한다.
13. 공백 제외 {target}자에 최대한 가깝게 작성한다.

소감문 본문만 출력하라.
"""


# ==========================================
# 12. 글자 수 자동 조정
# ==========================================

def adjust_review(
    review,
    target,
    words,
    api_key
):

    tolerance = max(
        10,
        int(target * 0.02)
    )

    current_review = review

    for attempt in range(2):

        current_count = count_characters(
            current_review
        )

        if abs(current_count - target) <= tolerance:
            break

        if current_count < target:
            direction = (
                f"현재보다 약 {target-current_count}자 더 길게 "
                "작성해야 한다."
            )

        else:
            direction = (
                f"현재보다 약 {current_count-target}자 짧게 "
                "작성해야 한다."
            )

        prompt = f"""
다음 소감문을 수정하라.

[목표]
공백 제외 {target}자

[현재 글자 수]
공백 제외 {current_count}자

[수정 방향]
{direction}

[반드시 유지할 핵심 단어]
{", ".join(words)}

[기존 소감문]
{current_review}

[수정 조건]

1. 기존 소감문의 핵심 의미를 유지한다.
2. 진지하고 논리적인 학생부 문체를 유지한다.
3. 새로운 경험이나 사실을 만들어내지 않는다.
4. 핵심 단어를 모두 자연스럽게 유지한다.
5. 목표 글자 수에 최대한 가깝게 수정한다.
6. 불필요한 제목과 설명은 추가하지 않는다.
7. 소감문 본문만 출력한다.
"""

        revised, error = call_gemini(
            prompt,
            api_key
        )

        if error:
            # 기존 생성 결과를 유지
            break

        current_review = revised

    return current_review


# ==========================================
# 13. 소감문 생성 실행 함수
# ==========================================

def create_review():

    # API 키 확인
    try:
        api_key = str(
            st.secrets["gemini_api"]
        ).strip()

    except Exception:

        st.error(
            "Gemini API 키를 찾을 수 없습니다. "
            "Streamlit Secrets에 gemini_api를 등록해주세요."
        )

        return

    if not api_key:

        st.error("Gemini API 키가 비어 있습니다.")
        return

    prompt = make_prompt(
        education_name.strip(),
        int(target_count),
        selected_words,
        personal_opinion.strip()
    )

    # 첫 번째 소감문 생성
    with st.spinner(
        "🤖 Gemini AI가 소감문을 작성하고 있습니다..."
    ):

        review, error = call_gemini(
            prompt,
            api_key
        )

    if error:

        st.error(error)
        return

    # 글자 수 자동 조정
    with st.spinner(
        "✍️ 목표 글자 수에 맞게 소감문을 다듬고 있습니다..."
    ):

        final_review = adjust_review(
            review,
            int(target_count),
            selected_words,
            api_key
        )

    st.session_state.generated_review = final_review
    st.session_state.review_editor = final_review

    st.session_state.actual_count = count_characters(
        final_review
    )


# ==========================================
# 14. 소감문 생성 버튼
# ==========================================

st.subheader("✨ 4. 소감문 완성하기")

def validate_inputs():

    if not education_name.strip():

        st.error("교육명을 입력해주세요.")
        return False

    if len(selected_words) < 5:

        st.error("핵심 단어를 최소 5개 선택해주세요.")
        return False

    if len(selected_words) > 20:

        st.error("핵심 단어는 최대 20개까지 선택할 수 있습니다.")
        return False

    for category, number in category_counts.items():

        if number < 1:

            st.error(
                f"{category} 영역에서 "
                "최소 1개를 선택해주세요."
            )

            return False

    return True


if st.button(
    "🤖 AI 소감문 생성하기",
    type="primary",
    use_container_width=True
):

    if validate_inputs():
        create_review()


# ==========================================
# 15. 생성 결과 출력
# ==========================================

if st.session_state.generated_review:

    st.divider()

    st.subheader("🎉 완성된 소감문")

    st.success("소감문 생성이 완료되었습니다!")

    # 수정 가능한 결과
    edited_review = st.text_area(
        "📝 소감문 수정하기",
        key="review_editor",
        height=350
    )

    # 현재 글자 수 계산
    actual_count = count_characters(
        edited_review
    )

    st.metric(
        "현재 글자 수 (공백 제외)",
        f"{actual_count:,}자"
    )

    difference = actual_count - int(target_count)

    if abs(difference) <= max(
        10,
        int(target_count * 0.02)
    ):

        st.success("목표 글자 수에 가깝게 작성되었습니다!")

    elif difference > 0:

        st.info(
            f"목표보다 {difference:,}자 많습니다."
        )

    else:

        st.info(
            f"목표보다 {abs(difference):,}자 적습니다."
        )

    st.divider()

    # 복사 기능
    st.markdown("### 📋 소감문 복사하기")

    st.caption(
        "아래 소감문 영역의 복사 아이콘을 누르면 "
        "수정한 내용을 복사할 수 있습니다."
    )

    st.code(
        edited_review,
        language=None
    )

    # 다운로드
    st.download_button(
        label="📥 TXT 파일 다운로드",
        data=edited_review,
        file_name="소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.divider()

    # 다시 생성
    st.markdown("### 🔄 소감문 다시 생성하기")

    if st.button(
        "새로운 소감문 다시 생성",
        use_container_width=True
    ):

        if validate_inputs():
            create_review()
            st.rerun()

    st.caption(
        "제출 전 생성된 내용을 확인하고 "
        "실제 자신의 경험과 생각에 맞게 수정해주세요."
    )

# ==========================================
# 16. 하단 안내
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:gray;">
    📝 AI 소감문 작성소<br>
    Gemini API 기반 교육 활동 글쓰기 도우미
    </div>
    """,
    unsafe_allow_html=True
)
