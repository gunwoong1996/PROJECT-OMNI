# 🌌 PROJECT : OMNI
AI와 함께하는 제2의 인생

> 작은 방에서 시작하는 무한한 세계. 매일 지식을 탐험하고, 현실의 소장품을 발견하고, 자신의 생각을 기록하는 개인용 성장 RPG.

---

## 🚀 바로 실행하기

### Windows EXE로 실행
[GitHub Actions — Windows EXE](https://github.com/gunwoong1996/PROJECT-OMNI/actions/workflows/windows.yml)에서 성공한 최신 실행의 **Artifacts → PROJECT-OMNI-Windows**를 다운로드합니다. ZIP을 풀고 `PROJECT-OMNI.exe`를 더블클릭합니다. Actions 다운로드에는 GitHub 로그인이 필요할 수 있습니다.

### 내 PC에서 실행 / 직접 EXE 만들기
Python 3.12(Windows, Tcl/Tk 포함)를 설치한 후 저장소를 내려받습니다.

```bash
python -m pip install -r requirements.txt
python app.py
```

EXE가 필요하면 Windows에서 `build_windows.bat`를 더블클릭합니다. 성공하면 `dist/PROJECT-OMNI.exe`가 생성됩니다.

### 처음 실행 (추가 API 요금 방지)
1. 설정에서 **Continue with ChatGPT**를 눌러 브라우저에서 기존 ChatGPT 계정을 연결합니다.
2. [ChatGPT 사용량 관리](https://chatgpt.com/settings/usage)에서 앱의 추가 크레딧 사용을 끄고, OMNI의 확인란을 선택하여 저장합니다. OMNI에서 이 설정의 상태를 직접 검증할 수 없으므로 반드시 확인하세요.
3. 무료 자동 대체를 원하면 [Ollama](https://ollama.com/download/windows)를 설치/실행하고 터미널에서 `ollama pull qwen2.5:3b`를 실행합니다. OMNI 설정에서 무료 로컬 AI 전환을 선택하고 저장합니다.
4. 구독 한도 도달 또는 구독 해지/연결 실패 시 로컬 AI를 사용할 수 있습니다. 로컬 모델 설치가 필요하며 PC 사양에 따라 느릴 수 있습니다.
5. 로컬 AI 없이도 **ChatGPT 수동 가져오기**에서 프롬프트를 복사해 웹 ChatGPT에 입력하고 JSON 응답을 붙여넣을 수 있습니다. 외부 앱에 대한 ChatGPT 무료 모델 자동 전환은 공식 지원되지 않습니다.

v.3은 일반 유료 API 키를 사용하지 않습니다. ChatGPT 계정 및 사용량 관리는 공식 서비스에서 수행합니다.

---

## 🧭 현재 구현 기능

<details open>
<summary><b>🌙 v.3 — 나의 서재와 지식 우주</b></summary>

- 아침·낮·저녁·밤으로 바뀌는 오리지널 픽셀 서재와 전체 UI 팔레트
- 실시간 날짜·요일·시분초 및 경험치/일일 학습 진행 상태 고정 표시
- 클릭 가능한 가구, 카드형 학습·백과사전, 별자리 형태의 8개 지식 행성
- 로그인 단계별 오류 진단 및 오류 문구 복사, Windows 인증 모듈 번들링 강화

</details>

<details open>
<summary><b>🪴 v.2 — 구독 연동 및 무료 모드</b></summary>

- 공식 Sign in with ChatGPT 인증, 구독 사용 권한 승인 및 계정 상태 표시
- 구독 사용 한도 도달 시 호출 일시 중지, 로컬 Ollama 자동 전환
- 무료 로컬 AI만 사용하거나 ChatGPT 웹 응답을 수동으로 가져오기
- 기존 유료 API Key 호출 제거 (기존 게임 DB 유지)
- 구독 중단 시에도 기록, 경험치, 시계, 기존 콘텐츠 그대로 유지

</details>

<details open>
<summary><b>🌱 v.1 — 작은 방에서 시작</b></summary>

- 실시간 한국 표준시(KST): 연월일·요일·시분초, 아침/낮/저녁/밤
- 시간대에 따른 픽셀 스타일 방 배경 변화, 클릭 가능한 가구
- AI로 하루 3개 분야별 랜덤 지식과 추가 학습 생성
- 자정 기준 랜덤 소장품 1개, 미수령 우편함, 수령 후 도감
- 학습 백과사전 및 카테고리별 지식 우주
- 메모 작성 및 열람
- Lv.1 시작, 지식/선물 10 EXP, 메모 5 EXP, 100 EXP마다 레벨업
- SQLite 로컬 저장, 중복 제목 및 날짜당 중복 지급 방지
- API 요청 백그라운드 처리, 오류 안내 및 재시도

</details>

<details>
<summary><b>⏳ 다음 업데이트 예정</b></summary>

- 캐릭터 애니메이션 및 성장에 따른 공간 변화
- 소장품 실제 사진 및 출처 자동 검증
- 세부 지식 노드 연결, 검색, 복습 퀘스트
- 데이터 백업/복원 UI 및 정식 배포

</details>

---

## 🧩 사용 기술
- Python 3.12 / Tkinter / Pillow (픽셀 아트)
- SQLite / Sign in with ChatGPT OAuth (PKCE, OIDC) / Ollama 로컬 API
- Windows Credential Manager (keyring)
- PyInstaller / GitHub Actions

## 🔐 로그인 및 보안
- 구독 기반 요청에는 OAuth 토큰을 사용하며, 일반 유료 API 키를 읽거나 호출하지 않습니다.
- 추가 크레딧을 사용하지 않으려면 ChatGPT에서 앱 크레딧 사용을 꺼야 합니다. OMNI는 그 설정을 읽거나 변경할 수 없습니다. 설정의 확인란이 꺼져 있으면 구독 호출을 하지 않습니다.
- 구독 한도 도달 시 구독 요청을 중단합니다. 사용량 설정에서 직접 확인 후 재개할 수 있습니다.
- Windows 자격 증명 관리자에 OAuth 토큰을 보관합니다. 계정 연결은 개인용 단일 등록을 기본으로 합니다.
- AI 요청에는 최근 지식/소장품 제목과 분야만 포함되고, 개인 메모는 전송되지 않습니다.
- 로컬 모델 요청은 127.0.0.1만 사용하며 클라우드 모델은 지원하지 않습니다.

[공식 Sign in with ChatGPT 문서](https://developers.openai.com/siwc/token-sharing-open-source) · [Ollama 문서](https://docs.ollama.com/)

## 🕰️ 날짜 및 지급 규칙
- KST 자정에 날짜가 바뀌면 당일 지식/선물을 준비합니다. 앱이 종료되어 있거나 오프라인이면 다음 실행/재시도 시 반영합니다.
- 미접속 날짜의 선물은 날짜별로 생성 대기 상태로 누적됩니다. 과거 선물은 개별 열기 시 생성합니다. 과거 미학습 날짜의 기본 지식은 자동 생성하지 않습니다.
- 정확히 같은 제목은 정규화한 뒤 SQLite에서 중복을 차단합니다. 뜻이 같은 다른 제목까지 완벽하게 막지는 못합니다.
- AI가 제공한 설명과 참고 자료는 자동 검증하지 않으므로 오류 가능성이 있습니다. 선물은 가상의 디지털 기록이며 실제 물품 배송이 아닙니다.
- 게임 데이터: Windows `%APPDATA%\PROJECT-OMNI\omni.sqlite3`. 앱을 종료한 후 이 파일을 복사하면 진행 데이터 백업이 가능합니다.

## 🧪 테스트
```bash
python -m unittest discover -s tests -v
```
가상 API 응답으로 데이터 처리, 구독 한도 중단 및 무료 전환, 인증 단계별 오류를 검사합니다. Linux에서 8개 메뉴의 GUI 실행을 확인했습니다. 실제 ChatGPT 인증 및 구독 사용, Ollama 생성, Windows GUI/EXE 동작은 별도 확인이 필요합니다.

---

## 📅 날짜별 업데이트 기록

<details open>
<summary><b>📅 2026.12.27</b> — v.1 → v.3</summary>

<details open>
<summary><b>🌙 v.3 — 포근한 서재 · 지식 우주 · 로그인 진단</b></summary>

#### ✨ 신규
- **🏠 서재**: 오리지널 픽셀 아트 4종, 가구 클릭으로 메뉴 진입.
- **🌌 지식 우주**: 학습 분야별 행성과 배경 별, 발견 지식 수 표시.
- **🕰️ 현실 시간**: 시간대별 전체 화면 팔레트, 날짜·시분초 상시 표시.

#### 🔧 개선
- **UI 개편**: 사이드바, 카드형 학습/백과사전, 경험치와 진행 상태 대시보드.
- **인증 진단**: 브라우저 콜백, 앱 등록, 토큰 교환, ID 토큰 검증의 오류를 구분하고 설정에서 복사 가능.
- **Windows 빌드**: PyJWT, cryptography, 이미지 리소스 포함 강화.

#### 🧪 검증
- 자동 테스트 및 Linux GUI 8개 메뉴 실행 확인. 실제 계정 로그인과 Windows EXE는 미검증.

</details>

<details open>
<summary><b>✨ v.2 — ChatGPT 구독 연동 · 무료 AI 전환</b></summary>

#### ✨ 신규
- **🔑 ChatGPT 계정 연동**: 공식 OAuth 로그인 및 구독 사용 권한 확인.
- **🆓 무료 로컬 AI 전환**: 구독 한도 도달 또는 구독 이용 불가 시 Ollama 사용 (설치 및 설정 필요).
- **📥 수동 가져오기**: ChatGPT 웹에서 생성한 JSON 콘텐츠를 OMNI에 등록.
- **💾 게임 데이터 유지**: 구독 중단 후에도 지식, 소장품, 메모, 레벨 및 경험치 보존.

#### 🔧 개선
- **유료 API 키 호출 제거**: 기존 API 키 기반 요청 경로 삭제.
- **사용량 보호**: 구독 한도 도달 시 구독 호출 일시 중단 및 수동 재개. 추가 크레딧은 ChatGPT 설정에서 직접 비활성화 필요.
- **응답 검증 및 오류 처리**: 무료 로컬 AI 전환과 수동 가져오기 검사 추가.

#### 🧪 검증
- 자동 테스트 15개 통과 (가상 응답 기준).
- 실제 계정 인증, Ollama 생성 및 Windows EXE 실행은 별도 확인 필요.

</details>

<details>
<summary><b>🌱 v.1 — PROJECT : OMNI 초기 구현</b></summary>

#### ✨ 신규
- **🏠 나의 방**: 따뜻한 픽셀 스타일, 시간대별 창문과 방 색상 변화
- **🕰️ 현실 시간**: KST 시계 및 날짜별 자정 전환, 미수령 선물 보존
- **🧠 AI 학습**: 랜덤 지식 3개 및 추가 학습, OpenAI API 연동
- **🎁 소장품**: 미스터리 선물, 우편함, 디지털 도감
- **🌌 지식 우주**: 8개 분야의 행성과 지식 개수
- **📝 생각 기록**: 사용자 메모 및 로컬 저장
- **📈 성장**: 레벨과 경험치
- **📦 빌드**: Windows EXE 빌드 스크립트 및 Actions 워크플로

#### 🔧 개선
- 개인정보/키를 소스와 분리, DB 중복 방지 및 API 오류 처리


</details>

</details>

---

<p align="center">PROJECT : OMNI · Learn · Discover · Collect · Grow</p>

