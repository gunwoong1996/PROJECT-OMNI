extends Control
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const EDGE = Color("#39495b")
const TABS = ["decor","wardrobe","room_gallery"]
const SHELVES = [146,190,231,284,326]
var host
var folder = ""
var tab = "decor"
var loaded: Dictionary = {}
var serial = 0
var action_serial = 0
var waiting = false
var action_waiting = false
var elapsed = 0.0
var selected = 0
var page = 0
var slot_index = 0
var title: Label
var subtitle: Label
var next_label: Label
var progress: ProgressBar
var preview: TextureRect
var outline: Panel
var hint: Label
var message: Label
var tabs: Array[Button] = []
var rows: Array[Button] = []
var icons: Array[TextureRect] = []
var names: Array[Label] = []
var statuses: Array[Label] = []
var detail: Label
var primary: Button
var shelf: OptionButton
var align: OptionButton
var move: Button
var items_panel: Panel
var gallery_panel: Panel
var slot: OptionButton
var honor: OptionButton
var honor_page: Label
var prev: Button
var next: Button
var slot_detail: Label
var exhibit: Button
var clear: Button
var legacy: Button
var back: Button

func button(parent: Control, rect: Rect2, text: String, callback: Callable, accent = false) -> Button:
	return host.journal_view.button(parent,rect,text,callback,accent)

func label(parent: Control, rect: Rect2, text: String, px = 15, color = INK) -> Label:
	return host.text_label(parent,rect,text,px,color)

func choice(parent: Control, rect: Rect2) -> OptionButton:
	var b = OptionButton.new()
	b.add_theme_font_override("font",host.native_font)
	b.add_theme_font_size_override("font_size",15)
	b.add_theme_stylebox_override("normal",host.style(Color("#253549"),EDGE))
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	host.place(b,parent,rect)
	return b

func initialize(parent_host, path: String) -> void:
	host = parent_host
	folder = path
	var bg = ColorRect.new()
	bg.color = Color("#101923")
	host.place(bg,self,Rect2(0,0,1120,720))
	title = host.text_label(self,Rect2(28,16,820,46),"나의 서재 · 성장 공방",30,INK,host.heading_font)
	back = button(self,Rect2(932,22,160,37),"돌아가기  ·  Esc",func():host.close_studio())
	for i in range(TABS.size()):
		tabs.append(button(self,Rect2(28+i*218,76,210,40),["책장 장식","탐험 의상","업적 전시실"][i],func():switch_tab(TABS[i])))
	subtitle = host.text_label(self,Rect2(690,76,402,40),"",15,GOLD,host.strong_font)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var left = host.block(self,Rect2(28,136,660,510))
	preview = TextureRect.new()
	preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	preview.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preview.mouse_filter = Control.MOUSE_FILTER_STOP
	host.place(preview,left,Rect2(12,12,636,424))
	preview.gui_input.connect(on_preview)
	outline = Panel.new()
	outline.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var edge = host.style(Color(0,0,0,0),GOLD,2)
	edge.set_border_width_all(2)
	outline.add_theme_stylebox_override("panel",edge)
	preview.add_child(outline)
	outline.hide()
	hint = label(left,Rect2(14,442,632,22),"",14,MUTED)
	next_label = host.text_label(left,Rect2(14,468,632,22),"",14,GOLD,host.strong_font)
	progress = ProgressBar.new()
	progress.show_percentage = false
	progress.add_theme_stylebox_override("background",host.style(Color("#101923"),EDGE,3))
	progress.add_theme_stylebox_override("fill",host.style(GOLD,GOLD,3))
	host.place(progress,left,Rect2(14,494,632,7))
	items_panel = host.block(self,Rect2(704,136,388,510))
	for i in range(6):
		var row = button(items_panel,Rect2(12,12+i*55,364,51),"",func():select_item(i))
		rows.append(row)
		var icon = TextureRect.new()
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		host.place(icon,row,Rect2(6,3,45,45))
		icons.append(icon)
		names.append(host.text_label(row,Rect2(59,2,296,24),"",16,INK,host.strong_font))
		statuses.append(label(row,Rect2(59,26,296,22),"",13,MUTED))
	detail = label(items_panel,Rect2(14,344,360,28),"",14,MUTED)
	primary = button(items_panel,Rect2(12,377,364,36),"",apply_item,true)
	shelf = choice(items_panel,Rect2(12,422,170,34))
	for i in range(5):shelf.add_item("%d번째 선반" % (i+1))
	align = choice(items_panel,Rect2(190,422,186,34))
	for v in ["왼쪽","가운데","오른쪽"]:align.add_item(v)
	move = button(items_panel,Rect2(12,465,364,34),"선반 위치 저장",move_selected)
	gallery_panel = host.block(self,Rect2(704,136,388,510))
	label(gallery_panel,Rect2(16,15,356,28),"실제 달성한 업적을 전시하세요",17,GOLD)
	label(gallery_panel,Rect2(16,60,356,24),"전시 공간",14,MUTED)
	slot = choice(gallery_panel,Rect2(16,88,356,38))
	slot.item_selected.connect(func(i):slot_index=i;render_slot())
	slot_detail = label(gallery_panel,Rect2(16,137,356,30),"",15,INK)
	label(gallery_panel,Rect2(16,187,356,24),"나의 업적 선택",14,MUTED)
	honor = choice(gallery_panel,Rect2(16,215,356,39))
	honor.item_selected.connect(func(_i):update_gallery_buttons())
	prev = button(gallery_panel,Rect2(16,267,92,32),"이전",func():page-=1;query())
	next = button(gallery_panel,Rect2(280,267,92,32),"다음",func():page+=1;query())
	honor_page = label(gallery_panel,Rect2(112,267,164,32),"",13,MUTED)
	honor_page.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	exhibit = button(gallery_panel,Rect2(16,326,356,42),"전시하기",apply_exhibit,true)
	clear = button(gallery_panel,Rect2(16,378,356,37),"전시 해제",func():send("clear","",0,0,slot_index,""))
	button(gallery_panel,Rect2(16,454,356,38),"명예의 전당 열기",func():host.studio_to_journal("honor"))
	message = host.text_label(self,Rect2(28,665,800,35),"",15,GOLD,host.strong_font)
	legacy = button(self,Rect2(884,665,208,35),"기존 상세 / 관리",func():host.send_page(tab))
	hide()
	set_process(false)

func enter(target: String) -> void:
	show()
	set_process(true)
	switch_tab(target if target in TABS else "decor")

func leave() -> void:
	hide()
	waiting = false
	loaded = {}
	set_process(false)

func switch_tab(target: String) -> void:
	if waiting or action_waiting:return
	tab = target
	selected = 0
	page = 0
	slot_index = 0
	message.text = ""
	query()

func query() -> void:
	serial += 1
	waiting = true
	elapsed = 0.0
	outline.hide()
	set_enabled(false)
	if not host.write_message("studio_query",{"protocol":1,"nonce":host.state.get("nonce",""),"tab":tab,"serial":serial,"page":page}):
		waiting = false
		message.text = "연결 오류 · 다시 열어 주세요."
		set_enabled(true)

func set_enabled(enabled: bool) -> void:
	for b in tabs:b.disabled = not enabled
	back.disabled = action_waiting
	legacy.disabled = not enabled
	for b in rows:b.disabled = not enabled
	for b in [primary,move,exhibit,clear,prev,next]:b.disabled = not enabled
	for b in [shelf,align,slot,honor]:b.disabled = not enabled

func _process(delta: float) -> void:
	if not waiting and not action_waiting:return
	elapsed += delta
	if elapsed>10:
		waiting = false
		action_waiting = false
		message.text = "응답 지연 · 저장 상태를 다시 확인해 주세요."
		set_enabled(true)
		return
	if action_waiting:
		var res = host.read_bridge_json(folder.path_join("studio_action_result.json"))
		if not res is Dictionary or res.get("nonce","")!=host.state.get("nonce","") or int(res.get("serial",0))!=action_serial:return
		action_waiting = false
		message.text = String(res.get("message",""))
		query()
		return
	var res = host.read_bridge_json(folder.path_join("studio_result.json"))
	if not res is Dictionary or res.get("nonce","")!=host.state.get("nonce","") or int(res.get("serial",0))!=serial or res.get("tab","")!=tab:return
	var im = Image.new()
	if im.load(folder.path_join("studio-preview.png"))!=OK:return
	var atlas = Image.new()
	if atlas.load(folder.path_join("studio-items.png"))!=OK:return
	preview.texture = ImageTexture.create_from_image(im)
	loaded = res
	waiting = false
	set_enabled(true)
	render(ImageTexture.create_from_image(atlas))

func render(atlas: Texture2D) -> void:
	subtitle.text = "%s  ·  %dP" % [loaded.tier,int(loaded.total)]
	for i in range(tabs.size()):
		tabs[i].add_theme_stylebox_override("normal",host.style(Color("#35485d") if tab==TABS[i] else Color("#253549"),GOLD if tab==TABS[i] else EDGE))
	items_panel.visible = tab!="room_gallery"
	gallery_panel.visible = tab=="room_gallery"
	preview.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if tab=="decor" else Control.CURSOR_ARROW
	var upcoming: Dictionary = {}
	if tab=="room_gallery":
		upcoming = loaded.next_tier
		hint.text = "전시 공간  %d / 6  ·  기존 업적 기록을 참조합니다." % int(loaded.capacity)
		render_gallery()
	else:
		var items: Array = loaded.items
		for i in range(rows.size()):
			rows[i].visible = i<items.size()
			if i>=items.size():continue
			var item: Dictionary = items[i]
			var t = AtlasTexture.new()
			t.atlas = atlas
			t.region = Rect2(0,i*64,64,64)
			icons[i].texture = t
			icons[i].modulate.a = 1.0 if item.unlocked else 0.45
			names[i].text = item.name
			statuses[i].text = ("배치 중" if tab=="decor" else "착용 중") if item.active else ("해금 · %dP" % int(item.threshold) if item.unlocked else "잠김 · %dP 남음" % (int(item.threshold)-int(loaded.total)))
			statuses[i].add_theme_color_override("font_color",GOLD if item.active else MUTED)
			if not item.unlocked and upcoming.is_empty():upcoming=item
		hint.text = "해금 %d / 6 · 배치 %d / 3  ·  선반 위치를 선택해 저장" % [int(loaded.unlocked),int(loaded.placed)] if tab=="decor" else "마을 탐험 아바타에 적용 · 서재 원본과 기본 외형 유지"
		select_item(clampi(selected,0,items.size()-1))
	if upcoming.is_empty():
		next_label.text = "모든 보상 해금 완료"
		progress.max_value = 1
		progress.value = 1
	else:
		var goal = int(upcoming.threshold)
		next_label.text = "다음 해금  ·  %s  ·  %dP 남음" % [upcoming.name,max(0,goal-int(loaded.total))]
		progress.max_value = max(1,goal)
		progress.value = int(loaded.total)

func select_item(i: int) -> void:
	if waiting or action_waiting or tab=="room_gallery" or i>=loaded.get("items",[]).size():return
	selected = i
	var item: Dictionary = loaded.items[i]
	for j in range(rows.size()):
		rows[j].add_theme_stylebox_override("normal",host.style(Color("#35485d") if j==i else Color("#253549"),GOLD if j==i else EDGE))
	detail.text = String(item.description)
	primary.text = ("배치 해제" if item.active else "서재에 배치") if tab=="decor" else ("착용 중" if item.active else "이 의상 착용")
	primary.disabled = not item.unlocked or (tab=="wardrobe" and item.active)
	var movable = tab=="decor" and item.active
	for b in [shelf,align,move]:
		b.visible = tab=="decor"
		b.disabled = not movable
	outline.visible = movable
	if movable:
		var xy = loaded.positions.get(item.key,[187,146])
		shelf.select(max(0,SHELVES.find(int(xy[1]))))
		align.select(0 if int(xy[0])<174 else (2 if int(xy[0])>200 else 1))
		outline.position = Vector2(float(xy[0])-21,float(xy[1])-42)*636.0/768.0
		outline.size = Vector2(42,42)*636.0/768.0

func apply_item() -> void:
	if waiting or action_waiting or loaded.get("items",[]).is_empty():return
	var item: Dictionary = loaded.items[selected]
	if not item.unlocked:return
	send(("remove" if item.active else "equip") if tab=="decor" else "outfit",item.key)

func move_selected() -> void:
	if waiting or action_waiting or loaded.get("items",[]).is_empty() or not loaded.items[selected].active:return
	send("move",loaded.items[selected].key,[161,187,213][align.selected],SHELVES[shelf.selected])

func on_preview(event: InputEvent) -> void:
	if tab!="decor" or waiting or action_waiting or not event is InputEventMouseButton or not event.pressed or event.button_index!=MOUSE_BUTTON_LEFT:return
	var point = event.position*768.0/636.0
	for i in range(loaded.get("items",[]).size()):
		var item = loaded.items[i]
		if not item.active:continue
		var xy = loaded.positions.get(item.key,[])
		if xy.size()==2 and abs(point.x-float(xy[0]))<=21 and point.y>=float(xy[1])-42 and point.y<=float(xy[1]):
			select_item(i)
			return

func render_gallery() -> void:
	slot.clear()
	for s in loaded.slots:slot.add_item("전시 %d" % (int(s.index)+1))
	honor.clear()
	for h in loaded.honors:
		honor.add_item(String(h.title).left(28))
		honor.get_popup().set_item_tooltip(honor.item_count-1,String(h.title)+" · "+String(h.day))
	page = int(loaded.page)
	honor_page.text = "%d / %d 페이지" % [page+1,int(loaded.pages)]
	prev.disabled = page==0
	next.disabled = page+1>=int(loaded.pages)
	slot.disabled = slot.item_count==0
	honor.disabled = honor.item_count==0 or slot.item_count==0
	if honor.item_count:honor.select(0)
	if slot.item_count:
		slot_index = clampi(slot_index,0,slot.item_count-1)
		slot.select(slot_index)
	render_slot()

func render_slot() -> void:
	if loaded.get("slots",[]).is_empty():
		slot_detail.text = "120P부터 전시실이 열려요."
	else:
		var current = loaded.slots[slot_index]
		slot_detail.text = "현재 · "+String(current.title)
		slot_detail.tooltip_text = String(current.title)
	update_gallery_buttons()

func update_gallery_buttons() -> void:
	exhibit.disabled = waiting or action_waiting or loaded.get("slots",[]).is_empty() or honor.selected<0
	clear.disabled = waiting or action_waiting or loaded.get("slots",[]).is_empty() or loaded.slots[slot_index].id==""

func apply_exhibit() -> void:
	if exhibit.disabled:return
	send("exhibit","",0,0,slot_index,loaded.honors[honor.selected].id)

func send(op: String,key: String,x: int=0,y: int=0,index: int=0,ident: String="") -> void:
	if waiting or action_waiting or loaded.is_empty():return
	action_serial+=1
	var data = {"protocol":1,"nonce":host.state.get("nonce",""),"serial":action_serial,"tab":tab,"day":loaded.day,"revision":loaded.revision,"operation":op,"key":key,"x":x,"y":y,"slot":index,"honor":ident}
	if host.write_message("studio_action",data):
		action_waiting = true
		elapsed = 0.0
		message.text = "꾸미기 저장 중…"
		set_enabled(false)
	else:message.text = "저장 요청 실패 · 다시 시도해 주세요."
