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

### 처음 실행
1. 설정에서 [OpenAI API Key](https://platform.openai.com/api-keys)를 입력합니다.
2. 기본 모델은 `gpt-5-mini`이며 계정에 맞게 변경할 수 있습니다.
3. 저장 후 오늘의 AI 콘텐츠가 자동으로 준비됩니다. API 결제와 ChatGPT 구독은 별도입니다.

---

## 🧭 현재 구현 기능

<details open>
<summary><b>🌱 v.1 — 작은 방에서 시작</b></summary>

- 실시간 한국 표준시(KST): 연월일·요일·시분초, 아침/낮/저녁/밤
- 시간대에 따른 픽셀 스타일 방 배경 변화, 클릭 가능한 가구
- OpenAI Responses API로 하루 3개 분야별 랜덤 지식과 추가 학습 생성
- 자정 기준 랜덤 소장품 1개, 미수령 우편함, 수령 후 도감
- 학습 백과사전 및 카테고리별 지식 우주
- 메모 작성 및 열람
- Lv.1 시작, 지식/선물 10 EXP, 메모 5 EXP, 100 EXP마다 레벨업
- SQLite 로컬 저장, 중복 제목 및 날짜당 중복 지급 방지
- API 요청 백그라운드 처리, 오류 안내 및 재시도

</details>

<details>
<summary><b>⏳ 다음 업데이트 예정</b></summary>

- 방과 캐릭터의 정교한 픽셀 아트, 성장에 따른 공간 변화
- 소장품 실제 사진 및 출처 자동 검증
- 세부 지식 노드 연결, 검색, 복습 퀘스트
- 데이터 백업/복원 UI 및 정식 배포

</details>

---

## 🧩 사용 기술
- Python 3.12 / Tkinter (외부 UI 프레임워크 없이 Windows 실행)
- SQLite / OpenAI Responses API (HTTPS + Structured Outputs)
- Windows Credential Manager (keyring)
- PyInstaller / GitHub Actions

## 🔐 API Key 발급 및 보안
1. [OpenAI 플랫폼](https://platform.openai.com/api-keys)에서 키를 발급하고 결제/사용 한도를 설정합니다.
2. OMNI의 설정에 키를 입력합니다. Windows 자격 증명 관리자에 저장하며, 실패하면 세션에서만 사용합니다. 환경변수 `OPENAI_API_KEY`도 지원합니다.
3. API 키, 개인 기록, DB는 공개 GitHub로 전송하지 않습니다. AI 생성 시에는 중복 방지를 위한 최근 지식/소장품 제목과 분야만 전송하며 개인 메모는 전송하지 않습니다.
4. 생성된 콘텐츠 재열람은 무료입니다. 새 콘텐츠 생성은 API 요금이 발생할 수 있습니다.

[OpenAI 공식 API 문서](https://developers.openai.com/api/docs/quickstart)

## 🕰️ 날짜 및 지급 규칙
- KST 자정에 날짜가 바뀌면 당일 지식/선물을 준비합니다. 앱이 종료되어 있거나 오프라인이면 다음 실행/재시도 시 반영합니다.
- 미접속 날짜의 선물은 날짜별로 생성 대기 상태로 누적됩니다. 과거 선물은 개별 열기 시 생성합니다(비용 발생). 과거 미학습 날짜의 기본 지식은 자동 생성하지 않습니다.
- 정확히 같은 제목은 정규화한 뒤 SQLite에서 중복을 차단합니다. 뜻이 같은 다른 제목까지 완벽하게 막지는 못합니다.
- AI가 제공한 설명과 참고 자료는 자동 검증하지 않으므로 오류 가능성이 있습니다. 선물은 가상의 디지털 기록이며 실제 물품 배송이 아닙니다.
- 게임 데이터: Windows `%APPDATA%\PROJECT-OMNI\omni.sqlite3`. 앱을 종료한 후 이 파일을 복사하면 진행 데이터 백업이 가능합니다.

## 🧪 테스트
```bash
python -m unittest discover -s tests -v
```
실제 키 없이 가상 API 응답으로 데이터 처리 로직을 검사합니다. 실제 AI 응답 품질과 Windows GUI 동작은 별도 확인이 필요합니다.

---

## 📅 날짜별 업데이트 기록

<details open>
<summary><b>📅 2026.12.27 — v.1</b></summary>

<details open>
<summary><b>✨ v.1 — PROJECT : OMNI 초기 구현</b></summary>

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
