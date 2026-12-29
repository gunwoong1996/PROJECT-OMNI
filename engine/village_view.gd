extends Control
## Native village rendering, motion and contextual interaction. Python owns records.
const Walker = preload("res://village_walk.gd")
const GOLD = Color("#e2bd7c")
const INK = Color("#f3e8d6")
const MUTED = Color("#aab9c9")
const DARK = Color("#14202d")
const MAP = Rect2(29,99,747.6,558.0)
const SCALE = 1.2
const DIRS = ["down","left","right","up"]

var host: Control
var folder = ""
var data: Dictionary = {}
var meta: Dictionary = {}
var nodes: Dictionary = {}
var walker
var npcs: Array = []
var doors: Array = []
var door_ids: Array = []
var board: Texture2D
var sprites: Texture2D
var revision = -1
var phase = ""
var clock = 0.0
var route_goal = ""
var trail: Array[Vector2] = []
var dog_pos = Vector2.ZERO
var dog_left = false
var dog_moving = false
var talk: Dictionary = {}
var line_idx = 0
var clue_title: Label
var clue_body: Label
var position_text: Label
var dialogue_title: Label
var dialogue_body: Label
var context_text: Label
var date_text: Label
var interact_button: Button
var discover_button: Button
var next_button: Button
var detail_button: Button
var discovery_wait = 0.0
var controls: Array[Button] = []
var marker_style: StyleBoxFlat
var demo_move = false

func initialize(parent: Control, path: String) -> void:
	host = parent
	folder = path
	marker_style = host.style(Color("#192736"),GOLD,4)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	set_process(false)
	host.text_label(self,Rect2(28,15,520,27),"✦  PROJECT : OMNI",18,GOLD,host.strong_font)
	host.text_label(self,Rect2(28,44,500,45),"별빛 마을",32,INK,host.heading_font)
	date_text = host.text_label(self,Rect2(564,49,527,32),"",16,MUTED)
	button(self,Rect2(300,48,150,34),"모험 수첩",func(): host.request_page("journal"))
	date_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	position_text = host.text_label(self,Rect2(550,15,540,26),"길을 따라 탐험",15,GOLD)
	position_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var hud = host.block(self,Rect2(794,96,298,564))
	host.text_label(hud,Rect2(16,11,266,30),"오늘의 단서",23,GOLD,host.heading_font)
	clue_title = host.text_label(hud,Rect2(16,44,266,25),"발견 대기",15,INK,host.strong_font)
	clue_body = wrapped(hud,Rect2(16,72,266,62),"",15,MUTED)
	discover_button = button(hud,Rect2(16,137,266,34),"F  ·  발견하기",discover,true)
	host.text_label(hud,Rect2(16,184,266,30),"마을 탐험",22,GOLD,host.heading_font)
	for i in range(6):
		var item = ["home","world_library","world_observatory","world_training","world_museum","world_archive"][i]
		var title = ["서재","대도서관","천문대","훈련장","박물관","인생 기록관"][i]
		button(hud,Rect2(16+(i%2)*135,222+int(i/2.0)*39,131,35),title,func(): travel(item))
	interact_button = button(hud,Rect2(16,344,266,37),"E  ·  입장 / 대화",interact,true)
	dialogue_title = host.text_label(hud,Rect2(16,395,266,26),"마을 주민",17,GOLD,host.strong_font)
	dialogue_body = wrapped(hud,Rect2(16,424,266,70),"주민에게 다가가 이야기할 수 있어요.",15,INK)
	next_button = button(hud,Rect2(16,503,130,36),"다음 이야기",next_line)
	detail_button = button(hud,Rect2(152,503,130,36),"동행",open_details)
	context_text = host.text_label(self,Rect2(29,672,437,30),"WASD · 클릭 이동  |  E 입장/대화  |  F 발견",14,MUTED)
	button(self,Rect2(468,674,118,32),"모험 일지",func(): host.request_page("adventure"))
	button(self,Rect2(594,674,118,32),"발견 도감",func(): host.request_page("discoveries"))
	button(self,Rect2(718,674,118,32),"오늘의 사건",func(): host.request_page("daily_event"))
	button(self,Rect2(842,674,118,32),"계절 축제",func(): host.request_page("festivals"))
	button(self,Rect2(966,674,126,32),"기존 마을로",func(): host.send_page("world_map"))
	next_button.disabled = true
	hide()

func wrapped(parent: Control, rect: Rect2, value: String, font_size: int, color: Color) -> Label:
	var lab = host.text_label(parent,rect,value,font_size,color)
	lab.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lab.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	lab.max_lines_visible = 3
	return lab

func button(parent: Control, rect: Rect2, title: String, callback: Callable, accent := false) -> Button:
	var b = Button.new()
	b.text = title
	b.add_theme_font_override("font",host.strong_font)
	b.add_theme_font_size_override("font_size",15)
	b.add_theme_color_override("font_color",DARK if accent else INK)
	b.add_theme_color_override("font_hover_color",DARK)
	b.add_theme_color_override("font_pressed_color",DARK)
	b.add_theme_color_override("font_disabled_color",MUTED)
	b.add_theme_stylebox_override("normal",host.style(GOLD if accent else Color("#253549"),GOLD if accent else Color("#39495b")))
	b.add_theme_stylebox_override("hover",host.style(Color("#f0d4a2"),GOLD))
	b.add_theme_stylebox_override("pressed",host.style(Color("#c9a461"),GOLD))
	b.add_theme_stylebox_override("disabled",host.style(Color("#202a38")))
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.pressed.connect(callback)
	host.place(b,parent,rect)
	controls.append(b)
	return b

func load_texture(name: String) -> Texture2D:
	var im = Image.new()
	if im.load(folder.path_join(name+".png")) != OK:
		return null
	return ImageTexture.create_from_image(im)

func sync_state(state: Dictionary) -> bool:
	var fresh: Dictionary = state.get("village",{})
	if fresh.is_empty():
		return false
	var rev = int(state.get("village_revision",-1))
	if rev != revision:
		var new_board = load_texture("village")
		var new_sprites = load_texture("village-sprites")
		if new_board == null or new_sprites == null:
			return false
		board = new_board
		sprites = new_sprites
		revision = rev
	var reset_npcs = phase != state.get("phase","")
	phase = String(state.get("phase",""))
	data = state
	meta = fresh
	if walker == null:
		for key in fresh.nodes:
			var p = fresh.nodes[key]
			nodes[key] = Vector2(float(p[0]),float(p[1]))
		doors = fresh.doors
		for door in doors:
			door_ids.append(door.key)
		walker = Walker.new(nodes,fresh.lanes,String(fresh.start))
		trail.append(walker.pos())
		dog_pos = walker.pos()
		reset_npcs = true
	if reset_npcs:
		npcs.clear()
		for g in fresh.guides:
			npcs.append({"guide":g,"walker":Walker.new(nodes,fresh.lanes,g.route[0]),"leg":0,"pause":2.0+npcs.size()*0.7})
	else:
		for i in range(npcs.size()):
			npcs[i].guide = fresh.guides[i]
		if not talk.is_empty():
			for g in fresh.guides:
				if g.key == talk.key:
					talk = g
					break
	var d: Dictionary = fresh.discovery
	clue_title.text = "발견 완료 · "+String(d.title) if d.found else ("발견을 도감에 기록 중…" if discovery_wait>0 else "마을 어딘가에 숨겨진 발견")
	clue_body.text = "발견 도감에 등록되었어요." if d.found else String(d.clue)
	date_text.text = "%s  ·  %s  ·  %s" % [state.get("day",""),state.get("season",""),phase]
	if d.found:
		discovery_wait = 0.0
	refresh_actions()
	queue_redraw()
	return true

func enter() -> void:
	if walker == null:
		return
	show()
	grab_focus()
	set_process(true)
	queue_redraw()

func leave() -> void:
	if walker != null:
		walker.cancel()
	set_process(false)
	hide()

func map_point(p: Vector2) -> Vector2:
	return MAP.position+p*SCALE

func door_name(key: String) -> String:
	for d in doors:
		if d.key == key:
			return d.title
	if key in ["central","fountain_s","fountain_sw","fountain_w","fountain_se"]:
		return "분수 광장"
	if key in ["west_bridge","bridge_w","bridge","bridge_e","crossing"]:
		return "별빛 다리"
	if key in ["south","south_turn","village_gate"]:
		return "마을 입구"
	if key in ["north_fork","north_trail","north_turn","hill_turn"]:
		return "북쪽 산책길"
	if key in ["east_turn","east_lane","museum_lane"]:
		return "동쪽 산책길"
	if key in ["home_lane","archive_lane","archive_turn"]:
		return "강변 오솔길"
	return "마을 오솔길"

func near_door() -> String:
	var key: String = walker.nearest(walker.pos(),door_ids)
	return key if not key.is_empty() and walker.pos().distance_to(nodes[key])<=24 else ""

func near_npc() -> int:
	var index = -1
	var best = 23.0
	for i in range(npcs.size()):
		var distance: float = walker.pos().distance_to(npcs[i].walker.pos())
		if distance < best:
			best = distance
			index = i
	return index

func near_discovery() -> bool:
	var d: Dictionary = meta.discovery
	return not d.found and nodes.has(d.node) and walker.pos().distance_to(nodes[d.node])<=float(d.reach)

func travel(key: String) -> void:
	if host.pending or walker == null:
		return
	route_goal = key
	if walker.go(key):
		position_text.text = door_name(key)+" 방향으로 이동"
	grab_focus()

func interact() -> void:
	if walker == null or host.pending:
		return
	var key = near_door()
	if key == "home":
		host.show_room()
	elif not key.is_empty():
		host.request_page(key)
	elif near_npc()>=0:
		start_talk(near_npc())

func start_talk(index: int) -> void:
	talk = npcs[index].guide
	line_idx = 0
	walker.cancel()
	route_goal = ""
	update_talk()
	grab_focus()

func update_talk() -> void:
	if talk.is_empty():
		return
	dialogue_title.text = "%s · %s" % [talk.name,talk.routine]
	dialogue_body.text = talk.dialogue[line_idx % talk.dialogue.size()]
	next_button.disabled = false
	detail_button.text = "주민 상세"

func next_line() -> void:
	if not talk.is_empty():
		line_idx += 1
		update_talk()

func open_details() -> void:
	host.request_page(String(talk.get("key","companion")))

func discover() -> void:
	if walker == null or not near_discovery() or discovery_wait>0.0 or host.pending:
		return
	var pos: Vector2 = walker.pos()
	var payload = {"protocol":1,"nonce":data.nonce,"day":data.day,"position":[pos.x,pos.y]}
	if host.write_message("discovery",payload):
		discovery_wait = 3.0
		clue_title.text = "발견을 도감에 기록 중…"

func refresh_actions() -> void:
	if walker == null:
		return
	var door = near_door()
	var npc = near_npc()
	interact_button.disabled = host.pending or (door.is_empty() and npc<0)
	interact_button.text = "E  ·  "+door_name(door)+" 입장" if not door.is_empty() else ("E  ·  "+String(npcs[npc].guide.name)+" 대화" if npc>=0 else "E  ·  가까이 다가가세요")
	discover_button.disabled = host.pending or not near_discovery() or discovery_wait>0.0
	discover_button.text = "오늘 발견 완료" if meta.discovery.found else "F  ·  발견하기"
	if walker.automatic and not route_goal.is_empty():
		position_text.text = door_name(route_goal)+" · 이동 중"
	elif not door.is_empty():
		position_text.text = door_name(door)+" · 입장 가능"
	elif npc>=0:
		position_text.text = String(npcs[npc].guide.name)+" · 대화 가능"
	else:
		position_text.text = "별빛 마을 탐험 중" if walker.moving else "길을 따라 탐험"

func _input(event: InputEvent) -> void:
	if not visible or host.pending:
		return
	if event is InputEventKey and event.physical_keycode in [KEY_W,KEY_A,KEY_S,KEY_D,KEY_UP,KEY_DOWN,KEY_LEFT,KEY_RIGHT]:
		get_viewport().set_input_as_handled()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_E:
			interact()
		elif event.physical_keycode == KEY_F:
			discover()
		elif event.physical_keycode == KEY_ESCAPE:
			if walker != null:
				walker.cancel()
				route_goal = ""
			host.show_room()
		else:
			return
		get_viewport().set_input_as_handled()

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT and event.pressed and MAP.has_point(event.position) and walker != null:
		var pos = (event.position-MAP.position)/SCALE
		for door in doors:
			if door_box(door).has_point(event.position):
				travel(door.key)
				accept_event()
				return
		var d: Dictionary = meta.discovery
		if not d.found and nodes.has(d.node) and walker.pos().distance_to(nodes[d.node])<=float(d.visible_radius) and pos.distance_to(nodes[d.node]+Vector2(12,-10))<16:
			if near_discovery():
				discover()
			else:
				travel(d.node)
		elif pos.distance_to(dog_pos)<22:
			host.request_page("companion")
		else:
			for i in range(npcs.size()):
				if pos.distance_to(npcs[i].walker.pos()+Vector2(0,-16))<20:
					start_talk(i)
					return
			var key: String = walker.nearest(pos)
			if pos.distance_to(nodes[key])<=48:
				travel(key)
		accept_event()

func _process(delta: float) -> void:
	if walker == null or host.pending:
		return
	var focused = get_window().has_focus() or demo_move
	var direction = Vector2.ZERO
	if focused:
		direction.x = float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))-float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT))
		direction.y = float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN))-float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP))
	if direction != Vector2.ZERO:
		route_goal = ""
	if focused or not walker.automatic:
		walker.step(delta,direction)
	if bool(data.get("animation",false)):
		clock += delta
		for npc in npcs:
			if npc.walker.automatic:
				npc.walker.step(delta,Vector2.ZERO,31.2)
				if not npc.walker.automatic:
					npc.pause = 3.0
			else:
				npc.pause -= delta
				if npc.pause <= 0.0:
					npc.leg = 1-int(npc.leg)
					npc.walker.go(npc.guide.route[npc.leg])
	update_dog()
	discovery_wait = maxf(0.0,discovery_wait-delta)
	refresh_actions()
	queue_redraw()

func update_dog() -> void:
	var pos: Vector2 = walker.pos()
	if trail.is_empty() or trail[-1].distance_to(pos)>=1.5:
		trail.append(pos)
		if trail.size()>80:
			trail.pop_front()
	var remaining = 27.0
	var goal = trail[0]
	for i in range(trail.size()-1,0,-1):
		var a = trail[i]
		var b = trail[i-1]
		var distance = a.distance_to(b)
		if distance>=remaining:
			goal = a.move_toward(b,remaining)
			break
		remaining -= distance
	dog_moving = dog_pos.distance_to(goal)>0.25
	if absf(goal.x-dog_pos.x)>0.2:
		dog_left = goal.x<dog_pos.x
	dog_pos = goal

func draw_actor(w, row: int, shift := Vector2.ZERO) -> void:
	var frame = 1+int(w.walked/8.0)%2 if w.moving else 0
	var cell = DIRS.find(w.facing)*3+frame
	var p = map_point(w.pos()+shift)
	var size = Vector2(24,32)*1.4
	draw_texture_rect_region(sprites,Rect2(p-Vector2(size.x/2,size.y),size),Rect2(cell*32,row*32,24,32))

func door_box(door: Dictionary) -> Rect2:
	var point = map_point(nodes[door.key])
	var width = host.strong_font.get_string_size(String(door.title),HORIZONTAL_ALIGNMENT_LEFT,-1,13).x+14
	return Rect2(point-Vector2(width/2,58),Vector2(width,22))

func _draw() -> void:
	draw_rect(Rect2(0,0,1120,720),Color("#0e1520"))
	draw_rect(MAP.grow(3),Color("#39495b"))
	if board == null or walker == null:
		return
	draw_texture_rect(board,MAP,false)
	var animated = bool(data.get("animation",false))
	if animated:
		for i in range(8):
			var k = fmod(clock*(9+i%2*2)+i*17,86)
			var p = map_point(Vector2(302+i*11+sin(k*0.08+i)*9,179+k))
			draw_rect(Rect2(p,Vector2(2,2)),Color(1,0.86,0.64,0.58))
		for i in range(4):
			var k = fmod(clock*11+i*23,86)
			var p = map_point(Vector2(351+k*1.55,391+k*0.50))
			draw_line(p,p+Vector2(6,0),Color(0.72,0.88,0.96,0.65),1.5)
	if meta.weather in ["rain","snow","fog"]:
		for i in range(36 if meta.weather=="rain" else (24 if meta.weather=="snow" else 5)):
			var x = fposmod(float(i*139)+clock*(4 if meta.weather=="snow" else -18),623.0)
			var y = fposmod(float(i*83)+clock*(12 if meta.weather=="snow" else 105),465.0)
			if x>620 or y>457 or (meta.weather=="fog" and x>585):
				continue
			var p = map_point(Vector2(x,y))
			if meta.weather=="snow":
				draw_rect(Rect2(p,Vector2(2,2)),Color(0.95,0.96,1.0,0.69))
			elif meta.weather=="rain":
				draw_line(p,p+Vector2(1,7),Color(0.73,0.87,1.0,0.56),1.0)
			else:
				draw_line(p,p+Vector2(38,0),Color(0.82,0.86,0.93,0.20),1.5)
	for door in doors:
		var point = map_point(nodes[door.key])
		var label = String(door.title)
		var box = door_box(door)
		draw_style_box(marker_style,box)
		draw_string(host.strong_font,box.position+Vector2(7,16),label,HORIZONTAL_ALIGNMENT_LEFT,-1,13,INK)
		draw_circle(point,4.0,GOLD)
	if walker.automatic and nodes.has(route_goal):
		var point: Vector2 = walker.pos()
		var upcoming: Array = []
		if not walker.target.is_empty():
			upcoming.append(walker.target)
		upcoming.append_array(walker.route)
		for key in upcoming:
			var finish: Vector2 = nodes[key]
			var length = point.distance_to(finish)
			var count = int(length/10)
			for i in range(count):
				draw_circle(map_point(point.lerp(finish,float(i)/maxf(count,1))),1.7,Color(1.0,0.87,0.60,0.65))
			point = finish
		var p = map_point(nodes[route_goal])
		draw_arc(p,9.0,0,TAU,24,GOLD,2.0,true)
	var d: Dictionary = meta.discovery
	if not d.found and nodes.has(d.node) and walker.pos().distance_to(nodes[d.node])<=float(d.visible_radius):
		var point = map_point(nodes[d.node]+Vector2(12,-10))
		var radius = 7.0+(sin(clock*4.0)+1.0)*1.5
		draw_colored_polygon(PackedVector2Array([point+Vector2(0,-radius),point+Vector2(radius,0),point+Vector2(0,radius),point+Vector2(-radius,0)]),Color("#ffe8a6"))
		draw_arc(point,radius+4,0,TAU,20,GOLD,1.0,true)
	var dog_shift = Vector2(-19,0) if dog_pos.distance_to(walker.pos())<3 else Vector2.ZERO
	var dog_frame = 1+int(walker.walked/8.0)%2 if dog_moving else int(clock*3)%3
	var dog_row = 2 if dog_moving else (1 if phase=="밤" else 0)
	var dp = map_point(dog_pos+dog_shift)
	var dest = Rect2(dp-Vector2(20,29),Vector2(40,30))
	# Mirroring via transform keeps the original pixel sprite and transparent edges.
	if dog_left:
		draw_set_transform(dp,0,Vector2(-1,1))
		draw_texture_rect_region(sprites,Rect2(Vector2(-20,-29),Vector2(40,30)),Rect2((dog_row*3+dog_frame)*32,32,32,24))
		draw_set_transform(Vector2.ZERO)
	else:
		draw_texture_rect_region(sprites,dest,Rect2((dog_row*3+dog_frame)*32,32,32,24))
	var actors: Array = [{"w":walker,"row":0}]
	for i in range(npcs.size()):
		actors.append({"w":npcs[i].walker,"row":i+2})
	actors.sort_custom(func(a,b): return a.w.pos().y<b.w.pos().y)
	for actor in actors:
		draw_actor(actor.w,actor.row)
		if actor.row!=0:
			var p = map_point(actor.w.pos())-Vector2(0,51)
			draw_circle(p,7.0,DARK)
			draw_string(host.strong_font,p+Vector2(-2,4),"!",HORIZONTAL_ALIGNMENT_LEFT,-1,12,GOLD)
