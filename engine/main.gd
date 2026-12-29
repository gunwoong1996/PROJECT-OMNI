extends Control

const PROTOCOL = 1
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const PANEL = Color("#172232")
const EDGE = Color("#39495b")
const BG = Color("#0e1520")
const HOTSPOTS = [
	[0.36, 0.67, "책상 · 오늘의 지식", "learn"],
	[0.76, 0.42, "망원경 · 지식 우주", "map"],
	[0.16, 0.37, "책장 · 백과사전", "library"],
	[0.88, 0.66, "진열장 · 소장품", "collection"],
	[0.79, 0.83, "선물 · 우편함", "gift"],
]
var folder = ""
var smoke = false
var capture_path = ""
var state: Dictionary = {}
var elapsed = 0.0
var last_revision = -1
var pulse_time = 0.0
var room: TextureRect
var markers: Array[Button] = []
var controls: Array[Button] = []
var quest_rows: Array[Label] = []
var quest_buttons: Array[Button] = []
var title_label: Label
var world_label: Label
var name_label: Label
var rank_label: Label
var level_label: Label
var xp_label: Label
var xp_bar: ProgressBar
var count_label: Label
var connection_label: Label
var native_font = SystemFont.new()
var pending = false

func _ready() -> void:
	var args = OS.get_cmdline_user_args()
	var idx = args.find("--bridge-dir")
	if idx >= 0 and idx + 1 < args.size():
		folder = args[idx + 1]
	smoke = args.has("--smoke")
	var capture_idx = args.find("--capture")
	if capture_idx >= 0 and capture_idx + 1 < args.size():
		capture_path = args[capture_idx + 1]
	native_font.font_names = PackedStringArray(["Malgun Gothic", "Noto Sans CJK KR", "Noto Sans KR", "Arial"])
	native_font.allow_system_fallback = true
	build_ui()
	if not read_state():
		connection_label.text = "OMNI 기본 앱에서 실행해 주세요."
		if smoke:
			get_tree().quit(2)
		return
	if not capture_path.is_empty():
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im = get_viewport().get_texture().get_image()
		get_tree().quit(0 if im != null and im.save_png(capture_path) == OK else 5)
		return
	if smoke:
		# Exercise the actual presentation and native action signal.
		if room.texture == null or state.get("level", 0) < 1 or quest_rows.size() != 4 or ".0" in world_label.text or ".0" in count_label.text or ".0" in xp_label.text or ".0" in rank_label.text:
			get_tree().quit(3)
			return
		await get_tree().process_frame
		for b in controls:
			if not Rect2(0,0,1120,720).encloses(b.get_global_rect()):
				get_tree().quit(6)
				return
		markers[0].pressed.emit()
		get_tree().quit(0 if pending else 4)

func style(fill: Color, border: Color = EDGE, radius: int = 6) -> StyleBoxFlat:
	var s = StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(1)
	s.set_corner_radius_all(radius)
	s.content_margin_left = 10
	s.content_margin_right = 10
	return s

func place(node: Control, parent: Control, rect: Rect2) -> void:
	parent.add_child(node)
	node.set_position(rect.position)
	node.set_size(rect.size)

func block(parent: Control, rect: Rect2, fill: Color = PANEL) -> Panel:
	var p = Panel.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", style(fill))
	place(p, parent, rect)
	return p

func text_label(parent: Control, rect: Rect2, value: String, size_px: int, color: Color = INK) -> Label:
	var lab = Label.new()
	lab.text = value
	lab.add_theme_font_override("font", native_font)
	lab.add_theme_font_size_override("font_size", size_px)
	lab.add_theme_color_override("font_color", color)
	lab.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	lab.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(lab, parent, rect)
	return lab

func action(parent: Control, rect: Rect2, title: String, page: String, accent = false) -> Button:
	var b = Button.new()
	b.text = title
	b.add_theme_font_override("font", native_font)
	b.add_theme_font_size_override("font_size", 15)
	b.add_theme_color_override("font_color", BG if accent else INK)
	b.add_theme_color_override("font_hover_color", BG)
	b.add_theme_color_override("font_pressed_color", BG)
	b.add_theme_color_override("font_focus_color", BG if accent else INK)
	b.add_theme_color_override("font_disabled_color", MUTED)
	b.add_theme_stylebox_override("normal", style(GOLD if accent else Color("#253549"), GOLD if accent else EDGE))
	b.add_theme_stylebox_override("hover", style(Color("#f0d4a2"), GOLD))
	b.add_theme_stylebox_override("pressed", style(Color("#c9a461"), GOLD))
	b.add_theme_stylebox_override("disabled", style(Color("#202a38")))
	var focus = style(Color(0,0,0,0), GOLD, 6)
	focus.set_border_width_all(2)
	b.add_theme_stylebox_override("focus", focus)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.disabled = true
	b.pressed.connect(func(): request_page(page))
	place(b, parent, rect)
	controls.append(b)
	return b

func build_ui() -> void:
	var bg = ColorRect.new()
	bg.color = BG
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(bg, self, Rect2(0,0,1120,720))
	text_label(self, Rect2(28,16,730,27), "✦  PROJECT : OMNI", 19, GOLD)
	title_label = text_label(self, Rect2(28,46,520,42), "나의 작은 서재", 31)
	world_label = text_label(self, Rect2(565,48,527,32), "새로운 엔진 연결 중…", 17, MUTED)
	world_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	block(self, Rect2(26,96,756,506), Color("#0a1019"))
	room = TextureRect.new()
	room.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	room.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	room.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(room, self, Rect2(29,99,750,500))
	for info in HOTSPOTS:
		var center = Vector2(29 + float(info[0])*750, 99 + float(info[1])*500)
		var marker = action(self, Rect2(center - Vector2(18,18), Vector2(36,36)), "✦", info[3])
		marker.tooltip_text = info[2]
		marker.add_theme_stylebox_override("normal", style(Color("#142435"), GOLD, 18))
		marker.add_theme_font_size_override("font_size", 18)
		markers.append(marker)
	var hud = block(self, Rect2(794,96,298,506))
	text_label(hud, Rect2(16,11,266,25), "나의 탐구자", 16, MUTED)
	name_label = text_label(hud, Rect2(16,38,266,37), "연결 대기", 25)
	level_label = text_label(hud, Rect2(16,80,266,47), "Lv. —", 35, GOLD)
	rank_label = text_label(hud, Rect2(16,129,266,27), "성장 점수 —", 17, MUTED)
	xp_label = text_label(hud, Rect2(16,168,266,24), "EXP —", 14, MUTED)
	xp_bar = ProgressBar.new()
	xp_bar.max_value = 100
	xp_bar.show_percentage = false
	xp_bar.add_theme_stylebox_override("background", style(Color("#29394a"), EDGE, 4))
	xp_bar.add_theme_stylebox_override("fill", style(GOLD, GOLD, 4))
	place(xp_bar, hud, Rect2(16,195,266,14))
	text_label(hud, Rect2(16,228,266,30), "오늘의 퀘스트", 21, GOLD)
	for i in range(4):
		var b = action(hud, Rect2(16,270+i*41,266,37), "", ["learn","gift","growth:mission","growth:idea"][i])
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		quest_buttons.append(b)
		# Use the button itself for keyboard navigation; labels show status.
		var lab = text_label(b, Rect2(10,0,246,37), "—", 14)
		quest_rows.append(lab)
	count_label = text_label(hud, Rect2(16,444,266,28), "학습 —  ·  소장 —  ·  기록 —", 13, MUTED)
	connection_label = text_label(hud, Rect2(16,475,266,22), "연결 대기 중", 12, MUTED)
	var labels = [["오늘의 지식","learn"],["별빛 마을","world_map"],["인생 결산","life_report"],["인생 박물관","life_museum"],["기존 OMNI로","home"]]
	for i in range(labels.size()):
		action(self, Rect2(28+i*214,620,206,46), labels[i][0], labels[i][1], i == 0)
	text_label(self, Rect2(28,681,938,23), "Godot 엔진 베타  ·  기존 기록과 연동  ·  메뉴 선택 시 기존 OMNI 화면에서 이어서 진행", 13, MUTED)
	var license_button = Button.new()
	license_button.text = "라이선스"
	license_button.add_theme_font_override("font", native_font)
	license_button.add_theme_font_size_override("font_size", 13)
	license_button.pressed.connect(show_license)
	place(license_button, self, Rect2(983,675,109,30))

func read_state() -> bool:
	if folder.is_empty():
		return false
	var file = FileAccess.open(folder.path_join("state.json"), FileAccess.READ)
	if file == null or file.get_length() > 32768:
		return false
	var data = JSON.parse_string(file.get_as_text())
	file.close()
	if not data is Dictionary or int(data.get("protocol", 0)) != PROTOCOL or String(data.get("nonce", "")).length() != 48:
		return false
	if not state.is_empty() and data.get("nonce") != state.get("nonce"):
		get_tree().quit()
		return false
	var revision = int(data.get("room_revision", -1))
	if revision != last_revision:
		var pic = Image.new()
		if pic.load(folder.path_join("room.png")) != OK:
			return false
		room.texture = ImageTexture.create_from_image(pic)
		last_revision = revision
	state = data
	var life_day = int(state.get("life_day", 0))
	world_label.text = "%s  /  %s  ·  %s" % ["%d일차" % life_day if life_day > 0 else "시작일 미확인", state.get("season", ""), state.get("phase", "")]
	name_label.text = String(state.get("nickname", "초보 탐구자"))
	level_label.text = "Lv. %02d" % int(state.get("level", 1))
	rank_label.text = "%s  ·  %sP" % [state.get("rank",""), str(int(state.get("points",0)))]
	xp_label.text = "EXP   %s / 100" % str(int(state.get("xp",0)))
	xp_bar.value = float(state.get("xp",0))
	var quests = state.get("quests", [])
	if quests is Array and quests.size() == 4:
		for i in range(4):
			var q = quests[i]
			quest_rows[i].text = "%s %s   ·   %s" % ["✓" if q.get("complete",false) else "◇",q.get("title",""),q.get("progress","")]
			quest_rows[i].add_theme_color_override("font_color", GOLD if q.get("complete",false) else INK)
	count_label.text = "학습 %s  ·  소장 %s  ·  기록 %s" % [str(int(state.get("knowledge",0))),str(int(state.get("collection",0))),str(int(state.get("notes",0)))]
	connection_label.text = "기존 OMNI 연결됨 · 읽기 전용"
	if not pending:
		for b in controls:
			b.disabled = false
	return true

func request_page(page: String) -> void:
	if state.is_empty() or pending or folder.is_empty():
		return
	var req = {"protocol":PROTOCOL,"nonce":state["nonce"],"page":page}
	var tmp = folder.path_join("request.tmp")
	var file = FileAccess.open(tmp, FileAccess.WRITE)
	if file == null:
		connection_label.text = "연결 오류 · 기존 창으로 돌아가세요."
		return
	file.store_string(JSON.stringify(req))
	file.close()
	if DirAccess.rename_absolute(tmp, folder.path_join("request.json")) != OK:
		connection_label.text = "이동 요청 실패 · 다시 시도해 주세요."
		return
	pending = true
	for b in controls:
		b.disabled = true
	connection_label.text = "기존 OMNI 화면 여는 중…"

func _process(delta: float) -> void:
	elapsed += delta
	if elapsed >= 0.5:
		elapsed = 0.0
		if not folder.is_empty() and not state.is_empty() and not FileAccess.file_exists(folder.path_join("state.json")):
			get_tree().quit()
			return
		read_state()
	if bool(state.get("animation",false)) and not pending:
		pulse_time += delta
		for i in range(markers.size()):
			markers[i].modulate.a = 0.82 + 0.18*sin(pulse_time*1.9+i)
	else:
		for marker in markers:
			marker.modulate.a = 1.0

func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_tree().quit()

func show_license() -> void:
	var dialog = AcceptDialog.new()
	dialog.title = "Godot Engine — 오픈소스 라이선스"
	dialog.min_size = Vector2i(640,460)
	var box = TextEdit.new()
	box.custom_minimum_size = Vector2(620,400)
	box.editable = false
	box.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	box.text = Engine.get_license_text() + "\n\nThird-party copyrights\n" + JSON.stringify(Engine.get_copyright_info(), "  ") + "\n\nThird-party licenses\n" + JSON.stringify(Engine.get_license_info(), "  ")
	dialog.add_child(box)
	add_child(dialog)
	dialog.confirmed.connect(dialog.queue_free)
	dialog.close_requested.connect(dialog.queue_free)
	dialog.popup_centered()
