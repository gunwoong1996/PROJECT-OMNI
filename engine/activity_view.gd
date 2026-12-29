extends Control
# An explicit journal form, followed by the actual derived ability changes.
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const EDGE = Color("#39495b")
const CATEGORIES = ["운동","공부","독서","업무","창작","생활","기타"]
var journal
var host
var form: Panel
var receipt: Panel
var heading: Label
var day_input: LineEdit
var category: OptionButton
var title_input: LineEdit
var minutes: LineEdit
var distance: LineEdit
var note: TextEdit
var rule: Label
var message: Label
var save_button: Button
var delete_button: Button
var back: Button
var confirm: ConfirmationDialog
var receipt_title: Label
var receipt_score: Label
var receipt_rows: Array[Label] = []
var record: Dictionary = {}
var mode = ""

func initialize(owner_journal) -> void:
	journal = owner_journal
	host = journal.host
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	heading = host.text_label(self,Rect2(28,23,800,45),"현실의 발자취",30,INK,host.heading_font)
	back = journal.button(self,Rect2(932,28,160,38),"수첩으로  ·  Esc",close)
	form = host.block(self,Rect2(28,90,1064,560))
	host.text_label(form,Rect2(24,14,1016,28),"현실에서 실천한 활동을 직접 기록하세요.",18,GOLD,host.strong_font)
	host.text_label(form,Rect2(24,57,485,22),"활동 날짜 (YYYY-MM-DD)",15,MUTED)
	day_input = field(form,Rect2(24,83,485,40),10)
	host.text_label(form,Rect2(535,57,505,22),"분야",15,MUTED)
	category = OptionButton.new()
	category.add_theme_font_override("font",host.native_font)
	category.add_theme_font_size_override("font_size",16)
	category.add_theme_color_override("font_color",INK)
	category.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
	for c in CATEGORIES:category.add_item(c)
	host.place(category,form,Rect2(535,83,505,40))
	category.item_selected.connect(func(_idx):update_rule())
	host.text_label(form,Rect2(24,137,1016,22),"활동 이름",15,MUTED)
	title_input = field(form,Rect2(24,163,1016,40),100)
	title_input.placeholder_text = "예: 도림천 러닝, 파이썬 공부, 책 읽기"
	host.text_label(form,Rect2(24,218,485,22),"소요 시간 (분 · 선택)",15,MUTED)
	minutes = field(form,Rect2(24,244,485,40),8)
	minutes.placeholder_text = "0 ~ 1440"
	host.text_label(form,Rect2(535,218,505,22),"운동 거리 (km · 선택)",15,MUTED)
	distance = field(form,Rect2(535,244,505,40),12)
	distance.placeholder_text = "0 ~ 1000"
	rule = host.text_label(form,Rect2(24,294,1016,30),"",15,GOLD,host.strong_font)
	host.text_label(form,Rect2(24,333,1016,22),"메모 (선택 · 500자)",15,MUTED)
	note = TextEdit.new()
	note.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	note.add_theme_font_override("font",host.native_font)
	note.add_theme_font_size_override("font_size",16)
	note.add_theme_color_override("font_color",INK)
	note.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
	host.place(note,form,Rect2(24,359,1016,125))
	delete_button = journal.button(form,Rect2(24,505,170,40),"활동 삭제",func():confirm.popup_centered())
	journal.button(form,Rect2(645,505,175,40),"취소",close)
	save_button = journal.button(form,Rect2(840,505,200,40),"활동 저장",func():submit("edit" if record.has("id") else "create"),true)
	message = host.text_label(self,Rect2(28,665,1064,36),"",16,GOLD,host.strong_font)
	confirm = ConfirmationDialog.new()
	confirm.title = "활동 삭제"
	confirm.dialog_text = "이 활동을 삭제할까요?\n연결된 능력치는 실제 남은 기록에 맞춰 다시 계산됩니다."
	confirm.ok_button_text = "삭제"
	confirm.cancel_button_text = "취소"
	add_child(confirm)
	confirm.confirmed.connect(func():submit("delete"))
	receipt = host.block(self,Rect2(28,90,1064,560))
	var rt = host.text_label(receipt,Rect2(28,20,1008,49),"현실의 기록이 성장으로",30,GOLD,host.heading_font)
	rt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	receipt_title = host.text_label(receipt,Rect2(38,82,988,64),"",24,INK,host.heading_font)
	receipt_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	receipt_title.max_lines_visible = 2
	receipt_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for i in range(6):
		var l = host.text_label(receipt,Rect2(220,159+i*43,624,39),"",20,INK,host.strong_font)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		receipt_rows.append(l)
	receipt_score = host.text_label(receipt,Rect2(38,426,988,45),"",20,GOLD,host.strong_font)
	receipt_score.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	journal.button(receipt,Rect2(240,505,280,40),"활동 기록으로",close)
	journal.button(receipt,Rect2(545,505,280,40),"능력치 확인",open_character,true)
	hide()

func field(parent: Control, rect: Rect2, length: int) -> LineEdit:
	var e = LineEdit.new()
	e.max_length = length
	e.add_theme_font_override("font",host.native_font)
	e.add_theme_font_size_override("font_size",16)
	e.add_theme_color_override("font_color",INK)
	e.add_theme_stylebox_override("normal",host.style(Color("#192737"),EDGE))
	host.place(e,parent,rect)
	return e

func update_rule() -> void:
	var idx = category.selected
	distance.editable = idx==0
	rule.text = ["체력 · 운동 10분 또는 1km당 1P (하루 중 큰 값)","지성 · 공부·독서 15분당 1P","지성 · 공부·독서 15분당 1P","기술 · 업무·창작 30분당 1P","기술 · 업무·창작 30분당 1P","실행 · 생활·기타 30분당 1P","실행 · 생활·기타 30분당 1P"][idx] + "  ·  활동일당 성실 3P"

func show_form(data: Dictionary, today: String) -> void:
	record = data.duplicate()
	mode = "form"
	heading.text = "활동 수정" if data.has("id") else "오늘의 현실 활동"
	day_input.text = String(data.get("day",today))
	category.select(max(0,CATEGORIES.find(data.get("category","운동"))))
	title_input.text = String(data.get("title",""))
	minutes.text = str(int(data.get("minutes",0))) if data.has("id") else ""
	distance.text = str(float(data.get("km",0))) if data.has("id") else ""
	note.text = String(data.get("note",""))
	update_rule()
	delete_button.visible = data.has("id")
	receipt.hide()
	form.show()
	message.text = ""
	set_busy(false)
	show()

func submit(op: String) -> void:
	if journal.waiting or journal.action_waiting:return
	journal.send_activity(op,record,day_input.text,CATEGORIES[category.selected],title_input.text,minutes.text,distance.text if category.selected==0 else "",note.text)

func set_busy(busy: bool) -> void:
	back.disabled = busy
	save_button.disabled = busy
	delete_button.disabled = busy
	if busy:message.text = "기록 저장 중…"

func finish_error(text: String) -> void:
	set_busy(false)
	message.text = text

func show_receipt(result: Dictionary) -> void:
	var data: Dictionary = result.activity_receipt
	mode = "receipt"
	heading.text = String(result.message)
	form.hide()
	receipt.show()
	set_busy(false)
	message.text = "실제 자기 기록 기반 능력치 · 기존 EXP는 변하지 않습니다."
	receipt_title.text = String(data.title)
	var changes: Array = data.changes
	for i in range(receipt_rows.size()):
		var l = receipt_rows[i]
		l.visible = i<changes.size()
		if l.visible:
			var c: Dictionary = changes[i]
			l.text = "%s  %+dP   ·   Lv. %d%s" % [c.title,int(c.delta),int(c.level),"  레벨 UP!" if int(c.level_change)>0 else ""]
			l.add_theme_color_override("font_color",Color(c.color))
	if changes.is_empty():
		receipt_rows[0].show()
		receipt_rows[0].text = "기록을 남겼어요 · 이번 능력치 변화 없음"
		receipt_rows[0].add_theme_color_override("font_color",MUTED)
	receipt_score.text = "%s  ·  총 %dP (%+dP)%s" % [data.rank,int(data.total),int(data.delta),"  ·  등급 변경" if data.rank_changed else ""]
	show()

func close() -> void:
	if journal.action_waiting:return
	hide()
	mode = ""
	confirm.hide()

func open_character() -> void:
	if journal.waiting or journal.action_waiting:return
	close()
	journal.switch_section("character")

func reset() -> void:
	hide()
	mode = ""
	confirm.hide()
