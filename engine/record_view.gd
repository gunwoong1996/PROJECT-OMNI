extends Control
# Full-screen reading, collection viewing and receipt presentation.
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const EDGE = Color("#39495b")
var journal
var host
var mode = ""
var at_section = ""
var record: Dictionary = {}
var answer_visible = false
var frame: Panel
var heading: Label
var meta: Label
var title: Label
var caption: Label
var art: TextureRect
var prose: RichTextLabel
var primary: Button
var secondary: Button
var edit_button: Button
var delete_button: Button
var legacy: Button
var back: Button
var message: Label
var editor: Panel
var input_title: LineEdit
var input_body: TextEdit
var input_personal: TextEdit
var save_button: Button
var confirm_delete: ConfirmationDialog
var reward_panel: Panel
var reward_art: TextureRect
var reward_heading: Label
var reward_title: Label
var reward_category: Label
var reward_xp: Label
var reward_open: Button
var reward_tween: Tween
var reward_target = ""

func initialize(owner_journal) -> void:
	journal = owner_journal
	host = journal.host
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	heading = host.text_label(self,Rect2(28,23,760,45),"",30,INK,host.heading_font)
	back = journal.button(self,Rect2(932,28,160,38),"수첩으로  ·  Esc",close)
	frame = host.block(self,Rect2(28,90,1064,560),Color("#172232"))
	meta = host.text_label(frame,Rect2(24,16,1016,25),"",15,GOLD,host.strong_font)
	title = host.text_label(frame,Rect2(24,48,1016,76),"",28,INK,host.heading_font)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title.max_lines_visible = 2
	title.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	var art_panel = host.block(frame,Rect2(24,140,305,258),Color("#111a26"))
	art = TextureRect.new()
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	host.place(art,art_panel,Rect2(14,18,277,202))
	caption = host.text_label(art_panel,Rect2(10,221,285,30),"",13,MUTED)
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prose = RichTextLabel.new()
	prose.bbcode_enabled = false
	prose.selection_enabled = true
	prose.add_theme_font_override("normal_font",host.native_font)
	prose.add_theme_font_size_override("normal_font_size",18)
	prose.add_theme_color_override("default_color",INK)
	prose.add_theme_constant_override("line_separation",8)
	host.place(prose,frame,Rect2(352,140,680,320))
	primary = journal.button(frame,Rect2(352,482,330,49),"",primary_action,true)
	secondary = journal.button(frame,Rect2(700,482,332,49),"",secondary_action)
	edit_button = journal.button(frame,Rect2(24,414,146,38),"기록 수정",start_edit)
	delete_button = journal.button(frame,Rect2(183,414,146,38),"기록 삭제",ask_delete)
	legacy = journal.button(frame,Rect2(24,467,305,40),"기존 상세 · 출처",func():journal.open_record(journal.detail_key))
	message = host.text_label(self,Rect2(28,668,1064,33),"",16,GOLD,host.strong_font)
	build_editor()
	build_reward()
	hide()

func build_editor() -> void:
	editor = host.block(self,Rect2(28,90,1064,560),Color("#172232"))
	editor.mouse_filter = Control.MOUSE_FILTER_STOP
	host.text_label(editor,Rect2(24,12,1000,28),"기록 수정",20,GOLD,host.heading_font)
	host.text_label(editor,Rect2(24,47,1000,25),"제목",14,MUTED)
	input_title = LineEdit.new()
	input_title.add_theme_font_override("font",host.native_font)
	host.place(input_title,editor,Rect2(24,74,1016,39))
	host.text_label(editor,Rect2(24,122,1000,24),"본문",14,MUTED)
	input_body = text_edit(editor,Rect2(24,147,1016,224))
	host.text_label(editor,Rect2(24,380,1000,24),"나의 생각 / 기록",14,MUTED)
	input_personal = text_edit(editor,Rect2(24,406,1016,84))
	journal.button(editor,Rect2(24,504,180,40),"취소",cancel_edit)
	save_button = journal.button(editor,Rect2(842,504,198,40),"변경사항 저장",func():send_edit("edit"),true)
	editor.hide()
	confirm_delete = ConfirmationDialog.new()
	confirm_delete.title = "기록 삭제"
	confirm_delete.ok_button_text = "삭제"
	confirm_delete.cancel_button_text = "취소"
	confirm_delete.dialog_text = "선택한 기록을 삭제할까요?\n이미 획득한 경험치는 유지됩니다."
	add_child(confirm_delete)
	confirm_delete.confirmed.connect(func():send_edit("delete"))

func text_edit(parent: Control, rect: Rect2) -> TextEdit:
	var t = TextEdit.new()
	t.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	t.add_theme_font_override("font",host.native_font)
	t.add_theme_font_size_override("font_size",16)
	t.add_theme_color_override("font_color",INK)
	t.add_theme_stylebox_override("normal",host.style(Color("#101923"),EDGE,5))
	host.place(t,parent,rect)
	return t

func build_reward() -> void:
	reward_panel = host.block(self,Rect2(28,90,1064,560),Color("#172232"))
	reward_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	reward_heading = host.text_label(reward_panel,Rect2(40,22,984,48),"",32,GOLD,host.heading_font)
	reward_heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var plaque = host.block(reward_panel,Rect2(342,87,380,245),Color("#111a26"))
	reward_art = TextureRect.new()
	reward_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	reward_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	reward_art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	host.place(reward_art,plaque,Rect2(15,15,350,215))
	reward_category = host.text_label(reward_panel,Rect2(45,344,974,24),"",16,MUTED)
	reward_category.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	reward_title = host.text_label(reward_panel,Rect2(45,375,974,66),"",27,INK,host.heading_font)
	reward_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	reward_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	reward_title.max_lines_visible = 2
	reward_xp = host.text_label(reward_panel,Rect2(45,447,974,38),"",24,GOLD,host.strong_font)
	reward_xp.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	journal.button(reward_panel,Rect2(260,505,255,40),"연출 닫기 · 수첩으로",close)
	reward_open = journal.button(reward_panel,Rect2(549,505,255,40),"보관된 기록 보기",open_reward,true)
	reward_panel.hide()

func show_record(section: String, detail: Dictionary, texture: Texture2D) -> void:
	if detail.is_empty():
		return
	mode = "read"
	at_section = section
	record = detail.duplicate(true)
	answer_visible = false
	heading.text = "기억을 깨우는 편지" if section=="review" else ("소장품 전시" if section=="collection" else "지식 탐험")
	frame.show()
	editor.hide()
	reward_panel.hide()
	back.disabled = false
	message.text = ""
	meta.text = String(detail.get("tag",""))+"  ·  "+String(detail.get("date",""))+"  ·  "+String(detail.get("status",""))
	title.text = String(detail.get("title",""))
	art.texture = texture
	caption.text = "실제 사진이 아닌 픽셀 표현" if section=="collection" else "지식의 주제를 표현한 픽셀 삽화"
	prose.text = String(detail.get("body",""))
	prose.scroll_to_line(0)
	edit_button.disabled = false
	delete_button.disabled = false
	edit_button.visible = detail.has("edit")
	delete_button.visible = detail.has("edit")
	legacy.show()
	primary.visible = section=="review" or detail.has("action")
	primary.disabled = false
	primary.text = "답 확인" if section=="review" else String(detail.get("action_label",""))
	secondary.visible = false
	show()

func primary_action() -> void:
	if journal.action_waiting or journal.waiting:
		return
	if at_section=="review":
		if not answer_visible:
			answer_visible = true
			prose.text = String(record.get("answer",""))
			prose.scroll_to_line(0)
			primary.visible = record.has("action")
			secondary.visible = record.has("action")
			primary.text = "기억했어요  +5 EXP"
			secondary.text = "다시 복습할래요  +5 EXP"
			return
		journal.send_action("review_remembered")
	else:
		journal.send_action()

func secondary_action() -> void:
	if at_section=="review" and answer_visible:
		journal.send_action("review_again")

func start_edit() -> void:
	if journal.action_waiting or not record.has("edit"):
		return
	mode = "edit"
	var data: Dictionary = record.edit
	input_title.text = data.title
	input_body.text = data.body
	input_personal.text = data.personal
	frame.hide()
	editor.show()
	message.text = ""
	save_button.disabled = false

func cancel_edit() -> void:
	if journal.action_waiting:
		return
	mode = "read"
	editor.hide()
	frame.show()
	message.text = ""

func ask_delete() -> void:
	if record.has("edit") and not journal.action_waiting:
		confirm_delete.popup_centered()

func send_edit(operation: String) -> void:
	if journal.action_waiting or not record.has("edit"):
		return
	journal.send_edit(operation,record.edit.revision,input_title.text if operation=="edit" else "",input_body.text if operation=="edit" else "",input_personal.text if operation=="edit" else "")

func set_busy() -> void:
	primary.disabled = true
	secondary.disabled = true
	save_button.disabled = true
	edit_button.disabled = true
	delete_button.disabled = true
	back.disabled = true
	message.text = "기록 저장 중…"

func finish_error(text: String) -> void:
	primary.disabled = false
	secondary.disabled = false
	save_button.disabled = false
	edit_button.disabled = false
	delete_button.disabled = false
	back.disabled = false
	message.text = text

func show_reward(result: Dictionary, texture: Texture2D) -> void:
	var receipt: Dictionary = result.receipt
	mode = "reward"
	heading.text = "모험의 순간"
	frame.hide()
	editor.hide()
	reward_panel.show()
	back.disabled = false
	message.text = ""
	var kind = String(receipt.get("kind",""))
	reward_heading.text = "새로운 소장품 획득" if kind=="gift" else ("기억의 별이 다시 빛납니다" if kind=="review" else "새로운 지식 발견")
	reward_category.text = String(receipt.get("category",""))
	reward_title.text = String(receipt.get("title",""))
	reward_xp.text = "+%d EXP" % int(result.get("xp",0))
	if result.get("level_up",false):
		reward_xp.text += "  ·  레벨 UP!"
	reward_art.texture = texture
	reward_target = "collection" if kind=="gift" else "library"
	reward_open.text = "소장품 전시장 열기" if kind=="gift" else "백과사전 열기"
	show()
	if reward_tween != null and reward_tween.is_running():
		reward_tween.kill()
	reward_panel.modulate.a = 1.0
	if host.state.get("animation",true):
		reward_panel.modulate.a = 0.0
		reward_tween = create_tween()
		reward_tween.tween_property(reward_panel,"modulate:a",1.0,0.45)

func open_reward() -> void:
	if journal.waiting or journal.action_waiting:
		return
	var target = reward_target
	var text = reward_title.text
	close()
	journal.switch_section(target)
	# The section request is already pending. On next selection the record
	# remains accessible via its exact title and the sorted collection.
	journal.deferred_search = text

func close() -> void:
	if journal.action_waiting:
		return
	if mode=="edit":
		cancel_edit()
		return
	hide()
	mode = ""
	confirm_delete.hide()

func reset() -> void:
	hide()
	mode = ""
	editor.hide()
	reward_panel.hide()
	confirm_delete.hide()
