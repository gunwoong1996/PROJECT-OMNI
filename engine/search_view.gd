extends Control
var host
var input: LineEdit
var scope: OptionButton
var results: ItemList
var status: Label
var open_button: Button
var rows: Array = []
var serial = 0
var waiting = false
var age = 0.0
const KEYS = ["all","library","collection","notes","activity","honor","timeline","philosophy","journey","skills","connections"]

func initialize(owner) -> void:
	host = owner
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	host.text_label(self,Rect2(28,20,760,45),"통합 검색",32,host.INK,host.heading_font)
	host.journal_view.button(self,Rect2(932,28,160,38),"돌아가기 · Esc",func():host.close_search())
	input = LineEdit.new()
	input.placeholder_text = "지식, 소장품, 생각, 활동, 업적 등 검색"
	input.max_length = 100
	input.add_theme_font_override("font",host.native_font)
	input.add_theme_font_size_override("font_size",19)
	input.add_theme_stylebox_override("normal",host.style(Color("#192737"),host.EDGE))
	host.place(input,self,Rect2(28,86,690,46))
	input.text_submitted.connect(func(_term):submit())
	scope = OptionButton.new()
	for label in ["전체 기록","백과사전","소장품","생각 기록","활동 기록","명예의 전당","인생 연대기","나의 철학","목표","스킬","지식 연결"]:scope.add_item(label)
	host.place(scope,self,Rect2(730,86,220,46))
	scope.item_selected.connect(func(_index):submit())
	host.journal_view.button(self,Rect2(962,86,130,46),"검색",submit,true)
	status = host.text_label(self,Rect2(28,143,1064,32),"",16,host.GOLD)
	results = ItemList.new()
	results.add_theme_font_override("font",host.native_font)
	results.add_theme_font_size_override("font_size",19)
	results.add_theme_constant_override("v_separation",15)
	results.add_theme_stylebox_override("panel",host.style(Color("#172232"),host.EDGE,8))
	host.place(results,self,Rect2(28,187,1064,456))
	results.item_activated.connect(func(_i):open_selected())
	results.item_selected.connect(func(_i):open_button.disabled=false)
	open_button = host.journal_view.button(self,Rect2(832,657,260,42),"선택한 기록 열기",open_selected,true)
	hide()
	set_process(false)

func enter(term: String = "") -> void:
	waiting = false
	rows.clear()
	results.clear()
	open_button.disabled = true
	input.text = term
	scope.select(0)
	status.text = "검색어를 입력하세요. 기록은 외부로 전송되지 않습니다."
	show()
	set_process(true)
	input.grab_focus()
	if not term.strip_edges().is_empty():submit()

func leave() -> void:
	waiting = false
	rows.clear()
	results.clear()
	input.clear()
	hide()
	set_process(false)

func submit() -> void:
	rows.clear()
	results.clear()
	open_button.disabled = true
	waiting = false
	if input.text.strip_edges().is_empty():
		status.text = "검색어를 입력하세요."
		return
	serial += 1
	age = 0.0
	waiting = host.write_message("search_query",{"protocol":1,"nonce":host.state.get("nonce",""),"section":"features","term":input.text,"scope":KEYS[scope.selected],"serial":serial})
	status.text = "기록 검색 중…" if waiting else "검색 요청 실패 · 다시 시도하세요."

func _process(delta: float) -> void:
	if not waiting:return
	age += delta
	if age>10.0:
		waiting=false
		status.text="응답 지연 · 다시 검색해 주세요."
		return
	if not FileAccess.file_exists(host.folder.path_join("search_result.json")):return
	var result = host.read_bridge_json(host.folder.path_join("search_result.json"))
	if not result is Dictionary or result.get("nonce","")!=host.state.get("nonce","") or int(result.get("serial",0))!=serial:return
	waiting=false
	rows=result.get("rows",[])
	var total=int(result.get("total",0))
	status.text = ("총 %d개 · 상위 %d개 표시" % [total,rows.size()]) if total>rows.size() else "%d개 검색 결과" % total
	for r in rows:results.add_item("%s  ·  %s    |    %s" % [r.label,r.title,r.date])
	if not rows.is_empty():
		results.select(0)
		open_button.disabled=false

func open_selected() -> void:
	var selection=results.get_selected_items()
	if waiting or selection.is_empty():return
	var r: Dictionary=rows[selection[0]]
	host.open_search_record(String(r.section),String(r.key))
