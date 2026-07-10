# 📘 고교 교과 챗봇 (Streamlit 웹앱)

브라우저·휴대폰에서 접속하는 웹 챗봇. OpenRouter 무료 모델을 자동 연결하고,
한도 초과 시 다른 무료 모델로 자동 전환합니다.

---

## 1. 로컬에서 먼저 실행해보기

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

실행하면 브라우저에 `http://localhost:8501` 이 자동으로 열립니다.

---

## 2. 웹에 무료 배포하기 (링크처럼 만들기)

`○○○.streamlit.app` 형태의 주소로 배포하는 방법입니다. **전부 무료**입니다.

### 준비물
- GitHub 계정 (github.com)
- Streamlit Community Cloud 계정 (share.streamlit.io — GitHub으로 로그인)

### 단계

**① GitHub에 코드 올리기**
1. github.com 에서 새 저장소(repository) 생성 — 이름 예) `my-study-chatbot`
2. 이 폴더의 세 파일을 저장소에 업로드
   - `streamlit_app.py`
   - `requirements.txt`
   - `README.md`

**② Streamlit Cloud에서 배포**
1. share.streamlit.io 접속 → GitHub 계정으로 로그인
2. `New app` 클릭
3. 방금 만든 저장소 선택, 메인 파일은 `streamlit_app.py` 지정
4. `Deploy` 클릭 → 잠시 후 `https://내앱이름.streamlit.app` 주소 생성 완료!

이 주소를 휴대폰·친구에게 공유하면 누구나 접속해서 사용할 수 있습니다.

---

## 3. ⚠️ API 키 보안 (매우 중요)

지금은 코드 안에 API 키가 들어있습니다. **GitHub에 그대로 올리면 키가 공개**되어
타인이 무단으로 크레딧을 소모할 수 있습니다. 배포 전에 반드시 아래처럼 하세요.

### Streamlit Secrets 사용법
1. Streamlit Cloud 앱 화면 → 우측 하단 `⋮` → `Settings` → `Secrets`
2. 아래 내용 입력 후 저장:
   ```
   OPENROUTER_API_KEY = "여기에_본인_키_붙여넣기"
   ```
3. `streamlit_app.py` 코드는 이미 `st.secrets` 를 먼저 확인하도록 되어 있어
   Secrets에 값이 있으면 그것을 자동으로 사용합니다.
4. GitHub에 올릴 `streamlit_app.py` 에서는 아래 줄의 실제 키를 지우고
   빈 문자열 `""` 로 바꾸세요:
   ```python
   API_KEY = ""   # ← Secrets에서 불러오므로 비워둠
   ```

> 💡 지금 대화창에 노출된 키는 openrouter.ai/settings/keys 에서
>    삭제 후 새로 발급받는 것을 권장합니다.

---

## 4. 세특(생기부) 활용 포인트

이 프로젝트는 **정보 세특** 소재로 활용도가 높습니다.

- **탐구 주제**: 생성형 AI API를 활용한 교과 학습 웹 서비스 개발
- **탐구 질문**: 무료 API의 사용 한도 제약을 어떻게 안정적으로 극복할까?
- **탐구 방법**: 여러 무료 모델을 후보로 두고, 한도 초과 감지 시 자동 전환하는
  폴백(fallback) 로직 설계 / Streamlit 세션 상태로 대화 맥락 관리
- **결과 해석**: 단일 모델 대비 서비스 가용성(uptime) 향상, 사용자 대기 실패율 감소
- **생기부 기록 포인트**: "API 오류 응답 구조를 분석해 상태코드·본문을 분리 처리하고,
  무료 모델 3종의 폴백 체인을 구현하여 서비스 안정성을 확보함.
  클라우드 배포와 Secrets를 통한 API 키 보안 관리까지 수행함."
