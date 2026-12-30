extends Control

const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
var host
var serial = 0
var active_tab = 0
var panels: Array[Panel] = []
var tabs: Array[Button] = []
var version: Label
var status: Label
var footer: Label
var account: Label
var ai: Label
var progress: ProgressBar
var check: Button
var install: Button
var back: Button
var anim: CheckButton
var sound: CheckButton
var gender: OptionButton
var startup: OptionButton
var levels: Dictionary = {}
var ai_enabled: CheckButton
var local_enabled: CheckButton
var consent: CheckButton
var model: OptionButton
var save_prefs: Button
var save_ai: Button
var confirm: ConfirmationDialog
var locking = false
var pending_age = 0.0
var last_state: Dictionary = {}

func initialize(owner) -> void:
	host = owner
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	host.text_label(self,Rect2(28,20,760,46),"설정 · OMNI 관리",32,INK,host.heading_font)
	back = button(self,Rect2(932,28,160,38),"돌아가기 · Esc",func():host.close_settings())
	for i in range(4):
		var label = ["업데이트","게임 환경","AI 연결","OMNI 계정"][i]
		tabs.append(button(self,Rect2(28+i*268,90,260,44),label,func():select(i)))
		panels.append(host.block(self,Rect2(28,150,1064,496)))
	var p = panels[0]
	host.text_label(p,Rect2(26,18,1012,38),"게임 업데이트",25,GOLD,host.heading_font)
	version = host.text_label(p,Rect2(26,80,1012,52),"",24,INK,host.strong_font)
	status = host.text_label(p,Rect2(26,144,1012,36),"",18,GOLD,host.strong_font)
	progress = ProgressBar.new()
	progress.max_value = 100
	progress.show_percentage = true
	progress.add_theme_stylebox_override("fill",host.style(GOLD,GOLD,4))
	host.place(progress,p,Rect2(26,202,1012,24))
	check = button(p,Rect2(26,267,240,48),"새 버전 확인",func():send("check_update"),true)
	install = button(p,Rect2(282,267,240,48),"다운로드 및 설치",func():confirm.popup_centered(),true)
	button(p,Rect2(538,267,240,48),"릴리스 / 변경 기록",func():send("releases"))
	host.text_label(p,Rect2(26,349,1012,45),"기존 데이터와 AI 연결은 유지됩니다. 다운로드 후 파일 크기와 SHA-256을 검증합니다.",16,MUTED)
	host.text_label(p,Rect2(26,404,1012,38),"정상 설치 시 자동 재시작 · 설치 실패 시 기존 EXE 복구 시도",16,MUTED)
	confirm = ConfirmationDialog.new()
	confirm.title = "새 버전 설치"
	confirm.dialog_text = "최신 EXE를 다운로드하고 검증 후 재시작할까요?\n다른 작업을 완료한 상태에서 설치해 주세요."
	confirm.ok_button_text = "설치하고 재시작"
	confirm.cancel_button_text = "취소"
	add_child(confirm)
	confirm.confirmed.connect(func():send("install_update",{"confirmed":true}))
	p = panels[1]
	anim = toggle(p,Rect2(26,20,470,40),"서재 애니메이션 사용")
	sound = toggle(p,Rect2(535,20,470,40),"게임 사운드 사용")
	host.text_label(p,Rect2(26,72,470,25),"캐릭터 외형",16,MUTED)
	gender = choice(p,Rect2(26,101,470,40),["남성","여성"])
	host.text_label(p,Rect2(535,72,470,25),"기본 실행 화면",16,MUTED)
	startup = choice(p,Rect2(535,101,470,40),["Godot 게임 화면","기존 안정판"])
	for i in range(3):
		var key = ["music","ambience","effects"][i]
		host.text_label(p,Rect2(26,168+i*60,230,34),["배경 음악","환경음","효과음"][i],16,INK)
		var slider = HSlider.new()
		slider.max_value = 100
		slider.step = 1
		host.place(slider,p,Rect2(280,168+i*60,570,34))
		var val = host.text_label(p,Rect2(865,168+i*60,120,34),"",15,GOLD)
		slider.value_changed.connect(func(v):val.text=str(int(v))+"%")
		levels[key] = slider
	save_prefs = button(p,Rect2(840,425,198,45),"환경 저장",store_prefs,true)
	p = panels[2]
	ai = host.text_label(p,Rect2(26,14,1012,39),"",21,GOLD,host.strong_font)
	button(p,Rect2(26,63,240,42),"ChatGPT 연결 관리",func():send("ai_dialog"))
	button(p,Rect2(280,63,240,42),"구독 사용량 관리",func():send("ai_usage"))
	ai_enabled = toggle(p,Rect2(26,122,1012,38),"구독으로 매일 콘텐츠 생성")
	consent = toggle(p,Rect2(26,166,1012,38),"추가 크레딧 사용을 껐음을 확인합니다 (새로 저장할 때 필요)")
	local_enabled = toggle(p,Rect2(26,218,500,38),"무료 로컬 AI로 자동 전환")
	model = choice(p,Rect2(26,268,485,42),[])
	button(p,Rect2(535,268,240,42),"Ollama 설치 안내",func():send("ollama"))
	button(p,Rect2(26,344,240,42),"오늘의 콘텐츠 확인",func():send("generate_daily"))
	save_ai = button(p,Rect2(840,425,198,45),"AI 설정 저장",store_ai,true)
	host.text_label(p,Rect2(26,398,786,67),"OMNI가 추가 크레딧을 직접 확인할 수 없습니다.\n구독 사용량과 무료 대체 모델은 기존 방식으로 관리합니다.",15,MUTED)
	p = panels[3]
	account = host.text_label(p,Rect2(26,20,1012,46),"",22,GOLD,host.strong_font)
	host.text_label(p,Rect2(26,85,1012,34),"계정 전환·비밀번호·동기화는 검증된 기존 인증 절차를 이용합니다.",17,INK)
	button(p,Rect2(26,145,300,48),"로그인 / 회원가입",func():send("account_dialog"),true)
	button(p,Rect2(342,145,300,48),"동기화 확인",func():send("sync_dialog"))
	button(p,Rect2(26,210,300,48),"계정 복구 / 상세 관리",func():send("recovery_ui"))
	button(p,Rect2(342,210,300,48),"Windows 시간 설정",func():send("time_settings"))
	host.text_label(p,Rect2(26,312,1012,68),"인증 정보는 Godot 임시 파일로 전달하지 않습니다.\n기존 창에서 보호된 로그인 및 데이터 전환 절차를 완료할 수 있습니다.",16,MUTED)
	button(p,Rect2(840,425,198,45),"기존 상세 설정",func():host.send_page("settings"))
	footer = host.text_label(self,Rect2(28,665,1064,32),"",15,GOLD,host.strong_font)
	hide()

func button(parent: Control, rect: Rect2, title: String, callback: Callable, accent=false) -> Button:
	return host.journal_view.button(parent,rect,title,callback,accent)

func toggle(parent: Control, rect: Rect2, title: String) -> CheckButton:
	var c = CheckButton.new()
	c.text = title
	c.add_theme_font_override("font",host.native_font)
	c.add_theme_font_size_override("font_size",16)
	c.add_theme_color_override("font_color",INK)
	host.place(c,parent,rect)
	return c

func choice(parent: Control, rect: Rect2, values: Array) -> OptionButton:
	var c = OptionButton.new()
	c.add_theme_font_override("font",host.native_font)
	c.add_theme_font_size_override("font_size",17)
	c.add_theme_stylebox_override("normal",host.style(Color("#192737"),Color("#39495b")))
	for v in values:c.add_item(v)
	host.place(c,parent,rect)
	return c

func select(i: int) -> void:
	if locking:return
	active_tab = i
	for k in range(panels.size()):
		panels[k].visible = i==k
		tabs[k].add_theme_stylebox_override("normal",host.style(Color("#35485d") if i==k else Color("#253549"),GOLD if i==k else Color("#39495b"),8))

func enter() -> void:
	var s: Dictionary = host.state.get("system",{})
	anim.button_pressed = bool(s.get("animation",true))
	sound.button_pressed = bool(s.get("sound",false))
	gender.select(1 if s.get("gender","male")=="female" else 0)
	startup.select(1 if s.get("startup","godot")=="legacy" else 0)
	for k in levels:levels[k].value = int(s.get("levels",{}).get(k,50))
	ai_enabled.button_pressed = bool(s.get("plan_enabled",false))
	local_enabled.button_pressed = bool(s.get("local_enabled",false))
	consent.button_pressed = false
	model.clear()
	for m in s.get("local_models",[]):model.add_item(String(m))
	for i in range(model.item_count):
		if model.get_item_text(i)==s.get("local_model",""):model.select(i)
	locking = false
	select(0)
	show()
	sync(s)

func sync(s: Dictionary) -> void:
	if not visible:return
	last_state = s
	var busy = bool(s.get("update_busy",false))
	version.text = "현재 v"+String(s.get("version",""))+("   →   "+String(s.tag) if not String(s.get("tag","")).is_empty() else "")
	status.text = String(s.get("update_status",""))
	footer.text = status.text if active_tab!=0 else ""
	progress.value = int(s.get("progress",0))
	progress.visible = busy and progress.value>0
	ai.text = String(s.get("ai",""))+("  ·  한도 도달" if s.get("plan_paused",false) else "")
	account.text = String(s.get("account",""))
	locking = busy
	back.disabled = busy
	check.disabled = busy
	install.disabled = busy or String(s.get("tag","")).is_empty() or bool(s.get("busy",false))
	save_ai.disabled = busy or bool(s.get("busy",false))
	save_prefs.disabled = busy or bool(s.get("busy",false))
	for b in tabs:b.disabled = busy

func send(cmd: String, values: Dictionary = {}) -> void:
	if locking:return
	serial += 1
	if host.write_message("system_request",{"protocol":1,"nonce":host.state.get("nonce",""),"serial":serial,"command":cmd,"values":values}):
		if cmd in ["check_update","install_update"]:
			locking = true
			check.disabled = true
			install.disabled = true
			back.disabled = true
			status.text = "요청 전송 중…"

func store_prefs() -> void:
	var v = {}
	for k in levels:v[k] = int(levels[k].value)
	send("prefs",{"animation":anim.button_pressed,"sound":sound.button_pressed,"gender":"female" if gender.selected==1 else "male","startup":"legacy" if startup.selected==1 else "godot","levels":v})

func store_ai() -> void:
	if model.selected<0:return
	send("ai_prefs",{"plan_enabled":ai_enabled.button_pressed,"local_enabled":local_enabled.button_pressed,"local_model":model.get_item_text(model.selected),"consent":consent.button_pressed})
