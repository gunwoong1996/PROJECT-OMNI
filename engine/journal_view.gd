extends Control

const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const EDGE = Color("#39495b")
const SECTIONS = ["daily","library","collection","growth_mission","honor","activity","notes","features","inbox","growth_idea","review","character","profile","skills","timeline","philosophy","journey","map","connections","connection_graph","festivals","daily_event","event_journal","discoveries","adventure","footprints","life_report","life_museum","proof","companion","milestones","archive"]
const GROUPS = [["daily","inbox","growth_mission","growth_idea"],["library","collection","review","map","connections","connection_graph"],["profile","activity","character","skills","milestones"],["archive","notes","honor","timeline","philosophy","journey"],["adventure","discoveries","daily_event","festivals","companion"],["footprints","life_report","event_journal","life_museum","proof"],["features"]]
const GROUP_LABELS = ["오늘의 모험","탐구와 수집","나의 인생","인생 기록","별빛 마을","전시와 결산","전체 기능"]
const LABELS = ["오늘의 지식","백과사전","소장품","현실 미션","명예의 전당","활동 기록","생각 기록","기능 지도","별빛 우편함","발전 아이디어","망각 우체통","능력치","인물도감","스킬트리","인생 연대기","나의 철학","미지의 여정","지식 우주","연결 실험실","연결망","계절 축제","오늘의 사건","사건 수집록","발견 도감","모험 일지","인생 발자취","인생 결산","인생 박물관","나를 증명하기","동행","성장 배지","인생 아카이브"]
const EMPTY = ["오늘의 지식을 준비해 보세요.","아직 학습한 지식이 없어요.","별빛 우편함에서 선물을 받아 보세요.","오늘의 성장 추천을 확인해 보세요.","현실에서 이룬 성취를 남겨 보세요.","오늘의 노력을 기록해 보세요.","오늘의 생각을 남겨 보세요.","기능을 찾아보세요.","받지 않은 선물이 없어요.","오늘의 발전 아이디어를 확인해 보세요.","아직 도착한 복습 편지가 없어요.","아직 능력치를 불러오지 못했어요.","나를 소개해 보세요.","활동과 연결할 스킬을 만들어 보세요.","인생의 순간을 남겨 보세요.","나만의 철학을 남겨 보세요.","새 목표를 세워 보세요.","행성을 발견해 보세요.","서로 다른 지식을 연결해 보세요.","새 연결을 만들어 보세요.","축제를 확인하세요.","오늘의 사건을 확인하세요.","아직 획득한 기념품이 없어요.","마을을 탐험해 보세요.","오늘의 여정을 시작하세요.","발자취를 남겨 보세요.","아직 결산이 없어요.","선택할 기록이 없어요.","선택할 기록이 없어요.","동행과 교감하세요.","배지를 확인하세요.","나의 기록을 돌아보세요."]
var host
var folder: String
var section = "daily"
var page = 0
var pages = 1
var serial = 0
var waiting = false
var wait_time = 0.0
var loaded: Dictionary = {}
var tabs: Array[Button] = []
var group_tabs: Array[Button] = []
var action_button: Button
var feedback: Label
var action_waiting = false
var action_serial = 0
var action_elapsed = 0.0
var confirmation: ConfirmationDialog
var cards: Array[Button] = []
var pictures: Array[TextureRect] = []
var titles: Array[Label] = []
var tags: Array[Label] = []
var badges: Array[Label] = []
var search: LineEdit
var sort_choice: OptionButton
const SORTS = ["default","newest","oldest","title"]
var count: Label
var detail_title: Label
var detail_meta: Label
var body: RichTextLabel
var prev: Button
var next: Button
var open_button: Button
var manage_button: Button
var page_label: Label
var detail_key = ""
var reader
var deferred_search = ""
var quick_create = false
var expected_search_key = ""
var activity_view
var life_form
var sky_view
var museum_view
var museum_selected: Dictionary = {}
var archive_view
var favorite_button: Button
var ability_bars: Array[ProgressBar] = []

func initialize(parent_host, path: String) -> void:
	host = parent_host
	folder = path
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	host.text_label(self,Rect2(28,14,400,25),"✦  PROJECT : OMNI",16,GOLD,host.strong_font)
	host.text_label(self,Rect2(28,42,600,44),"모험 수첩",32,INK,host.heading_font)
	button(self,Rect2(932,42,160,38),"돌아가기  ·  Esc",func():host.close_journal())
	button(self,Rect2(750,42,170,38),"통합 검색",func():host.show_search())
	for i in range(GROUPS.size()):
		group_tabs.append(button(self,Rect2(28+i*152,97,148,42),GROUP_LABELS[i],func():switch_section(GROUPS[i][0])))
	for i in range(SECTIONS.size()):
		tabs.append(button(self,Rect2(28,148,160,34),LABELS[i],func():switch_section(SECTIONS[i])))
	confirmation = ConfirmationDialog.new()
	confirmation.title = "성장 퀘스트"
	confirmation.ok_button_text = "구현 완료"
	confirmation.cancel_button_text = "취소"
	confirmation.dialog_text = "이 기능을 실제로 구현했나요?\n아이디어 채택만으로는 구현되지 않습니다."
	add_child(confirmation)
	confirmation.confirmed.connect(send_action)
	search = LineEdit.new()
	search.placeholder_text = "제목·내용 검색"
	search.max_length = 100
	search.add_theme_font_override("font",host.native_font)
	search.add_theme_color_override("font_color",INK)
	search.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
	host.place(search,self,Rect2(28,190,265,36))
	search.text_submitted.connect(func(_value):do_search())
	button(self,Rect2(301,190,68,36),"검색",do_search)
	button(self,Rect2(377,190,72,36),"초기화",func():search.clear();do_search())
	sort_choice = OptionButton.new()
	for name in ["기본 순서","최신순","오래된순","제목순"]:sort_choice.add_item(name)
	host.place(sort_choice,self,Rect2(457,190,140,36))
	sort_choice.item_selected.connect(func(_idx):do_search())
	count = host.text_label(self,Rect2(603,190,83,36),"",14,MUTED)
	count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	for i in range(6):
		var tile = button(self,Rect2(28+(i%2)*330,238+int(i/2.0)*122,320,114),"",func():select_card(i))
		tile.clip_contents = true
		cards.append(tile)
		var pic = TextureRect.new()
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		pic.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		host.place(pic,tile,Rect2(10,9,116,96))
		pictures.append(pic)
		var bar = ProgressBar.new()
		bar.max_value = 30
		bar.show_percentage = false
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.add_theme_stylebox_override("background",host.style(Color("#101923"),EDGE,3))
		host.place(bar,tile,Rect2(10,95,116,6))
		bar.hide()
		ability_bars.append(bar)
		tags.append(host.text_label(tile,Rect2(138,10,172,24),"",12,MUTED))
		var title = host.text_label(tile,Rect2(138,35,172,50),"",17,INK,host.strong_font)
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		title.max_lines_visible = 2
		title.vertical_alignment = VERTICAL_ALIGNMENT_TOP
		titles.append(title)
		badges.append(host.text_label(tile,Rect2(138,85,172,22),"",12,GOLD))
	prev = button(self,Rect2(28,612,120,38),"이전",func():page -= 1;query(""))
	next = button(self,Rect2(568,612,120,38),"다음",func():page += 1;query(""))
	page_label = host.text_label(self,Rect2(155,612,406,38),"",15,MUTED)
	page_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var pane = host.block(self,Rect2(704,148,388,502))
	detail_meta = host.text_label(pane,Rect2(18,15,290,24),"",14,GOLD,host.strong_font)
	favorite_button = button(pane,Rect2(316,9,54,34),"☆",set_favorite)
	favorite_button.hide()
	detail_title = host.text_label(pane,Rect2(18,48,352,83),"",23,INK,host.heading_font)
	detail_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail_title.max_lines_visible = 3
	detail_title.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	body = RichTextLabel.new()
	body.bbcode_enabled = false
	body.selection_enabled = true
	body.add_theme_font_override("normal_font",host.native_font)
	body.add_theme_font_size_override("normal_font_size",16)
	body.add_theme_color_override("default_color",INK)
	body.add_theme_constant_override("line_separation",5)
	host.place(body,pane,Rect2(18,140,352,210))
	action_button = button(pane,Rect2(18,359,352,43),"",activate,true)
	open_button = button(pane,Rect2(18,410,352,33),"상세 / 수정 · 삭제",func():open_record(detail_key))
	manage_button = button(pane,Rect2(18,452,352,33),"전체 메뉴 / 새 기록",manage)
	feedback = host.text_label(self,Rect2(28,672,1064,30),"",15,GOLD,host.strong_font)
	archive_view = preload("res://archive_view.gd").new()
	host.place(archive_view,self,Rect2(28,184,1064,476))
	archive_view.initialize(self)
	reader = preload("res://record_view.gd").new()
	add_child(reader)
	reader.set_size(Vector2(1120,720))
	reader.initialize(self)
	activity_view = preload("res://activity_view.gd").new()
	add_child(activity_view)
	activity_view.set_size(Vector2(1120,720))
	activity_view.initialize(self)
	life_form = preload("res://life_form.gd").new()
	add_child(life_form)
	life_form.set_size(Vector2(1120,720))
	life_form.initialize(self)
	museum_view = preload("res://museum_view.gd").new()
	add_child(museum_view)
	museum_view.set_size(Vector2(1120,720))
	museum_view.initialize(self)
	sky_view = preload("res://sky_view.gd").new()
	add_child(sky_view)
	sky_view.set_size(Vector2(1120,720))
	sky_view.initialize(self)
	hide()
	set_process(false)

func button(parent: Control, rect: Rect2, title: String, callback: Callable, accent = false) -> Button:
	var b = Button.new()
	b.text = title
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font",host.strong_font)
	b.add_theme_font_size_override("font_size",15)
	b.add_theme_color_override("font_color",Color("#101923") if accent else INK)
	b.add_theme_color_override("font_hover_color",INK)
	b.add_theme_color_override("font_pressed_color",INK)
	b.add_theme_color_override("font_disabled_color",MUTED)
	b.add_theme_stylebox_override("normal",host.style(GOLD if accent else Color("#253549"),GOLD if accent else EDGE,8))
	b.add_theme_stylebox_override("hover",host.style(Color("#374a60"),GOLD,8))
	b.add_theme_stylebox_override("pressed",host.style(Color("#455970"),GOLD,8))
	b.add_theme_stylebox_override("disabled",host.style(Color("#1b2634"),EDGE,8))
	b.pressed.connect(callback)
	host.place(b,parent,rect)
	return b

func enter(target: String, key: String = "", create: bool = false) -> void:
	feedback.text = ""
	show()
	set_process(true)
	archive_view.reset()
	section = target if target in SECTIONS else "daily"
	quick_create = create
	expected_search_key = key
	sort_choice.select(0)
	search.clear()
	page = 0
	query(key)

func leave() -> void:
	archive_view.reset()
	museum_view.close()
	sky_view.close()
	museum_selected.clear()
	activity_view.reset()
	life_form.reset()
	reader.reset()
	deferred_search = ""
	quick_create = false
	expected_search_key = ""
	confirmation.hide()
	hide()
	set_process(false)
	waiting = false
	loaded = {}
	detail_key = ""
	body.clear()

func switch_section(target: String) -> void:
	if waiting or action_waiting:
		return
	feedback.text = ""
	if section!=target:
		museum_selected.clear()
		archive_view.reset()
	section = target
	sort_choice.select(0)
	search.clear()
	do_search()

func do_search() -> void:
	if waiting or action_waiting:
		return
	page = 0
	query("")

func query(key: String) -> void:
	serial += 1
	waiting = true
	favorite_button.hide()
	if section!="archive":archive_view.hide()
	wait_time = 0.0
	detail_key = ""
	count.text = "불러오는 중"
	sort_choice.disabled = true
	open_button.disabled = true
	action_button.disabled = true
	action_button.hide()
	prev.disabled = true
	next.disabled = true
	var group = 0
	for i in range(GROUPS.size()):
		if section in GROUPS[i]:
			group = i
		group_tabs[i].add_theme_stylebox_override("normal",host.style(Color("#35485d") if section in GROUPS[i] else Color("#253549"),GOLD if section in GROUPS[i] else EDGE,8))
	for i in range(tabs.size()):
		tabs[i].visible = SECTIONS[i] in GROUPS[group]
		if tabs[i].visible:
			var step = minf(167.0,660.0/GROUPS[group].size())
			tabs[i].position = Vector2(28+GROUPS[group].find(SECTIONS[i])*step,148)
			tabs[i].size.x = step-6
		tabs[i].add_theme_stylebox_override("normal",host.style(Color("#35485d") if SECTIONS[i]==section else Color("#253549"),GOLD if SECTIONS[i]==section else EDGE,8))
	for c in cards:
		c.hide()
	detail_title.text = "기록을 불러오는 중…"
	detail_meta.text = LABELS[SECTIONS.find(section)]
	body.clear()
	if section=="archive":
		key=archive_view.selected if key.is_empty() else key
		page=archive_view.row_page
	var term = ("favorites" if archive_view.favorites else "") if section=="archive" else search.text
	if not host.write_message("journal_query",{"protocol":1,"nonce":host.state.get("nonce",""),"section":section,"search":term,"page":page,"selected":key,"serial":serial,"sort":SORTS[sort_choice.selected]}):
		waiting = false
		sort_choice.disabled = false
		detail_title.text = "연결 오류 · 다시 검색해 주세요."

func _process(delta: float) -> void:
	if action_waiting:
		action_elapsed += delta
		var result_path = folder.path_join("journal_action_result.json")
		if FileAccess.file_exists(result_path):
			var result = host.read_bridge_json(result_path)
			if result is Dictionary and result.get("nonce","")==host.state.get("nonce","") and int(result.get("serial",0))==action_serial:
				action_waiting = false
				feedback.text = String(result.get("message",""))+("  ·  +%d EXP" % int(result.get("xp",0)) if int(result.get("xp",0))>0 else "")+("  ·  레벨 UP!" if result.get("level_up",false) else "")
				if result.get("life_form",false):
					if result.get("ok",false):
						life_form.reset()
						query("")
					else:
						life_form.finish_error(feedback.text)
					return
				if result.get("activity",false):
					if result.get("ok",false):
						activity_view.show_receipt(result)
						query("")
					else:
						activity_view.finish_error(feedback.text)
					return
				if result.get("ok",false) and result.has("receipt"):
					var receipt_image: Texture2D = null
					var im = Image.new()
					var image_name = "receipt-%d.png" % action_serial
					if result.receipt.get("image","")==image_name and FileAccess.file_exists(folder.path_join(image_name)) and im.load(folder.path_join(image_name))==OK:
						receipt_image = ImageTexture.create_from_image(im)
					reader.show_reward(result,receipt_image)
				elif reader.visible:
					if result.get("ok",false):
						reader.reset()
					else:
						reader.finish_error(feedback.text)
						if result.get("managed",false):
							return
				query(detail_key)
				return
		if action_elapsed > 10.0:
			action_waiting = false
			feedback.text = "응답 지연 · 저장 상태를 다시 확인합니다."
			if reader.visible:reader.finish_error(feedback.text)
			if activity_view.visible:activity_view.finish_error(feedback.text)
			if life_form.visible:life_form.finish_error(feedback.text)
			query(detail_key)
		return
	if not waiting:
		return
	wait_time += delta
	if wait_time > 10.0:
		waiting = false
		sort_choice.disabled = false
		detail_title.text = "응답 지연 · 다시 검색해 주세요."
		return
	var path = folder.path_join("journal_result.json")
	if not FileAccess.file_exists(path):
		return
	var parsed = host.read_bridge_json(path)
	if not parsed is Dictionary or parsed.get("nonce","") != host.state.get("nonce","") or int(parsed.get("serial",0)) != serial or parsed.get("section","") != section:
		return
	waiting = false
	loaded = parsed
	sort_choice.disabled = false
	render()
	if not expected_search_key.is_empty():
		if detail_key!=expected_search_key:feedback.text = "검색한 기록이 변경되었거나 삭제되었습니다."
		expected_search_key = ""
	if quick_create:
		quick_create = false
		manage()
	if not deferred_search.is_empty():
		search.text = deferred_search
		deferred_search = ""
		do_search()

func render() -> void:
	if section=="archive":
		archive_view.render(loaded.archive)
		return
	favorite_button.visible=loaded.get("detail",{}).has("favorite")
	favorite_button.disabled=false
	favorite_button.text="★" if loaded.get("detail",{}).get("favorite",false) else "☆"
	favorite_button.tooltip_text="즐겨찾기 해제" if favorite_button.text=="★" else "즐겨찾기 추가"
	page = int(loaded.page)
	pages = int(loaded.pages)
	count.text = "%d개" % int(loaded.total)
	var progress: Dictionary = loaded.get("summary",{})
	page_label.text = "%d / %d 페이지" % [page+1,pages]
	if not progress.is_empty():
		var amount = "%d/%d" % [int(progress.get("done",0)),int(progress.get("target",0))] if int(progress.get("target",0))>0 else str(int(progress.get("done",0)))
		page_label.text = String(progress.get("label",""))+" "+amount+"  ·  "+page_label.text
	prev.disabled = page==0
	next.disabled = page+1>=pages
	var detail: Dictionary = loaded.detail
	detail_key = String(detail.get("key",""))
	var im = Image.new()
	var atlas: Texture2D = null
	if im.load(folder.path_join("journal-art.png")) == OK:
		atlas = ImageTexture.create_from_image(im)
	for i in range(cards.size()):
		cards[i].visible = i < loaded.cards.size()
		if not cards[i].visible:
			continue
		var item: Dictionary = loaded.cards[i]
		titles[i].text = item.title
		tags[i].text = item.date if section in ["inbox","review"] else (item.tag+" · "+item.date.substr(5) if section=="activity" else item.tag)
		ability_bars[i].visible = item.has("ability")
		if item.has("ability"):
			ability_bars[i].value = int(item.ability.progress)
			ability_bars[i].add_theme_stylebox_override("fill",host.style(Color(item.ability.color),Color(item.ability.color),3))
		badges[i].text = "✓ 전시 선택" if museum_selected.has(item.key) else item.status
		cards[i].tooltip_text = item.title
		cards[i].add_theme_stylebox_override("normal",host.style(Color("#2c3f51") if item.key==detail_key else Color("#1b2939"),GOLD if item.key==detail_key else EDGE,8))
		pictures[i].texture = null
		if atlas != null:
			var t = AtlasTexture.new()
			t.atlas = atlas
			t.region = Rect2(0,i*72,128,72)
			pictures[i].texture = t
	detail_title.text = String(detail.get("title",EMPTY[SECTIONS.find(section)]))
	detail_meta.text = String(detail.get("tag",""))+"  "+String(detail.get("date",""))
	body.text = String(detail.get("status",""))+"\n\n"+String(detail.get("body","")) if not detail.is_empty() else "새 기록을 작성하거나 다른 메뉴에서 탐험을 이어가세요."
	body.scroll_to_line(0)
	open_button.disabled = detail_key.is_empty()
	open_button.text = "기능 열기" if section=="features" else "기존 상세 / 관리"
	var readable = section in ["daily","library","collection","review"] and not detail.is_empty()
	manage_button.text = "새 활동 기록  +" if section=="activity" else "전체 메뉴 / 새 기록"
	manage_button.disabled = false
	if loaded.get("new_form") is Dictionary:
		manage_button.text = String(loaded.new_form.label)+" 추가  +"
	if section=="profile":
		manage_button.text = "기존 프로필 / 성장 지표"
	if section=="activity":
		open_button.disabled = false
		open_button.text = "기존 활동 달력 / 관리"
		page_label.text = "%d일 · 연속 %d일 · %d/%d 페이지" % [int(progress.get("done",0)),int(progress.get("streak",0)),page+1,pages]
	if section=="character":
		page_label.text = "%s · 총 %dP" % [String(progress.get("label","")),int(progress.get("done",0))]
	action_button.visible = detail.has("action") or readable
	action_button.disabled = not action_button.visible
	action_button.text = ("전시품 감상" if section=="collection" else ("편지 열기" if section=="review" else "지식 탐험 · 자세히 읽기")) if readable else String(detail.get("action_label",""))
	if section=="activity" and not detail.is_empty():
		action_button.show()
		action_button.disabled = false
		action_button.text = "활동 수정 / 삭제"
	elif section=="character":
		action_button.show()
		action_button.disabled = false
		action_button.text = "현실 활동 기록하기"
	if detail.has("life_form"):
		action_button.show()
		action_button.disabled = false
		action_button.text = "수정 / 삭제" if detail.life_form.can_delete else "수정"
	if detail.has("world_action"):
		action_button.show()
		action_button.disabled = false
		action_button.text = String(detail.world_label)
	if section=="companion" and detail.has("life_form"):
		open_button.text = "동행 이름 수정"
	if section=="daily_event" and detail.has("jump"):
		open_button.text = "기록하러 가기"
	if section=="map":
		action_button.show()
		action_button.disabled = detail_key.is_empty()
		action_button.text = "이 분야의 지식 탐험"
		open_button.text = "지식 연결 실험실"
	if section in ["map","connection_graph"]:
		manage_button.text = "별자리 지도 열기"
	if section=="connection_graph":
		action_button.show()
		action_button.disabled = false
		action_button.text = "연결 실험실"
	if section=="discoveries":
		action_button.show()
		action_button.disabled = false
		action_button.text = "마을 탐험하기"
	if section in ["life_museum","proof"]:
		action_button.show()
		action_button.disabled = not detail.get("selectable",false)
		action_button.text = "전시 선택 해제" if museum_selected.has(detail_key) else "전시에 선택"
		manage_button.text = "선택한 기록 관람  (%d)" % museum_selected.size()
		manage_button.disabled = museum_selected.is_empty()
		open_button.text = "기존 전시 / 상세 관리"
	if not action_button.visible:
		body.size.y = 257
	else:
		body.size.y = 210

func select_card(i: int) -> void:
	if not waiting and not action_waiting and i < loaded.get("cards",[]).size():
		query(String(loaded.cards[i].key))

func open_record(key: String) -> void:
	if waiting or action_waiting:
		return
	if section=="features" and key in ["decor","wardrobe","room_gallery"]:
		host.show_studio(key)
		return
	if section=="features" and key=="gift":
		switch_section("inbox")
		return
	if section=="features" and key in SECTIONS:
		switch_section(key)
		return
	if section=="features" and key=="settings":
		host.show_settings()
		return
	if section=="map" and not key.is_empty():
		switch_section("connections")
		return
	if section=="daily_event" and not key.is_empty() and loaded.detail.has("jump"):
		switch_section("daily" if loaded.detail.jump=="learn" else String(loaded.detail.jump))
		return
	if section=="companion" and not key.is_empty() and loaded.detail.has("life_form"):
		life_form.show_form(loaded.detail.life_form)
		return
	if host.write_message("journal_open",{"protocol":1,"nonce":host.state.get("nonce",""),"section":section,"key":key}):
		host.pending = true
		open_button.disabled = true
		manage_button.disabled = true

func manage() -> void:
	if waiting or action_waiting:return
	if section in ["map","connection_graph"]:
		if not loaded.get("graph",{}).is_empty():sky_view.enter(loaded.graph)
	elif section in ["life_museum","proof"]:
		museum_view.enter(museum_selected.values())
	elif section=="activity":
		activity_view.show_form({},String(loaded.get("day","")))
	elif loaded.get("new_form") is Dictionary:
		life_form.show_form(loaded.new_form)
	else:
		open_record("")

func activate() -> void:
	if waiting or action_waiting:
		return
	if section in ["life_museum","proof"]:
		if museum_selected.has(detail_key):museum_selected.erase(detail_key)
		elif loaded.detail.get("selectable",false):museum_selected[detail_key]=loaded.detail.duplicate(true)
		render()
		return
	if section=="map":
		var category = detail_key
		switch_section("library")
		deferred_search = "category:"+category
		return
	if section=="connection_graph":
		switch_section("connections")
		return
	if section=="discoveries":
		host.close_journal()
		host.show_village()
		return
	if loaded.get("detail",{}).has("world_action"):
		send_world()
		return
	if loaded.get("detail",{}).has("life_form"):
		life_form.show_form(loaded.detail.life_form)
		return
	if section=="activity" and loaded.get("detail",{}).has("activity"):
		activity_view.show_form(loaded.detail.activity,String(loaded.day))
		return
	if section=="character":
		switch_section("activity")
		return
	if section in ["daily","library","collection","review"] and not detail_key.is_empty():
		open_reader()
		return
	if not loaded.get("detail",{}).has("action"):
		return
	if loaded.detail.get("action")=="growth" and int(loaded.detail.get("expected",0))==1:
		confirmation.popup_centered()
	else:
		send_action()

func send_action(override_action: String = "") -> void:
	if waiting or action_waiting or not loaded.get("detail",{}).has("action"):
		return
	if reader.visible and reader.mode=="read" and reader.record.get("key","") != detail_key:
		return
	var d: Dictionary = loaded.detail
	var verb = override_action if not override_action.is_empty() else String(d.action)
	if verb=="review":
		return
	action_serial += 1
	if host.write_message("journal_action",{"protocol":1,"nonce":host.state.get("nonce",""),"day":loaded.get("day",""),"section":section,"key":detail_key,"action":verb,"expected":int(d.expected),"serial":action_serial}):
		action_waiting = true
		action_elapsed = 0.0
		action_button.disabled = true
		prev.disabled = true
		next.disabled = true
		feedback.text = "기록 저장 중…"
		if reader.visible:reader.set_busy()

func open_reader() -> void:
	if waiting or action_waiting or detail_key.is_empty():
		return
	var texture: Texture2D = null
	for i in range(loaded.get("cards",[]).size()):
		if loaded.cards[i].key==detail_key:
			texture = pictures[i].texture
			break
	reader.show_record(section,loaded.detail,texture)

func send_edit(operation: String, revision: String, title_value: String, body_value: String, personal_value: String) -> void:
	if waiting or action_waiting or not loaded.get("detail",{}).has("edit") or detail_key != reader.record.get("key",""):
		return
	action_serial += 1
	var request = {"protocol":1,"nonce":host.state.get("nonce",""),"day":loaded.get("day",""),"section":section,"key":detail_key,"operation":operation,"revision":revision,"title":title_value,"body":body_value,"personal":personal_value,"serial":action_serial}
	if JSON.stringify(request).to_utf8_buffer().size()>220000:
		reader.finish_error("내용이 너무 깁니다. 기존 상세 화면에서 수정해 주세요.")
		return
	if host.write_message("journal_edit",request):
		action_waiting = true
		action_elapsed = 0.0
		reader.set_busy()
	else:
		reader.finish_error("저장 요청 실패 · 다시 시도해 주세요.")

func send_activity(op: String, record: Dictionary, record_day: String, category: String, title_value: String, minutes_value: String, km: String, note: String) -> void:
	if waiting or action_waiting or section!="activity":return
	var req = {"protocol":1,"nonce":host.state.get("nonce",""),"section":"activity","day":loaded.get("day",""),"serial":action_serial+1,"operation":op,"key":record.get("id",""),"revision":record.get("revision",""),"record_day":record_day,"category":category,"title":title_value,"minutes":minutes_value,"km":km,"note":note}
	if JSON.stringify(req).to_utf8_buffer().size()>16000:
		activity_view.finish_error("입력 내용이 너무 깁니다.")
		return
	if host.write_message("journal_activity",req):
		action_serial += 1
		action_waiting = true
		action_elapsed = 0.0
		activity_view.set_busy(true)
	else:
		activity_view.finish_error("저장 요청 실패 · 다시 시도해 주세요.")

func send_life(op: String, data: Dictionary, values: Dictionary) -> void:
	if waiting or action_waiting:return
	var req = {"protocol":1,"nonce":host.state.get("nonce",""),"section":section,"day":loaded.get("day",""),"serial":action_serial+1,"operation":op,"key":data.get("key",""),"revision":data.get("revision",""),"values":values}
	if JSON.stringify(req).to_utf8_buffer().size()>220000:
		life_form.finish_error("입력 내용이 너무 깁니다. 기존 상세 화면에서 수정해 주세요.")
		return
	if host.write_message("journal_life",req):
		action_serial += 1
		action_waiting = true
		action_elapsed = 0.0
		life_form.set_busy(true)
	else:
		life_form.finish_error("저장 요청 실패 · 다시 시도해 주세요.")

func send_world() -> void:
	if waiting or action_waiting:return
	var d: Dictionary = loaded.detail
	if host.write_message("world_action",{"protocol":1,"nonce":host.state.get("nonce",""),"day":loaded.day,"section":section,"key":detail_key,"action":d.world_action,"serial":action_serial+1}):
		action_serial += 1
		action_waiting = true
		action_elapsed = 0.0
		action_button.disabled = true
		feedback.text = "기록 저장 중…"

func set_favorite() -> void:
	if waiting or action_waiting or not loaded.get("detail",{}).has("favorite"):return
	action_serial+=1
	if host.write_message("journal_action",{"protocol":1,"nonce":host.state.get("nonce",""),"day":loaded.get("day",""),"section":section,"key":detail_key,"action":"favorite_set","expected":0 if loaded.detail.favorite else 1,"serial":action_serial}):
		action_waiting=true
		action_elapsed=0.0
		favorite_button.disabled=true
		feedback.text="즐겨찾기 저장 중…"

func open_archive_record(target:String,key:String) -> void:
	if waiting or action_waiting or target not in SECTIONS:return
	archive_view.reset()
	section=target
	search.clear()
	sort_choice.select(0)
	page=0
	expected_search_key=key
	query(key)
