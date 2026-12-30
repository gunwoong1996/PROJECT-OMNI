extends Control

const PROTOCOL = 1
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const PANEL = Color("#172232")
const EDGE = Color("#39495b")
const BG = Color("#0e1520")
const HOTSPOTS = [
	[0.36, 0.67, "책상 · 오늘의 지식", "journal:daily"],
	[0.76, 0.42, "망원경 · 지식 우주", "map"],
	[0.16, 0.37, "책장 · 백과사전", "journal:library"],
	[0.88, 0.66, "진열장 · 소장품", "journal:collection"],
	[0.79, 0.83, "선물 · 우편함", "journal:inbox"],
	[0.60, 0.91, "리트리버 · 동행", "companion"],
]
var folder = ""
var smoke = false
var capture_path = ""
var state: Dictionary = {}
var elapsed = 0.0
var last_revision = -1
var pulse_time = 0.0
var room: TextureRect
var dog: TextureRect
var room_material: ShaderMaterial
var dog_material: ShaderMaterial
var dog_size = Vector2(136,91) * (750.0 / 768.0)
var context_label: Label
var identity_label: Label
var heading_font: Font
var strong_font: Font
var native_font: Font
var bundled_fonts = false
var xp_tween: Tween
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
var pending = false
var village_view
var journal_view
var studio_view
var settings_view
var search_view
var search_origin = "room"
var quick_menu: Panel
var search_input: LineEdit
var settings_origin = "room"
var studio_origin = "room"
var journal_origin = "room"
var room_nodes: Array[Node] = []

func _ready() -> void:
	var args = OS.get_cmdline_user_args()
	var idx = args.find("--bridge-dir")
	if idx >= 0 and idx + 1 < args.size():
		folder = args[idx + 1]
	smoke = args.has("--smoke")
	var capture_idx = args.find("--capture")
	if capture_idx >= 0 and capture_idx + 1 < args.size():
		capture_path = args[capture_idx + 1]
	var fallback = SystemFont.new()
	fallback.font_names = PackedStringArray(["Malgun Gothic", "Noto Sans CJK KR", "Noto Sans KR", "Arial"])
	fallback.allow_system_fallback = true
	native_font = load_font("res://fonts/Pretendard-Regular.otf", fallback)
	strong_font = load_font("res://fonts/Pretendard-SemiBold.otf", fallback)
	heading_font = load_font("res://fonts/MaruBuri-Regular.woff2", fallback)
	bundled_fonts = native_font != fallback and strong_font != fallback and heading_font != fallback
	if args.has("--require-fonts") and (not bundled_fonts or not FileAccess.file_exists("res://fonts/Pretendard-LICENSE.txt") or not FileAccess.file_exists("res://fonts/MaruBuri-LICENSE.txt")):
		push_error("Bundled Korean fonts unavailable")
		get_tree().quit(7)
		return
	var ui_theme = Theme.new()
	ui_theme.default_font = native_font
	ui_theme.default_font_size = 15
	theme = ui_theme
	build_ui()
	room_nodes.assign(get_children())
	village_view = preload("res://village_view.gd").new()
	add_child(village_view)
	village_view.set_size(Vector2(1120,720))
	village_view.initialize(self,folder)
	journal_view = preload("res://journal_view.gd").new()
	add_child(journal_view)
	journal_view.set_size(Vector2(1120,720))
	journal_view.initialize(self,folder)
	studio_view = preload("res://studio_view.gd").new()
	add_child(studio_view)
	studio_view.set_size(Vector2(1120,720))
	studio_view.initialize(self,folder)
	settings_view = preload("res://settings_view.gd").new()
	add_child(settings_view)
	settings_view.set_size(Vector2(1120,720))
	settings_view.initialize(self)
	search_view = preload("res://search_view.gd").new()
	add_child(search_view)
	search_view.set_size(Vector2(1120,720))
	search_view.initialize(self)
	if not read_state():
		connection_label.text = "OMNI 기본 앱에서 실행해 주세요."
		if smoke:
			get_tree().quit(2)
		return
	write_message("ready",{"protocol":PROTOCOL,"nonce":state.get("nonce","")})
	if not smoke and not args.has("--village-smoke") and not args.has("--journal-smoke") and not args.has("--action-smoke") and not args.has("--collection-smoke") and not args.has("--activity-smoke") and not args.has("--studio-smoke") and not args.has("--life-smoke") and not args.has("--world-smoke") and not args.has("--quick-smoke") and capture_path.is_empty():
		get_tree().auto_accept_quit = false
	if args.has("--life-smoke"):
		await life_smoke()
		return
	if args.has("--action-smoke"):
		show_journal("daily")
		for i in range(200):
			if not journal_view.waiting:
				break
			await get_tree().create_timer(0.05).timeout
		for i in range(journal_view.loaded.get("cards",[]).size()):
			if journal_view.loaded.cards[i].status=="학습 대기":
				journal_view.select_card(i)
				break
		for i in range(200):
			if not journal_view.waiting:
				break
			await get_tree().create_timer(0.05).timeout
		if journal_view.detail_key.is_empty() or not journal_view.loaded.get("detail",{}).has("action"):
			get_tree().quit(13)
			return
		journal_view.activate()
		if not journal_view.reader.visible:
			get_tree().quit(16)
			return
		journal_view.reader.primary_action()
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:
				break
			await get_tree().create_timer(0.05).timeout
		get_tree().quit(0 if journal_view.feedback.text.contains("+10 EXP") and not journal_view.loaded.get("detail",{}).has("action") and journal_view.reader.mode=="reward" else 14)
		return
	if args.has("--collection-smoke"):
		show_journal("inbox")
		for i in range(200):
			if not journal_view.waiting:
				break
			await get_tree().create_timer(0.05).timeout
		journal_view.activate()
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:
				break
			await get_tree().create_timer(0.05).timeout
		if journal_view.reader.mode!="reward":
			get_tree().quit(21)
			return
		journal_view.reader.open_reward()
		for i in range(200):
			if not journal_view.waiting and journal_view.deferred_search.is_empty():
				break
			await get_tree().create_timer(0.05).timeout
		if journal_view.section!="collection" or journal_view.detail_key.is_empty():
			get_tree().quit(22)
			return
		journal_view.activate()
		journal_view.reader.start_edit()
		if journal_view.reader.mode!="edit":
			get_tree().quit(23)
			return
		journal_view.reader.input_personal.text = "Godot 수정 검증"
		journal_view.reader.send_edit("edit")
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:
				break
			await get_tree().create_timer(0.05).timeout
		if not journal_view.feedback.text.contains("수정 완료"):
			get_tree().quit(24)
			return
		journal_view.switch_section("review")
		for i in range(200):
			if not journal_view.waiting:
				break
			await get_tree().create_timer(0.05).timeout
		journal_view.activate()
		journal_view.reader.primary_action()
		if not journal_view.reader.answer_visible or not journal_view.reader.secondary.visible:
			get_tree().quit(25)
			return
		journal_view.reader.secondary_action()
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:
				break
			await get_tree().create_timer(0.05).timeout
		get_tree().quit(0 if journal_view.reader.mode=="reward" and journal_view.feedback.text.contains("+5 EXP") else 26)
		return
	if args.has("--activity-smoke"):
		if read_bridge_json(folder.path_join("broken-snapshot.json")) != null:
			get_tree().quit(38)
			return
		show_journal("activity")
		for i in range(200):
			if not journal_view.waiting:break
			await get_tree().create_timer(0.05).timeout
		journal_view.manage()
		var view = journal_view.activity_view
		if not view.visible or view.mode!="form":
			get_tree().quit(30)
			return
		view.title_input.text = "러닝 검증"
		view.minutes.text = "60"
		view.distance.text = "10"
		view.submit("create")
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:break
			await get_tree().create_timer(0.05).timeout
		if view.mode!="receipt" or not view.receipt_rows[0].text.contains("+10P"):
			get_tree().quit(31)
			return
		view.open_character()
		for i in range(200):
			if not journal_view.waiting:break
			await get_tree().create_timer(0.05).timeout
		if journal_view.section!="character" or journal_view.loaded.cards.size()!=6 or int(journal_view.loaded.cards[0].ability.points)!=10:
			get_tree().quit(32)
			return
		journal_view.activate()
		for i in range(200):
			if not journal_view.waiting:break
			await get_tree().create_timer(0.05).timeout
		journal_view.activate()
		if view.record.get("title","")!="러닝 검증":
			get_tree().quit(33)
			return
		view.minutes.text = "20"
		view.distance.text = "2"
		view.submit("edit")
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:break
			await get_tree().create_timer(0.05).timeout
		if view.mode!="receipt" or not view.receipt_rows[0].text.contains("-8P"):
			get_tree().quit(34)
			return
		view.close()
		journal_view.activate()
		view.submit("delete")
		for i in range(200):
			if not journal_view.waiting and not journal_view.action_waiting:break
			await get_tree().create_timer(0.05).timeout
		get_tree().quit(0 if view.mode=="receipt" and journal_view.loaded.total==0 and view.receipt_rows[0].text.contains("-2P") else 35)
		return
	if args.has("--studio-smoke"):
		show_studio("decor")
		await wait_studio()
		var view = studio_view
		if view.loaded.get("items",[]).size()!=6:
			print("Studio smoke: query=",view.serial," waiting=",view.waiting," message=",view.message.text," result=",FileAccess.file_exists(folder.path_join("studio_result.json")))
			get_tree().quit(40)
			return
		view.select_item(5)
		if not view.primary.disabled:
			get_tree().quit(41)
			return
		view.select_item(1)
		view.apply_item()
		await wait_studio()
		if not view.loaded.items[1].active:
			get_tree().quit(42)
			return
		view.shelf.select(3)
		view.align.select(2)
		view.move_selected()
		await wait_studio()
		if view.loaded.positions.get("plant",[]) != [213.0,284.0]:
			get_tree().quit(43)
			return
		view.switch_tab("wardrobe")
		await wait_studio()
		view.select_item(2)
		view.apply_item()
		await wait_studio()
		if not view.loaded.items[2].active:
			get_tree().quit(44)
			return
		view.switch_tab("room_gallery")
		await wait_studio()
		if int(view.loaded.capacity)<2 or view.honor.item_count==0:
			get_tree().quit(45)
			return
		view.honor.select(0)
		view.update_gallery_buttons()
		view.apply_exhibit()
		await wait_studio()
		if view.loaded.slots[0].id=="":
			get_tree().quit(46)
			return
		view.send("clear","",0,0,0,"")
		await wait_studio()
		if view.loaded.slots[0].id!="":
			get_tree().quit(47)
			return
		view.honor.select(0)
		view.update_gallery_buttons()
		view.apply_exhibit()
		await wait_studio()
		close_studio()
		await get_tree().create_timer(0.65).timeout
		get_tree().quit(0 if not view.visible and room.visible and last_revision>1 else 48)
		return
	if args.has("--quick-smoke"):
		request_page("quick_menu")
		if not quick_menu.visible:
			get_tree().quit(91)
			return
		request_page("quick_menu")
		request_page("create:notes")
		await wait_journal()
		if not journal_view.life_form.visible or journal_view.section!="notes":
			get_tree().quit(92)
			return
		journal_view.life_form.inputs["body"].text="통합검색 고유 검증메모"
		journal_view.life_form.submit("create")
		await wait_journal()
		close_journal()
		show_search("고유 검증메모")
		for i in range(200):
			if not search_view.waiting:break
			await get_tree().create_timer(0.05).timeout
		if search_view.rows.size()!=1 or search_view.rows[0].section!="notes":
			get_tree().quit(93)
			return
		search_view.open_selected()
		await wait_journal()
		if not journal_view.visible or journal_view.section!="notes" or "검증메모" not in journal_view.loaded.detail.body:
			get_tree().quit(94)
			return
		var favorite_key=journal_view.detail_key
		journal_view.set_favorite()
		await wait_journal()
		if not journal_view.loaded.get("detail",{}).get("favorite",false):
			get_tree().quit(96)
			return
		journal_view.switch_section("archive")
		await wait_journal()
		var av=journal_view.archive_view
		if not av.visible or av.data.get("cells",[]).size()!=42 or av.data.get("heat",[]).size()!=84:
			get_tree().quit(97)
			return
		av.toggle_favorites()
		await wait_journal()
		var favorite_index=-1
		for i in range(av.data.get("rows",[]).size()):
			if av.data.rows[i].key==favorite_key and av.data.rows[i].section=="notes":favorite_index=i
		if favorite_index<0:
			get_tree().quit(98)
			return
		av.open_row(favorite_index)
		await wait_journal()
		if journal_view.section!="notes" or journal_view.detail_key!=favorite_key:
			get_tree().quit(99)
			return
		journal_view.set_favorite()
		await wait_journal()
		if journal_view.loaded.get("detail",{}).get("favorite",true):
			get_tree().quit(100)
			return
		close_journal()
		request_page("create:activity")
		await wait_journal()
		if not journal_view.activity_view.visible:
			get_tree().quit(95)
			return
		get_tree().quit(0)
		return
	if args.has("--world-smoke"):
		show_journal("map")
		await wait_journal()
		if journal_view.loaded.get("graph",{}).get("nodes",[]).size()!=8:
			get_tree().quit(81)
			return
		journal_view.manage()
		if not journal_view.sky_view.visible:
			get_tree().quit(82)
			return
		journal_view.sky_view.close()
		journal_view.switch_section("companion")
		await wait_journal()
		journal_view.activate()
		await wait_journal()
		if journal_view.action_waiting:
			get_tree().quit(83)
			return
		journal_view.switch_section("proof")
		await wait_journal()
		journal_view.activate()
		journal_view.manage()
		if not journal_view.museum_view.visible or journal_view.museum_view.items.size()!=1:
			get_tree().quit(84)
			return
		journal_view.museum_view.export_html(folder.path_join("test-exhibit.html"))
		journal_view.museum_view.close()
		journal_view.switch_section("life_report")
		await wait_journal()
		if journal_view.loaded.get("total",0)<1:
			get_tree().quit(85)
			return
		show_settings()
		settings_view.select(1)
		settings_view.anim.button_pressed = false
		settings_view.store_prefs()
		await get_tree().create_timer(1.5).timeout
		settings_view.select(0)
		settings_view.send("check_update")
		await get_tree().create_timer(1.5).timeout
		get_tree().quit(0)
		return
	if args.has("--studio"):
		var studio_index = args.find("--studio-tab")
		show_studio(args[studio_index+1] if studio_index>=0 and studio_index+1<args.size() else "decor")
		await wait_studio()
		if studio_view.loaded.is_empty():
			get_tree().quit(49)
			return
	if args.has("--journal") or args.has("--journal-smoke"):
		var section_idx = args.find("--journal-section")
		var starting_section = args[section_idx+1] if section_idx>=0 and section_idx+1<args.size() else "daily"
		show_journal("library" if args.has("--journal-smoke") else starting_section)
	if args.has("--journal-smoke"):
		for i in range(200):
			if not journal_view.waiting:
				break
			await get_tree().create_timer(0.05).timeout
		if journal_view.detail_key != "1":
			get_tree().quit(11)
			return
		journal_view.open_record(journal_view.detail_key)
		get_tree().quit(0 if pending else 12)
		return
	if args.has("--village"):
		show_village()
		if args.has("--walk-demo") and not capture_path.is_empty():
			village_view.demo_move = true
			village_view.travel("central")
	if args.has("--village-smoke"):
		await get_tree().process_frame
		get_tree().quit(0 if village_smoke() else 10)
		return
	if not capture_path.is_empty():
		if args.has("--settings-capture"):show_settings()
		if args.has("--quick-menu-capture"):request_page("quick_menu")
		if args.has("--search-capture"):
			show_search("별빛")
			for i in range(200):
				if not search_view.waiting:break
				await get_tree().create_timer(0.05).timeout
		if args.has("--sky-capture") or args.has("--museum-capture"):
			await wait_journal()
			if args.has("--museum-capture"):journal_view.activate()
			journal_view.manage()
		if args.has("--reader-capture"):
			for i in range(200):
				if not journal_view.waiting:
					break
				await get_tree().create_timer(0.05).timeout
			journal_view.activate()
			if not journal_view.reader.visible:
				get_tree().quit(17)
				return
		if args.has("--reward-capture"):
			for i in range(200):
				if not journal_view.waiting:
					break
				await get_tree().create_timer(0.05).timeout
			journal_view.activate()
			for i in range(200):
				if not journal_view.waiting and not journal_view.action_waiting:
					break
				await get_tree().create_timer(0.05).timeout
			if journal_view.reader.mode!="reward":
				get_tree().quit(18)
				return
		if args.has("--activity-capture") or args.has("--activity-receipt-capture"):
			for i in range(200):
				if not journal_view.waiting:break
				await get_tree().create_timer(0.05).timeout
			journal_view.manage()
			var view = journal_view.activity_view
			if not view.visible:
				get_tree().quit(36)
				return
			view.title_input.text = "저녁 러닝"
			view.minutes.text = "60"
			view.distance.text = "10"
			view.note.text = "오늘도 꾸준히 달렸다."
			if args.has("--activity-receipt-capture"):
				view.submit("create")
				for i in range(200):
					if not journal_view.waiting and not journal_view.action_waiting:break
					await get_tree().create_timer(0.05).timeout
				if view.mode!="receipt":
					get_tree().quit(37)
					return
		if args.has("--life-form-capture"):
			await wait_journal()
			if args.has("--edit-life"):
				journal_view.activate()
			else:
				journal_view.manage()
			if not journal_view.life_form.visible:
				get_tree().quit(49)
				return
		var delay_idx = args.find("--capture-delay")
		if delay_idx >= 0 and delay_idx + 1 < args.size():
			await get_tree().create_timer(clampf(float(args[delay_idx+1]),0.0,4.0)).timeout
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im = get_viewport().get_texture().get_image()
		get_tree().quit(0 if im != null and im.save_png(capture_path) == OK else 5)
		return
	if smoke:
		# Exercise the actual presentation and native action signal.
		if room.texture == null or dog.texture == null or room_material.get_shader_parameter("cloud_mask") == null or room_material.get_shader_parameter("detail_mask")==null or state.get("level", 0) < 1 or quest_rows.size() != 4 or ".0" in world_label.text or ".0" in count_label.text or ".0" in xp_label.text or ".0" in rank_label.text:
			get_tree().quit(3)
			return
		await get_tree().process_frame
		for b in controls:
			if not Rect2(0,0,1120,720).encloses(b.get_global_rect()):
				get_tree().quit(6)
				return
		if bool(state.get("animation",false)):
			var old_clock = pulse_time
			_process(0.2)
			if pulse_time <= old_clock or dog.scale != Vector2.ONE or not dog_material.get_shader_parameter("animated") or not room_material.get_shader_parameter("animated"):
				get_tree().quit(8)
				return
		else:
			_process(0.2)
			if dog.scale != Vector2.ONE or dog_material.get_shader_parameter("animated") or room_material.get_shader_parameter("animated"):
				get_tree().quit(9)
				return
		if bundled_fonts:
			print("Bundled fonts: ", native_font.get_font_name(), " / ", heading_font.get_font_name())
		send_page("learn")
		get_tree().quit(0 if pending else 4)

func load_font(path: String, fallback: Font) -> Font:
	if ResourceLoader.exists(path):
		var font = load(path) as Font
		if font != null and font.has_char(0xD55C) and font.has_char(0xAE00):
			font.fallbacks = [fallback]
			return font
	return fallback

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

func text_label(parent: Control, rect: Rect2, value: String, size_px: int, color: Color = INK, font: Font = null) -> Label:
	var lab = Label.new()
	lab.text = value
	lab.add_theme_font_override("font", native_font if font == null else font)
	lab.add_theme_font_size_override("font_size", size_px)
	lab.add_theme_color_override("font_color", color)
	lab.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	lab.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(lab, parent, rect)
	return lab

func action(parent: Control, rect: Rect2, title: String, page: String, accent = false) -> Button:
	var b = Button.new()
	b.text = title
	b.add_theme_font_override("font", strong_font)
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
	text_label(self, Rect2(28,15,540,27), "✦  PROJECT : OMNI", 18, GOLD, strong_font)
	title_label = text_label(self, Rect2(28,44,520,45), "나의 작은 서재", 32, INK, heading_font)
	action(self, Rect2(365,48,174,34), "빠른 메뉴", "quick_menu")
	action(self, Rect2(550,48,174,34), "서재 꾸미기", "studio:decor")
	world_label = text_label(self, Rect2(738,48,354,32), "새로운 엔진 연결 중…", 17, MUTED)
	world_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	search_input = LineEdit.new()
	search_input.placeholder_text = "내 기록 통합 검색   ·   Ctrl+K"
	search_input.max_length = 100
	search_input.add_theme_stylebox_override("normal",style(Color("#192737"),EDGE))
	place(search_input,self,Rect2(560,12,425,32))
	search_input.text_submitted.connect(func(term):show_search(term))
	action(self,Rect2(994,12,98,32),"검색","search")
	context_label = text_label(self, Rect2(28,603,750,20), "", 13, GOLD)
	block(self, Rect2(26,96,756,506), Color("#0a1019"))
	room = TextureRect.new()
	room.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	room.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	room.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(room, self, Rect2(29,99,750,500))
	room_material = ShaderMaterial.new()
	room_material.shader = preload("res://room.gdshader")
	room.material = room_material
	dog = TextureRect.new()
	dog.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	dog.stretch_mode = TextureRect.STRETCH_SCALE
	dog.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	dog.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place(dog, self, Rect2(Vector2(29,99)+Vector2(448,402)*(750.0/768.0),dog_size))
	dog.pivot_offset = Vector2(dog_size.x/2.0,dog_size.y)
	dog_material = ShaderMaterial.new()
	dog_material.shader = preload("res://dog.gdshader")
	dog.material = dog_material
	for info in HOTSPOTS:
		var center = Vector2(29 + float(info[0])*750, 99 + float(info[1])*500)
		var marker = action(self, Rect2(center - Vector2(18,18), Vector2(36,36)), "✦", info[3])
		marker.tooltip_text = info[2]
		marker.add_theme_stylebox_override("normal", style(Color("#142435"), GOLD, 18))
		marker.add_theme_font_size_override("font_size", 18)
		marker.add_theme_stylebox_override("hover", style(Color("#f0d4a2"), GOLD, 18))
		marker.add_theme_stylebox_override("pressed", style(Color("#c9a461"), GOLD, 18))
		marker.mouse_entered.connect(func(): context_label.text = info[2])
		marker.focus_entered.connect(func(): context_label.text = info[2])
		marker.mouse_exited.connect(func(): context_label.text = "서재에서 발견할 곳을 선택하세요")
		marker.focus_exited.connect(func(): context_label.text = "서재에서 발견할 곳을 선택하세요")
		markers.append(marker)
	var hud = block(self, Rect2(794,96,298,506))
	text_label(hud, Rect2(16,10,175,25), "나의 탐구자", 15, MUTED)
	action(hud, Rect2(204,10,78,28), "프로필", "journal:profile")
	name_label = text_label(hud, Rect2(16,39,266,32), "연결 대기", 24, INK, strong_font)
	identity_label = text_label(hud, Rect2(16,73,266,22), "", 13, MUTED)
	level_label = text_label(hud, Rect2(16,97,266,43), "Lv. —", 33, GOLD, strong_font)
	rank_label = text_label(hud, Rect2(16,140,190,25), "성장 점수 —", 16, MUTED)
	action(hud, Rect2(204,139,78,28), "능력치", "journal:character")
	xp_label = text_label(hud, Rect2(16,168,266,24), "EXP —", 14, MUTED)
	xp_bar = ProgressBar.new()
	xp_bar.max_value = 100
	xp_bar.show_percentage = false
	xp_bar.add_theme_stylebox_override("background", style(Color("#29394a"), EDGE, 4))
	xp_bar.add_theme_stylebox_override("fill", style(GOLD, GOLD, 4))
	place(xp_bar, hud, Rect2(16,195,266,14))
	text_label(hud, Rect2(16,228,266,32), "오늘의 퀘스트", 23, GOLD, heading_font)
	for i in range(4):
		var b = action(hud, Rect2(16,270+i*41,266,37), "", ["journal:daily","journal:inbox","journal:growth_mission","journal:growth_idea"][i])
		b.add_theme_stylebox_override("hover",style(Color("#31455a"),GOLD))
		b.add_theme_stylebox_override("pressed",style(Color("#3d5268"),GOLD))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		quest_buttons.append(b)
		# Use the button itself for keyboard navigation; labels show status.
		var lab = text_label(b, Rect2(10,0,246,37), "—", 14)
		quest_rows.append(lab)
	count_label = text_label(hud, Rect2(16,444,266,28), "학습 —  ·  소장 —  ·  기록 —", 13, MUTED)
	connection_label = text_label(hud, Rect2(16,475,266,22), "연결 대기 중", 12, MUTED)
	var labels = [["오늘의 지식","journal:daily"],["백과사전","journal:library"],["생각 추가 +","create:notes"],["활동 추가 +","create:activity"],["별빛 마을","world_map"],["설정","settings"]]
	for i in range(labels.size()):
		action(self, Rect2(28+i*178,625,172,41), labels[i][0], labels[i][1], i == 0)
	text_label(self, Rect2(28,681,938,23), "PROJECT : OMNI 9.4  ·  작은 방에서 시작하는 무한한 세계", 13, MUTED)
	var license_button = Button.new()
	license_button.text = "라이선스"
	license_button.add_theme_font_override("font", native_font)
	license_button.add_theme_font_size_override("font_size", 13)
	license_button.pressed.connect(show_license)
	place(license_button, self, Rect2(983,675,109,30))
	quick_menu = block(self,Rect2(28,96,238,506),Color("#172232"))
	quick_menu.mouse_filter = Control.MOUSE_FILTER_STOP
	text_label(quick_menu,Rect2(14,8,136,31),"빠른 메뉴",18,GOLD,strong_font)
	action(quick_menu,Rect2(158,9,66,30),"접기","quick_menu")
	var items = [["모험 수첩","journal"],["오늘의 지식","journal:daily"],["백과사전","journal:library"],["소장품","journal:collection"],["별빛 우편함","journal:inbox"],["활동 기록","journal:activity"],["생각 기록","journal:notes"],["나의 인생","journal:profile"],["인생 아카이브","journal:archive"],["전체 기능","journal:features"],["별빛 마을","world_map"],["설정","settings"]]
	for i in range(items.size()):action(quick_menu,Rect2(12,46+i*37,214,33),items[i][0],items[i][1])
	quick_menu.hide()

# Atomic replacement on Windows can briefly make a file unavailable.
# Treat an incomplete or inaccessible snapshot as a retry, not a parse error.
func read_bridge_json(path: String, max_bytes: int = 1048576):
	var file = FileAccess.open(path,FileAccess.READ)
	if file == null:return null
	if file.get_length()>max_bytes:
		file.close()
		return null
	var source = file.get_as_text()
	file.close()
	if source.is_empty():return null
	var parser = JSON.new()
	if parser.parse(source)!=OK:return null
	return parser.data

func read_state() -> bool:
	if folder.is_empty():
		return false
	var data = read_bridge_json(folder.path_join("state.json"),32768)
	if not data is Dictionary or int(data.get("protocol", 0)) != PROTOCOL or String(data.get("nonce", "")).length() != 48:
		return false
	if not state.is_empty() and data.get("nonce") != state.get("nonce"):
		get_tree().quit()
		return false
	var revision = int(data.get("room_revision", -1))
	if revision != last_revision:
		var images: Dictionary = {}
		for file_name in ["room","sky","cloud-mask","weather-mask","detail-mask","cloud-a","cloud-b","dog"]:
			var pic = Image.new()
			if pic.load(folder.path_join(file_name + ".png")) != OK:
				return false
			images[file_name] = ImageTexture.create_from_image(pic)
		room.texture = images["room"]
		dog.texture = images["dog"]
		for pair in [["cloud_background","sky"],["cloud_mask","cloud-mask"],["weather_mask","weather-mask"],["detail_mask","detail-mask"],["cloud_a","cloud-a"],["cloud_b","cloud-b"]]:
			room_material.set_shader_parameter(pair[0],images[pair[1]])
		last_revision = revision
	state = data
	if settings_view != null:settings_view.sync(state.get("system",{}))
	if not village_view.sync_state(state):
		return false
	room_material.set_shader_parameter("night",state.get("phase","") == "밤")
	room_material.set_shader_parameter("weather",{"rain":1,"snow":2,"fog":3,"cloud":4}.get(state.get("weather",""),0))
	room_material.set_shader_parameter("daylight",float(state.get("daylight",0.5)))
	dog_material.set_shader_parameter("night",state.get("phase","")=="밤")
	identity_label.text = String(state.get("identity",""))
	var life_day = int(state.get("life_day", 0))
	world_label.text = "%s  /  %s  ·  %s" % ["%d일차" % life_day if life_day > 0 else "시작일 미확인", state.get("season", ""), state.get("phase", "")]
	name_label.text = String(state.get("nickname", "초보 탐구자"))
	level_label.text = "Lv. %02d" % int(state.get("level", 1))
	rank_label.text = "%s  ·  %sP" % [state.get("rank",""), str(int(state.get("points",0)))]
	xp_label.text = "EXP   %s / 100" % str(int(state.get("xp",0)))
	var target_xp = float(state.get("xp",0))
	if not is_equal_approx(xp_bar.value,target_xp):
		if xp_tween != null and xp_tween.is_running():
			xp_tween.kill()
		if bool(state.get("animation",false)) and not smoke:
			xp_tween = create_tween()
			xp_tween.tween_property(xp_bar,"value",target_xp,0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		else:
			xp_bar.value = target_xp
	var quests = state.get("quests", [])
	if quests is Array and quests.size() == 4:
		for i in range(4):
			var q = quests[i]
			quest_rows[i].text = "%s %s   ·   %s" % ["✓" if q.get("complete",false) else "◇",q.get("title",""),q.get("progress","")]
			quest_rows[i].add_theme_color_override("font_color", GOLD if q.get("complete",false) else INK)
	count_label.text = "학습 %s  ·  소장 %s  ·  기록 %s" % [str(int(state.get("knowledge",0))),str(int(state.get("collection",0))),str(int(state.get("notes",0)))]
	connection_label.text = String(state.get("notice","")) if not String(state.get("notice","")).is_empty() else "계정 기록 연결됨"
	if not pending:
		for b in controls:
			b.disabled = false
	return true

func show_village() -> void:
	if state.is_empty() or pending or village_view.walker == null:
		return
	for node in room_nodes:
		node.hide()
	village_view.enter()

func show_room() -> void:
	village_view.leave()
	for node in room_nodes:
		node.show()
	quick_menu.hide()

func show_journal(section: String, key: String = "", create: bool = false) -> void:
	if pending or state.is_empty():
		return
	journal_origin = "village" if village_view.visible else "room"
	village_view.leave()
	for node in room_nodes:
		node.hide()
	journal_view.enter(section,key,create)

func close_journal() -> void:
	if pending or journal_view.action_waiting:
		return
	journal_view.leave()
	if journal_origin == "village":
		show_village()
	else:
		show_room()

func wait_studio() -> void:
	for i in range(200):
		if not studio_view.waiting and not studio_view.action_waiting:return
		await get_tree().create_timer(0.05).timeout

func show_studio(target: String) -> void:
	if pending or state.is_empty():return
	studio_origin = "journal" if journal_view.visible else ("village" if village_view.visible else "room")
	if journal_view.visible:journal_view.hide()
	village_view.leave()
	for node in room_nodes:node.hide()
	studio_view.enter(target)

func close_studio() -> void:
	if studio_view.action_waiting or pending:return
	studio_view.leave()
	if studio_origin=="journal":journal_view.show()
	elif studio_origin=="village":show_village()
	else:show_room()

func studio_to_journal(target: String) -> void:
	if studio_view.waiting or studio_view.action_waiting:return
	studio_view.leave()
	if studio_origin=="journal":
		journal_view.show()
		journal_view.switch_section(target)
	else:
		show_journal(target)
		journal_origin = studio_origin

func request_page(page: String) -> void:
	if page=="quick_menu":
		quick_menu.visible = not quick_menu.visible
		return
	if page=="search":
		show_search(search_input.text)
		return
	if page.begins_with("create:"):
		show_journal(page.get_slice(":",1),"",true)
		return
	if page.begins_with("studio:"):
		show_studio(page.get_slice(":",1))
	elif page == "journal" or page.begins_with("journal:"):
		show_journal(page.get_slice(":",1) if ":" in page else "daily")
	elif page == "world_map":
		show_village()
	elif page == "settings":
		show_settings()
	elif page in ["world_library","world_observatory","world_training","world_museum","world_archive"]:
		var locations = {"world_library":"library","world_observatory":"map","world_training":"character","world_museum":"collection","world_archive":"profile"}
		show_journal(locations[page])
	elif page == "learn":
		show_journal("daily")
	elif page == "gift":
		show_journal("inbox")
	elif page in journal_view.SECTIONS:
		show_journal(page)
	else:
		send_page(page)

func write_message(name: String, req: Dictionary) -> bool:
	if name not in ["request","discovery","journal_query","search_query","journal_open","journal_action","journal_edit","journal_activity","journal_life","world_action","system_request","studio_query","studio_action","ready"] or state.is_empty() or pending or folder.is_empty():
		return false
	var tmp = folder.path_join(name+".tmp")
	var file = FileAccess.open(tmp, FileAccess.WRITE)
	if file == null:
		connection_label.text = "연결 오류 · 기존 창으로 돌아가세요."
		return false
	file.store_string(JSON.stringify(req))
	file.close()
	if DirAccess.rename_absolute(tmp, folder.path_join(name+".json")) != OK:
		connection_label.text = "이동 요청 실패 · 다시 시도해 주세요."
		return false
	return true

func send_page(page: String) -> void:
	var req = {"protocol":PROTOCOL,"nonce":state.get("nonce",""),"page":page}
	if not write_message("request",req):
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
	var moving = bool(state.get("animation",false)) and not pending and not village_view.visible and not journal_view.visible and not studio_view.visible and not settings_view.visible and not search_view.visible
	room_material.set_shader_parameter("animated",moving)
	dog_material.set_shader_parameter("animated",moving)
	if moving:
		pulse_time += delta
		room_material.set_shader_parameter("clock",pulse_time)
		dog_material.set_shader_parameter("clock",pulse_time)
		for i in range(markers.size()):
			markers[i].modulate.a = 0.82 + 0.18*sin(pulse_time*1.9+i)
	else:
		for marker in markers:
			marker.modulate.a = 1.0
		dog.scale = Vector2.ONE

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.ctrl_pressed and event.keycode==KEY_K:
		show_search()
		if search_view!=null and search_view.visible:get_viewport().set_input_as_handled()

func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		if search_view.visible:
			close_search()
			return
		if quick_menu.visible:
			quick_menu.hide()
			return
		if settings_view.visible:
			close_settings()
		elif studio_view.visible:
			close_studio()
		elif journal_view.visible:
			if journal_view.sky_view.visible:
				journal_view.sky_view.close()
			elif journal_view.museum_view.visible:
				journal_view.museum_view.close()
			elif journal_view.life_form.visible:
				journal_view.life_form.close()
			elif journal_view.activity_view.visible:
				journal_view.activity_view.close()
			elif journal_view.reader.visible:
				journal_view.reader.close()
			else:
				close_journal()
		elif village_view.visible:
			show_room()
		else:
			send_page("exit")

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and not pending:
		if (settings_view != null and settings_view.locking) or (journal_view != null and journal_view.action_waiting) or (studio_view != null and studio_view.action_waiting):
			return
		if state.is_empty():
			get_tree().quit()
		else:
			send_page("exit")

func show_license() -> void:
	var dialog = AcceptDialog.new()
	dialog.title = "Godot Engine · Pretendard · 마루 부리"
	dialog.min_size = Vector2i(640,460)
	var box = TextEdit.new()
	box.custom_minimum_size = Vector2(620,400)
	box.editable = false
	box.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	box.add_theme_font_override("font",native_font)
	box.text = FileAccess.get_file_as_string("res://fonts/Pretendard-LICENSE.txt") + "\n\n" + FileAccess.get_file_as_string("res://fonts/MaruBuri-LICENSE.txt") + "\n\n" + Engine.get_license_text() + "\n\nThird-party copyrights\n" + JSON.stringify(Engine.get_copyright_info(), "  ") + "\n\nThird-party licenses\n" + JSON.stringify(Engine.get_license_info(), "  ")
	dialog.add_child(box)
	add_child(dialog)
	dialog.confirmed.connect(dialog.queue_free)
	dialog.close_requested.connect(dialog.queue_free)
	dialog.popup_centered()

func village_smoke() -> bool:
	# Exercise real graph motion, door signal, native-to-existing transition and discovery request.
	show_village()
	if not village_view.visible or village_view.board == null or village_view.sprites == null:
		return false
	var w = village_view.walker
	var initial: Vector2 = w.pos()
	w.step(0.12,Vector2.RIGHT)
	if w.pos().distance_to(initial)<1.0:
		return false
	var discovery: Dictionary = village_view.meta.discovery
	if not discovery.found:
		w.go(discovery.node)
		for i in range(1000):
			w.step(0.1)
			village_view.update_dog()
			if not w.automatic:
				break
		if not village_view.near_discovery() or w.pos().distance_to(village_view.dog_pos)>32.0:
			return false
		village_view.discover()
		if not FileAccess.file_exists(folder.path_join("discovery.json")):
			return false
	village_view.start_talk(0)
	var old = village_view.dialogue_body.text
	village_view.next_line()
	if village_view.dialogue_body.text == old:
		return false
	show_room()
	if village_view.visible:
		return false
	show_village()
	w.go("world_library")
	for i in range(1000):
		w.step(0.1)
		if not w.automatic:
			break
	if village_view.near_door() != "world_library":
		return false
	for b in village_view.controls:
		if not Rect2(0,0,1120,720).encloses(b.get_global_rect()):
			return false
	village_view.interact()
	return journal_view.visible and journal_view.section=="library"

func wait_journal() -> void:
	for i in range(220):
		if not journal_view.waiting and not journal_view.action_waiting:return
		await get_tree().create_timer(0.05).timeout

func life_smoke() -> void:
	show_journal("notes")
	await wait_journal()
	var view = journal_view.life_form
	journal_view.manage()
	if not view.visible:
		get_tree().quit(51)
		return
	view.inputs.body.text = "Godot 생각 기록"
	view.submit("create")
	await wait_journal()
	if view.visible or not journal_view.loaded.detail.has("life_form"):
		get_tree().quit(52)
		return
	journal_view.activate()
	view.inputs.body.text = "Godot 생각 수정"
	view.submit("edit")
	await wait_journal()
	if journal_view.loaded.detail.body!="Godot 생각 수정":
		get_tree().quit(53)
		return
	journal_view.activate()
	view.submit("delete")
	await wait_journal()
	if int(journal_view.loaded.total)!=0:
		get_tree().quit(54)
		return
	for section in ["honor","timeline","philosophy","journey","skills"]:
		journal_view.switch_section(section)
		await wait_journal()
		journal_view.manage()
		if not view.visible:
			get_tree().quit(55)
			return
		if section=="skills":
			view.inputs.name.text = "Python"
			view.inputs.keyword.text = "Python"
		else:
			view.inputs.title.text = "Godot 기록 "+section
			view.inputs.body.text = "첫 번째 글"
		if section=="journey":
			view.inputs.progress.text = "100"
		view.submit("create")
		await wait_journal()
		if section=="timeline" and not view.visible:
			for i in range(journal_view.loaded.cards.size()):
				if String(journal_view.loaded.cards[i].key).begins_with("event:"):
					journal_view.select_card(i)
					await wait_journal()
					break
		if view.visible or not journal_view.loaded.detail.has("life_form"):
			print("Life smoke failed: ",section," / ",view.message.text," / ",journal_view.loaded.detail.get("title",""))
			get_tree().quit(56)
			return
		if section=="philosophy":
			journal_view.activate()
			view.inputs.body.text = "변경된 생각"
			view.submit("edit")
			await wait_journal()
			if not "첫 번째 글" in journal_view.loaded.detail.body:
				get_tree().quit(57)
				return
	journal_view.switch_section("profile")
	await wait_journal()
	journal_view.activate()
	view.inputs.nickname.text = "새 탐구자"
	view.submit("edit")
	await wait_journal()
	if journal_view.loaded.detail.title!="새 탐구자":
		get_tree().quit(58)
		return
	journal_view.select_card(1)
	await wait_journal()
	journal_view.activate()
	view.inputs.birth.text = "1998-02-07"
	view.submit("edit")
	await wait_journal()
	if not "1998" in journal_view.loaded.cards[1].status:
		get_tree().quit(59)
		return
	journal_view.select_card(2)
	await wait_journal()
	journal_view.activate()
	view.inputs.occupation.text = "개발자"
	view.submit("edit")
	await wait_journal()
	if not "개발자" in journal_view.loaded.cards[2].title and not "개발자" in journal_view.loaded.detail.body:
		journal_view.select_card(2)
		await wait_journal()
		if not "개발자" in journal_view.loaded.detail.body:
			get_tree().quit(60)
			return
	get_tree().quit(0)

func show_settings() -> void:
	if pending or state.is_empty():return
	settings_origin = "journal" if journal_view.visible else ("village" if village_view.visible else "room")
	if journal_view.visible:journal_view.hide()
	village_view.leave()
	for node in room_nodes:node.hide()
	settings_view.enter()

func close_settings() -> void:
	if settings_view.locking:return
	settings_view.hide()
	if settings_origin=="journal":
		journal_view.show()
	elif settings_origin=="village":
		show_village()
	else:
		show_room()

func show_search(term: String = "") -> void:
	if search_view==null or pending or state.is_empty() or search_view.visible or settings_view.visible or studio_view.visible or village_view.visible:return
	if journal_view.visible:
		if journal_view.waiting or journal_view.action_waiting or journal_view.reader.visible or journal_view.life_form.visible or journal_view.activity_view.visible or journal_view.museum_view.visible or journal_view.sky_view.visible:return
		search_origin = "journal"
		journal_view.hide()
	else:
		search_origin = "room"
		for node in room_nodes:node.hide()
	search_view.enter(term)

func close_search() -> void:
	search_view.leave()
	if search_origin=="journal":journal_view.show()
	else:show_room()

func open_search_record(section: String,key: String) -> void:
	var old_origin = journal_origin if search_origin=="journal" else "room"
	search_view.leave()
	if search_origin=="journal":journal_view.leave()
	show_journal(section,key)
	journal_origin=old_origin
