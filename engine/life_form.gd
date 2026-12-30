extends Control
# Schema-driven personal journal editor. The bridge owns validation and storage.
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const EDGE = Color("#39495b")
var journal
var host
var heading: Label
var hint: Label
var message: Label
var back: Button
var save_button: Button
var delete_button: Button
var scroll: ScrollContainer
var fields: VBoxContainer
var confirm: ConfirmationDialog
var record: Dictionary = {}
var inputs: Dictionary = {}

func initialize(owner_journal) -> void:
	journal = owner_journal
	host = journal.host
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	heading = host.text_label(self,Rect2(28,23,850,48),"나의 기록",30,INK,host.heading_font)
	back = journal.button(self,Rect2(932,28,160,38),"수첩으로  ·  Esc",close)
	var panel = host.block(self,Rect2(28,90,1064,560))
	hint = host.text_label(panel,Rect2(24,10,1016,36),"",16,GOLD,host.strong_font)
	scroll = ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	host.place(scroll,panel,Rect2(24,54,1016,432))
	fields = VBoxContainer.new()
	fields.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	fields.add_theme_constant_override("separation",8)
	scroll.add_child(fields)
	delete_button = journal.button(panel,Rect2(24,501,172,43),"기록 삭제",func():confirm.popup_centered())
	journal.button(panel,Rect2(645,501,175,43),"취소",close)
	save_button = journal.button(panel,Rect2(840,501,200,43),"기록 저장",func():submit("create" if record.get("key","")=="" else "edit"),true)
	message = host.text_label(self,Rect2(28,665,1064,36),"",16,GOLD,host.strong_font)
	confirm = ConfirmationDialog.new()
	confirm.title = "기록 삭제"
	confirm.dialog_text = "선택한 기록을 삭제할까요?\n연결된 기록과 성장 지표에 반영됩니다."
	confirm.ok_button_text = "삭제"
	confirm.cancel_button_text = "취소"
	add_child(confirm)
	confirm.confirmed.connect(func():submit("delete"))
	hide()

func show_form(data: Dictionary) -> void:
	record = data.duplicate(true)
	inputs.clear()
	for child in fields.get_children():
		fields.remove_child(child)
		child.queue_free()
	heading.text = String(data.label)+(" 추가" if data.get("key","")=="" else " 수정")
	var hints = {"notes":"생각을 남기면 5 EXP · 수정이나 삭제로 경험치가 다시 지급되지 않아요.","honor":"실제 달성한 업적을 기록하세요. 사진·증빙 관리는 기존 상세 화면에서 할 수 있어요.","timeline":"실제로 있었던 사건을 기록하세요. 목표·업적은 원본과 자동 연결됩니다.","philosophy":"수정하면 이전 생각이 변화 기록에 남습니다.","journey":"실제 달성한 만큼 진행률을 기록하세요. 100%는 완료로 기록됩니다.","skills":"활동 제목에 검색어가 포함될 때 해당 활동 시간을 자동으로 합산합니다.","profile":"나만의 비공개 프로필 · 저장하면 서재에도 반영됩니다."}
	hint.text = hints.get(journal.section,"")
	for f in data.fields:
		var label = Label.new()
		label.text = String(f.label)
		label.add_theme_font_override("font",host.strong_font)
		label.add_theme_color_override("font_color",MUTED)
		label.add_theme_font_size_override("font_size",15)
		fields.add_child(label)
		var control: Control
		if not f.choices.is_empty():
			var option = OptionButton.new()
			option.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
			for c in f.choices:option.add_item(c)
			option.select(max(0,f.choices.find(data.values[f.key])))
			control = option
		elif f.multiline:
			var area = TextEdit.new()
			area.text = String(data.values[f.key])
			area.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
			area.custom_minimum_size.y = 282 if journal.section=="notes" else 130
			control = area
		else:
			var entry = LineEdit.new()
			entry.text = String(data.values[f.key])
			# Backend validates; never truncate old data automatically.
			control = entry
		control.add_theme_font_override("font",host.native_font)
		control.add_theme_font_size_override("font_size",17)
		control.add_theme_color_override("font_color",INK)
		control.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
		control.custom_minimum_size.y = maxf(control.custom_minimum_size.y,40)
		fields.add_child(control)
		inputs[f.key] = control
		var gap = Control.new()
		gap.custom_minimum_size.y = 6
		fields.add_child(gap)
	delete_button.visible = bool(data.get("can_delete",false))
	message.text = ""
	scroll.scroll_vertical = 0
	set_busy(false)
	show()

func submit(op: String) -> void:
	if journal.waiting or journal.action_waiting:return
	var values = {}
	if op!="delete":
		for k in inputs:
			var node = inputs[k]
			values[k] = node.get_item_text(node.selected) if node is OptionButton else node.text
	journal.send_life(op,record,values)

func set_busy(busy: bool) -> void:
	back.disabled = busy
	save_button.disabled = busy
	delete_button.disabled = busy
	if busy:message.text = "기록 저장 중…"

func finish_error(value: String) -> void:
	set_busy(false)
	message.text = value

func close() -> void:
	if journal.action_waiting:return
	reset()

func reset() -> void:
	hide()
	confirm.hide()
	record = {}
