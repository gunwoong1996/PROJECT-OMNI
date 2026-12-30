extends Control
var host
var journal
var items: Array = []
var list: ItemList
var detail: RichTextLabel
var heading: Label
var mode: OptionButton
var dialog: FileDialog
var status: Label
var hidden_nodes: Array[CanvasItem] = []

func initialize(owner) -> void:
	journal = owner
	host = owner.host
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	host.text_label(self,Rect2(30,20,700,30),"✦  PROJECT : OMNI",16,journal.GOLD,host.strong_font)
	heading = host.text_label(self,Rect2(30,56,800,50),"선택한 기록 관람",32,journal.INK,host.heading_font)
	journal.button(self,Rect2(930,55,160,40),"관람 종료",close)
	list = ItemList.new()
	list.add_theme_font_override("font",host.native_font)
	list.add_theme_font_size_override("font_size",18)
	list.add_theme_constant_override("v_separation",12)
	host.place(list,self,Rect2(30,125,340,515))
	list.item_selected.connect(show_item)
	detail = RichTextLabel.new()
	detail.bbcode_enabled = false
	detail.selection_enabled = true
	detail.add_theme_font_override("normal_font",host.native_font)
	detail.add_theme_font_size_override("normal_font_size",19)
	detail.add_theme_constant_override("line_separation",10)
	host.place(detail,self,Rect2(395,126,695,440))
	mode = OptionButton.new()
	mode.add_theme_font_override("font",host.native_font)
	for label in ["인생 포트폴리오","면접용 포트폴리오","소개용 포트폴리오"]:mode.add_item(label)
	host.place(mode,self,Rect2(395,593,250,42))
	journal.button(self,Rect2(660,593,430,42),"선택한 기록만 HTML 저장",func():dialog.popup_centered_ratio(0.7),true)
	status = host.text_label(self,Rect2(30,662,1060,32),"",14,journal.MUTED)
	dialog = FileDialog.new()
	dialog.file_mode = FileDialog.FILE_MODE_SAVE_FILE
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.filters = PackedStringArray(["*.html ; HTML 문서"])
	dialog.current_file = "OMNI-portfolio.html"
	dialog.file_selected.connect(export_html)
	add_child(dialog)
	hide()

func enter(records: Array) -> void:
	items = records.duplicate(true)
	if items.is_empty():return
	list.clear()
	for item in items:list.add_item(String(item.title))
	heading.text = "나의 인생 전시  ·  %d점" % items.size()
	status.text = "선택한 기록만 표시 · 자기 보고 및 게임 기록이며 독립적인 인증이 아닙니다."
	list.select(0)
	show_item(0)
	hidden_nodes.clear()
	for node in journal.get_children():
		if node!=self and node is CanvasItem and node.visible:
			hidden_nodes.append(node)
			node.hide()
	show()
	list.grab_focus()

func show_item(index: int) -> void:
	if index<0 or index>=items.size():return
	var item: Dictionary = items[index]
	detail.text = String(item.tag)+"\n\n"+String(item.title)+"\n\n"+String(item.body)

func escaped(value: String) -> String:
	return value.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;").replace("'","&#39;")

func export_html(path: String) -> void:
	if items.is_empty() or not path.to_lower().ends_with(".html"):return
	var file = FileAccess.open(path,FileAccess.WRITE)
	if file==null:
		status.text = "저장 실패 · 다른 위치를 선택해 주세요."
		return
	var title = escaped(mode.get_item_text(mode.selected))
	var html = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;; base-uri &apos;none&apos;; form-action &apos;none&apos;"><title>'+title+'</title><style>body{background:#f3f0e8;color:#182535;font:16px/1.75 system-ui,sans-serif;margin:32px auto;padding:0 20px;max-width:900px}article{background:white;padding:24px;margin:16px 0;border:1px solid #d8cdb5;border-radius:12px;overflow-wrap:anywhere}p{white-space:pre-wrap}small{color:#88632d}</style></head><body><h1>'+title+'</h1>'
	for item in items:html += '<article><small>'+escaped(String(item.tag))+'</small><h2>'+escaped(String(item.title))+'</h2><p>'+escaped(String(item.body))+'</p></article>'
	html += '<footer>OMNI · 자기 보고 및 게임 기록이며 독립적인 인증이 아닙니다.</footer></body></html>'
	file.store_string(html)
	file.close()
	status.text = "선택한 기록만 로컬 HTML로 저장했습니다."

func close() -> void:
	dialog.hide()
	items.clear()
	list.clear()
	detail.clear()
	hide()
	for node in hidden_nodes:node.show()
	hidden_nodes.clear()
