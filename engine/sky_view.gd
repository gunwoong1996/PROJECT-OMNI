extends Control
var journal
var host
var graph: Dictionary = {}
var dots: Array[Vector2] = []
var nodes: Array[Button] = []

func initialize(owner) -> void:
	journal = owner
	host = owner.host
	# The opaque background is drawn behind the actual clickable planets.
	host.text_label(self,Rect2(30,20,850,46),"지식 우주 · 나의 별자리",30,journal.GOLD,host.heading_font)
	host.text_label(self,Rect2(30,72,850,35),"별을 선택해 학습한 지식을 탐험하세요. 연결선은 직접 만든 지식 연결입니다.",16,journal.MUTED)
	journal.button(self,Rect2(930,35,160,40),"수첩으로",close)
	journal.button(self,Rect2(850,657,240,42),"연결 실험실",func():close();journal.switch_section("connections"),true)
	for i in range(8):
		var angle = -PI/2.0+TAU*i/8.0
		dots.append(Vector2(560,375)+Vector2(cos(angle)*360,sin(angle)*215))
		var b = journal.button(self,Rect2(dots[i]-Vector2(82,32),Vector2(164,64)),"",func():choose(i))
		nodes.append(b)
	hide()

func enter(data: Dictionary) -> void:
	graph = data
	for i in range(nodes.size()):
		var n: Dictionary = graph.nodes[i]
		nodes[i].text = String(n.name)+"\n"+str(int(n.count))+"개"
	queue_redraw()
	show()

func _draw() -> void:
	draw_rect(Rect2(0,0,1120,720),Color("#101923"))
	for i in range(100):
		draw_circle(Vector2((i*137+33)%1120,(i*73+99)%720),1.0,Color("#41556e"))
	if graph.is_empty():return
	var names: Array = []
	for n in graph.nodes:names.append(n.name)
	for edge in graph.edges:
		var a = names.find(edge.a)
		var b = names.find(edge.b)
		if a>=0 and b>=0:
			draw_line(dots[a],dots[b],Color("#d8bd82"),minf(2+edge.count,7),true)
			draw_circle((dots[a]+dots[b])/2.0,5,Color("#f2d9a0"))
	for i in range(dots.size()):
		draw_circle(dots[i],42,Color("#334a5e"))
		draw_arc(dots[i],49,0,TAU,48,Color("#b89b67"),2,true)

func choose(i: int) -> void:
	var cat = String(graph.nodes[i].name)
	close()
	journal.switch_section("library")
	journal.deferred_search = "category:"+cat

func close() -> void:
	hide()
