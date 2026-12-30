extends Control
const INK=Color("#f3e8d6")
const MUTED=Color("#aab9c9")
const GOLD=Color("#e2bd7c")
const EDGE=Color("#39495b")
const COLORS=[Color("#1c2b37"),Color("#33544f"),Color("#48776a"),Color("#76a78b"),Color("#afd19f")]
var journal
var host
var data: Dictionary={}
var cells: Array[Button]=[]
var heat: Array[Button]=[]
var metrics: Array[Label]=[]
var category_labels: Array[Label]=[]
var category_bars: Array[ProgressBar]=[]
var month_label: Label
var right_title: Label
var list: ItemList
var page_label: Label
var previous: Button
var following: Button
var pprev: Button
var pnext: Button
var fav: Button
var open_btn: Button
var selected=""
var favorites=false
var row_page=0

func initialize(parent) -> void:
	journal=parent
	host=parent.host
	var background=ColorRect.new()
	background.color=Color("#101923")
	host.place(background,self,Rect2(0,0,1064,476))
	for i in range(4):
		var box=host.block(self,Rect2(i*267,0,258,66))
		host.text_label(box,Rect2(12,5,234,22),["이번 달 기록일","학습 지식","생각 기록","활동 시간"][i],14,MUTED)
		metrics.append(host.text_label(box,Rect2(12,25,234,35),"—",25,GOLD,host.strong_font))
	var calendar=host.block(self,Rect2(0,76,505,310))
	month_label=host.text_label(calendar,Rect2(82,5,341,33),"",20,INK,host.strong_font)
	month_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	previous=journal.button(calendar,Rect2(12,8,58,30),"◀",func():navigate(String(data.get("prev",""))))
	following=journal.button(calendar,Rect2(435,8,58,30),"▶",func():navigate(String(data.get("next",""))))
	for i in range(7):
		var l=host.text_label(calendar,Rect2(12+i*70,43,65,19),["월","화","수","목","금","토","일"][i],13,MUTED)
		l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	for i in range(42):
		var b=journal.button(calendar,Rect2(12+(i%7)*70,65+int(i/7.0)*39,65,35),"",func():pick_cell(i))
		b.add_theme_font_size_override("font_size",13)
		cells.append(b)
	var trend=host.block(self,Rect2(0,396,505,80))
	host.text_label(trend,Rect2(12,3,481,22),"최근 84일 · 기록 히트맵",16,INK,host.strong_font)
	for i in range(84):
		var b=journal.button(trend,Rect2(12+(i%28)*17,27+int(i/28.0)*14,14,12),"",func():pick_heat(i))
		heat.append(b)
	host.text_label(trend,Rect2(325,3,170,22),"연함 → 진함: 기록 수",11,MUTED)
	var stats=host.block(self,Rect2(515,314,549,162))
	host.text_label(stats,Rect2(12,5,525,23),"활동 분야별 시간",16,INK,host.strong_font)
	for i in range(7):
		var l=host.text_label(stats,Rect2(12,29+i*18,148,18),"",12,INK)
		category_labels.append(l)
		var bar=ProgressBar.new()
		bar.show_percentage=false
		bar.add_theme_stylebox_override("fill",host.style(Color("#6a9d83"),Color("#6a9d83"),3))
		bar.add_theme_stylebox_override("background",host.style(Color("#1c2b37"),EDGE,3))
		host.place(bar,stats,Rect2(165,33+i*18,366,9))
		category_bars.append(bar)
	# A scrollable record list, with direct navigation to each original.
	var records_panel=host.block(self,Rect2(515,76,549,228))
	right_title=host.text_label(records_panel,Rect2(12,5,320,26),"",15,INK,host.strong_font)
	fav=journal.button(records_panel,Rect2(355,5,182,29),"★ 즐겨찾기",toggle_favorites)
	pprev=journal.button(records_panel,Rect2(12,188,46,28),"◀",func():change_page(-1))
	pnext=journal.button(records_panel,Rect2(107,188,46,28),"▶",func():change_page(1))
	page_label=host.text_label(records_panel,Rect2(62,188,42,28),"",12,MUTED)
	page_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	list=ItemList.new()
	list.add_theme_font_override("font",host.native_font)
	list.add_theme_font_size_override("font_size",14)
	list.add_theme_color_override("font_color",INK)
	list.add_theme_stylebox_override("panel",host.style(Color("#172232"),EDGE,6))
	host.place(list,records_panel,Rect2(12,42,525,137))
	list.item_activated.connect(func(i):open_row(i))
	open_btn=journal.button(records_panel,Rect2(323,187,214,31),"선택한 기록 열기",open_selected)
	hide()

func reset() -> void:
	selected=""
	favorites=false
	row_page=0
	data={}
	hide()

func pick_cell(i:int) -> void:
	if i<data.get("cells",[]).size():navigate(String(data.cells[i].date))

func pick_heat(i:int) -> void:
	if i<data.get("heat",[]).size():navigate(String(data.heat[i].date))

func navigate(d:String) -> void:
	if d.is_empty() or journal.waiting:return
	selected=d
	favorites=false
	row_page=0
	journal.query(d)

func toggle_favorites() -> void:
	if journal.waiting:return
	favorites=not favorites
	row_page=0
	journal.query(selected)

func change_page(step:int) -> void:
	if journal.waiting:return
	row_page=maxi(0,row_page+step)
	journal.query(selected)

func open_selected() -> void:
	var indices=list.get_selected_items()
	if not indices.is_empty():open_row(indices[0])

func open_row(i:int) -> void:
	if journal.waiting or i<0 or i>=data.get("rows",[]).size():return
	var r=data.rows[i]
	journal.open_archive_record(String(r.section),String(r.key))

func style_count(b:Button,n:int,current:bool=false) -> void:
	b.add_theme_stylebox_override("normal",host.style(COLORS[mini(n,4)],GOLD if current else EDGE,4))
	b.add_theme_stylebox_override("hover",host.style(COLORS[mini(n,4)],GOLD,4))

func render(projection:Dictionary) -> void:
	data=projection
	selected=String(data.selected)
	row_page=int(data.page)
	favorites=bool(data.favorites)
	metrics[0].text="%d일"%int(data.days)
	metrics[1].text="%d개"%int(data.learn)
	metrics[2].text="%d개"%int(data.notes)
	metrics[3].text="%d시간 %02d분"%[int(int(data.minutes)/60.0),int(data.minutes)%60]
	month_label.text=String(data.month)
	previous.disabled=String(data.prev).is_empty()
	following.disabled=String(data.next).is_empty()
	for i in range(cells.size()):
		var c=data.cells[i]
		var d=String(c.date)
		cells[i].text=("%d  ·  %d"%[int(d.substr(8,2)),int(c.count)] if int(c.count)>0 else d.substr(8,2)) if not d.is_empty() else ""
		cells[i].disabled=d.is_empty() or bool(c.future)
		cells[i].tooltip_text=d+" · "+str(int(c.count))+"개 기록"
		style_count(cells[i],int(c.count),d==selected)
	for i in range(heat.size()):
		heat[i].visible=i<data.heat.size()
		if not heat[i].visible:continue
		var c=data.heat[i]
		heat[i].tooltip_text=String(c.date)+" · "+str(int(c.count))+"개 기록"
		style_count(heat[i],int(c.count),String(c.date)==selected)
	var top=1
	for c in data.categories:top=maxi(top,int(c.minutes))
	for i in range(category_labels.size()):
		var c=data.categories[i]
		category_labels[i].text=String(c.name)+" · "+str(int(c.minutes))+"분"
		category_bars[i].max_value=top
		category_bars[i].value=int(c.minutes)
	right_title.text=("즐겨찾기" if favorites else selected)+"  ·  %d개"%int(data.total)
	fav.text="달력 기록" if favorites else "★ 즐겨찾기"
	list.clear()
	for r in data.rows:list.add_item(String(r.tag)+"  |  "+String(r.title))
	if list.item_count>0:list.select(0)
	open_btn.disabled=list.item_count==0
	page_label.text="%d/%d"%[row_page+1,int(data.pages)]
	pprev.disabled=row_page==0
	pnext.disabled=row_page+1>=int(data.pages)
	show()
