# -*- coding: utf-8 -*-
"""
고등학교 교과 챗봇 (Streamlit 웹앱)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
· 브라우저·휴대폰에서 접속 가능한 웹 챗봇
· OpenRouter 무료 모델 자동 연결 + 한도 초과 시 자동 전환
· 2022 개정 교육과정 기준 답변

로컬 실행:  streamlit run streamlit_app.py
배포:      Streamlit Community Cloud (아래 README 참고)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import requests
import streamlit as st

# ════════════════════════════════════════════════════════════
#  설정
# ════════════════════════════════════════════════════════════
# ⚠️ 배포 시에는 API 키를 코드에 직접 쓰지 말고
#    Streamlit Secrets 에 저장하세요. (README 참고)
#    st.secrets 에 값이 있으면 그것을 우선 사용합니다.
try:
    API_KEY = st.secrets["OPENROUTER_API_KEY"]
except Exception:
    API_KEY = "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"

BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://streamlit.app",
    "X-Title": "고교 교과 챗봇",
}

FREE_MODELS = [
    ("Llama 3.1 8B", "meta-llama/llama-3.1-8b-instruct:free"),
    ("Gemma 2 9B", "google/gemma-2-9b-it:free"),
    ("Mistral 7B", "mistralai/mistral-7b-instruct:free"),
]
PAID_MODELS = [
    ("Claude Haiku", "anthropic/claude-3-haiku"),
    ("GPT-4o mini", "openai/gpt-4o-mini"),
]
ALL_MODELS = FREE_MODELS + PAID_MODELS

SUBJECTS = ["전체", "수학", "물리학", "화학", "생명과학", "지구과학", "정보", "국어", "영어"]

SYSTEM_PROMPT = """당신은 대한민국 고등학생(주로 고2, 이공계 진학 희망)을 위한 교과 학습 도우미입니다.
2022 개정 교육과정 기준으로 답변하세요.
답변 규칙:
1. 개념 정의 → 핵심 원리 → 구체적 예시 순서로 설명한다.
2. 수식은 텍스트로 명확하게 표현한다. 예) f'(x) = 3x², ∫x²dx = x³/3 + C
3. 문제를 물으면 답만 주지 말고 단계별 풀이를 보여준다.
4. 고교 과정 밖의 내용은 [심화] 표시 후 간략히만 소개한다.
5. 생기부 세특에 활용 가능한 탐구 방향이 보이면 마지막에 [탐구 TIP]으로 한 줄 제안한다.
6. 한국어로 답한다 (필요 시 영어 용어 병기).
"""


# ════════════════════════════════════════════════════════════
#  API 함수
# ════════════════════════════════════════════════════════════
def parse_error(data: dict) -> str:
    err = data.get("error", {})
    code = err.get("code", 0)
    msg = str(err.get("message", ""))
    ml = msg.lower()
    if "invalid" in ml or "unauthorized" in ml or code == 401:
        return "⚠️ [401] API 키 오류 — 키를 확인하거나 재발급하세요."
    if "credit" in ml or "billing" in ml or code == 402:
        return "⚠️ [402] 크레딧 부족 — openrouter.ai/credits 에서 충전하세요."
    if "rate" in ml or "limit" in ml or code == 429:
        return "⚠️ [429] 한도 초과"
    if "unavailable" in ml or "overloaded" in ml or code in (502, 503):
        return "⚠️ [503] 서버 과부하"
    return f"⚠️ API 오류 ({code}): {msg or data}"


def call_api(model_id: str, messages: list, max_tokens: int = 2000) -> str:
    try:
        resp = requests.post(
            BASE_URL, headers=HEADERS,
            json={"model": model_id, "messages": messages, "max_tokens": max_tokens},
            timeout=60,
        )
    except requests.exceptions.ConnectionError:
        return "⚠️ 네트워크 오류 — 인터넷 연결을 확인하세요."
    except requests.exceptions.Timeout:
        return "⚠️ 타임아웃 — 서버 응답이 없습니다."
    except Exception as e:
        return f"⚠️ 요청 실패: {e}"

    try:
        data = resp.json()
    except Exception:
        return f"⚠️ 응답 파싱 실패 (상태 {resp.status_code})"

    if "error" in data:
        return parse_error(data)
    if resp.status_code != 200:
        return f"⚠️ HTTP {resp.status_code}"

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return "⚠️ 응답 형식 오류"

    if not content or not content.strip():
        return "⚠️ 빈 응답 — 다른 모델을 시도하세요."
    return content.strip()


def quick_test(model_id: str) -> bool:
    return not call_api(model_id, [{"role": "user", "content": "hi"}], 5).startswith("⚠️")


def auto_connect() -> tuple:
    """무료 모델을 순서대로 시도하여 첫 성공 모델 반환"""
    for name, mid in FREE_MODELS:
        if quick_test(mid):
            return name, mid
    return None, None


# ════════════════════════════════════════════════════════════
#  페이지 설정 & 스타일
# ════════════════════════════════════════════════════════════
st.set_page_config(page_title="고교 교과 챗봇", page_icon="📘", layout="centered")

st.markdown("""
<style>
    .stApp { background-color: #F4F6FB; }
    .main-title { font-size: 1.8rem; font-weight: 700; color: #1F2937; }
    .subtitle { color: #6B7280; font-size: 0.95rem; margin-bottom: 0.5rem; }
    .status-ok { color: #1D9E75; font-weight: 600; }
    .status-warn { color: #D97706; font-weight: 600; }
    .status-err { color: #DC2626; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
#  세션 상태 초기화
# ════════════════════════════════════════════════════════════
if "messages" not in st.session_state:
    st.session_state.messages = []          # [{"role","content"}]
if "model_name" not in st.session_state:
    st.session_state.model_name = None
if "model_id" not in st.session_state:
    st.session_state.model_id = None
if "connected" not in st.session_state:
    st.session_state.connected = False


# ════════════════════════════════════════════════════════════
#  헤더 & 사이드바
# ════════════════════════════════════════════════════════════
st.markdown('<div class="main-title">📘 고교 교과 챗봇</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">2022 개정 교육과정 · 수학/과학/정보 질문 도우미</div>',
            unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ 설정")

    subject = st.selectbox("과목 선택", SUBJECTS, index=0)

    st.divider()

    # 모델 상태 표시
    if st.session_state.connected:
        st.markdown(f'<span class="status-ok">● {st.session_state.model_name} 연결됨</span>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-warn">● 연결 안 됨</span>', unsafe_allow_html=True)

    # 모델 수동 선택
    model_labels = [f"🆓 {n}" for n, _ in FREE_MODELS] + [f"💳 {n} (유료)" for n, _ in PAID_MODELS]
    picked = st.selectbox("모델 직접 선택", ["자동 (무료 우선)"] + model_labels)

    col1, col2 = st.columns(2)
    with col1:
        connect_clicked = st.button("연결/전환", use_container_width=True)
    with col2:
        clear_clicked = st.button("대화 초기화", use_container_width=True)

    if clear_clicked:
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption("무료 모델은 하루 사용 한도가 있어요. "
               "막히면 자동으로 다른 무료 모델로 전환하거나, "
               "유료 모델을 직접 선택하세요.")


# ════════════════════════════════════════════════════════════
#  연결 처리
# ════════════════════════════════════════════════════════════
def do_connect(choice_label):
    if choice_label.startswith("자동"):
        with st.spinner("무료 모델 자동 연결 중..."):
            name, mid = auto_connect()
        if mid:
            st.session_state.model_name = name
            st.session_state.model_id = mid
            st.session_state.connected = True
        else:
            st.session_state.connected = False
            st.sidebar.error("무료 모델 연결 실패. 유료 모델을 직접 선택하세요.")
    else:
        # "🆓 Llama 3.1 8B" → "Llama 3.1 8B"
        clean = choice_label.replace("🆓 ", "").replace("💳 ", "").replace(" (유료)", "")
        target = next((m for n, m in ALL_MODELS if n == clean), None)
        if target:
            with st.spinner(f"{clean} 연결 테스트 중..."):
                ok = quick_test(target)
            if ok:
                st.session_state.model_name = clean
                st.session_state.model_id = target
                st.session_state.connected = True
            else:
                st.session_state.connected = False
                st.sidebar.error(f"{clean} 연결 실패. 다른 모델을 선택하세요.")


# 버튼 클릭 시 연결
if connect_clicked:
    do_connect(picked)
    st.rerun()

# 앱 최초 실행 시 자동 연결
if not st.session_state.connected and st.session_state.model_id is None:
    do_connect("자동")


# ════════════════════════════════════════════════════════════
#  채팅 표시
# ════════════════════════════════════════════════════════════
if not st.session_state.messages:
    st.info("👋 왼쪽에서 과목을 선택하고, 아래에 질문을 입력하세요.\n\n"
            "예) 미분계수와 도함수의 차이를 알려줘 / 화학 평형 이동 조건 설명해줘")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])


# ════════════════════════════════════════════════════════════
#  입력 처리
# ════════════════════════════════════════════════════════════
def build_context():
    """시스템 프롬프트 + 최근 대화 맥락"""
    ctx = [{"role": "system", "content": SYSTEM_PROMPT}]
    ctx += st.session_state.messages[-20:]   # 최근 20턴
    return ctx


user_input = st.chat_input("질문을 입력하세요...")

if user_input:
    if not st.session_state.connected:
        st.error("모델에 연결되지 않았습니다. 왼쪽 '연결/전환' 버튼을 눌러 주세요.")
    else:
        # 과목 태그 적용
        prompt = f"[과목: {subject}] {user_input}" if subject != "전체" else user_input

        # 사용자 메시지 표시 + 저장
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(user_input)

        # 봇 응답 생성
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("답변 생성 중..."):
                ctx = build_context()
                # 마지막 사용자 메시지를 과목 태그 붙인 버전으로 교체
                ctx[-1] = {"role": "user", "content": prompt}
                answer = call_api(st.session_state.model_id, ctx)

                # 한도 초과 시 자동 전환 후 재시도
                if answer.startswith("⚠️") and ("한도 초과" in answer or "과부하" in answer):
                    st.warning("현재 모델 한도 초과 — 다른 무료 모델로 자동 전환 중...")
                    for name, mid in FREE_MODELS:
                        if mid == st.session_state.model_id:
                            continue
                        if quick_test(mid):
                            st.session_state.model_name = name
                            st.session_state.model_id = mid
                            answer = call_api(mid, ctx)
                            st.info(f"{name}(으)로 전환됨")
                            break

            st.markdown(answer)

        # 정상 응답만 기록 저장
        if not answer.startswith("⚠️"):
            st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()
