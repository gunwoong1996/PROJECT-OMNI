"""Native Tk visual skin. No web runtime or external font downloads required."""
from PIL import Image, ImageDraw, ImageTk
from tkinter import font as tkfont

def fonts(root):
    families={x.casefold():x for x in tkfont.families(root)}
    def first(names, fallback):
        return next((families[n.casefold()] for n in names if n.casefold() in families),fallback)
    return (first(("Pretendard","Noto Sans KR","Noto Sans CJK KR","Malgun Gothic","맑은 고딕"),"TkDefaultFont"),
            first(("Pretendard","Inter","Segoe UI","Noto Sans CJK KR","Malgun Gothic"),"TkDefaultFont"))

def mix(a,b,amount):
    def rgb(c):return tuple(int(c[i:i+2],16) for i in (1,3,5))
    return "#"+"".join(f"{round(x+(y-x)*amount):02x}" for x,y in zip(rgb(a),rgb(b)))

def rounded_image(color,radius=8,outline=None):
    # Supersample the small nine-slice UI element for smooth corners.
    image=Image.new("RGBA",(128,128))
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((1,1,126,126),radius=radius*4,fill=color,outline=outline,width=4 if outline else 1)
    return image.resize((32,32),Image.Resampling.LANCZOS)

def style_buttons(root,style,paper,ink,accent,muted,soft,line,night):
    """Keep native ttk semantics (keyboard focus, state and invoke) with new skin."""
    cache=getattr(root,"_omni_button_skins",{})
    key=(paper,ink,accent,muted,soft,line,night)
    if key not in cache:
        index=len(cache)
        names=[];refs=[]
        for variant,normal in (("neutral",soft),("primary",accent)):
            element=f"Omni{index}{variant}.border"
            colors=[normal,mix(normal,ink,.10),mix(normal,ink,.19),mix(paper,soft,.6),normal]
            pics=[ImageTk.PhotoImage(rounded_image(c,8,line if j==4 else None),master=root) for j,c in enumerate(colors)]
            refs.extend(pics)
            style.element_create(element,"image",pics[0],("disabled",pics[3]),("pressed",pics[2]),("active",pics[1]),("focus",pics[4]),border=10,padding=(3,2),sticky="nswe")
            names.append(element)
        cache[key]=(names,refs)
        root._omni_button_skins=cache
    names,_=cache[key]
    for name,element,fg in (("TButton",names[0],ink),("Accent.TButton",names[1],"#1d1a14" if night else "#fffdfa")):
        style.layout(name,[(element,{"sticky":"nswe","children":[("Button.padding",{"sticky":"nswe","children":[("Button.label",{"sticky":"nswe"})]})]})])
        style.configure(name,foreground=fg,anchor="center",relief="flat",borderwidth=0)
        style.map(name,foreground=[("disabled",muted),("!disabled",fg)])

def line_icon(name,color,size=18):
    """A compact original family of consistent outline navigation glyphs."""
    image=Image.new("RGBA",(72,72));d=ImageDraw.Draw(image)
    def line(points):d.line([(round(x*3),round(y*3)) for x,y in points],fill=color,width=5,joint="curve")
    def rect(box,r=0):d.rounded_rectangle(tuple(round(x*3) for x in box),radius=round(r*3),outline=color,width=5)
    def circle(box):d.ellipse(tuple(round(x*3) for x in box),outline=color,width=5)
    if name=="home":
        line([(3,11),(12,3),(21,11)]);line([(5,10),(5,21),(19,21),(19,10)]);line([(10,21),(10,15),(14,15),(14,21)])
    elif name=="profile":
        circle((8,3,16,11));d.rounded_rectangle((12,39,60,65),radius=10,outline=color,width=5)
    elif name=="activity":
        rect((3,5,21,21),2);line([(3,9),(21,9)]);line([(7,2),(7,7)]);line([(17,2),(17,7)]);line([(7,15),(10,18),(17,12)])
    elif name=="skills":
        circle((9,2,15,8));circle((2,16,8,22));circle((16,16,22,22));line([(12,8),(12,12),(5,12),(5,16)]);line([(12,12),(19,12),(19,16)])
    elif name=="honor":
        line([(7,3),(17,3),(17,9),(15,13),(9,13),(7,9),(7,3)]);line([(7,5),(3,5),(3,9),(7,11)]);line([(17,5),(21,5),(21,9),(17,11)]);line([(12,13),(12,19),(7,21),(17,21),(12,19)])
    elif name=="journey":
        line([(4,21),(4,3),(19,3),(15,8),(19,13),(4,13)]);line([(2,21),(6,21)])
    elif name=="philosophy":
        rect((4,3,20,21),2);line([(8,7),(16,7)]);line([(8,11),(16,11)]);line([(8,15),(13,15)])
    elif name=="timeline":
        line([(6,3),(6,21)]);circle((3,4,9,10));circle((3,14,9,20));line([(12,7),(21,7)]);line([(12,17),(21,17)])
    elif name=="proof":
        rect((3,4,21,20),2);circle((6,7,11,12));line([(6,16),(11,16)]);line([(14,9),(18,9)]);line([(14,13),(18,13)])
    elif name=="growth":
        line([(3,20),(8,15),(12,17),(20,6)]);line([(14,6),(20,6),(20,12)])
    elif name=="learn":
        line([(12,3),(14,9),(21,12),(14,14),(12,21),(10,14),(3,12),(10,9),(12,3)])
    elif name=="library":
        rect((4,4,10,20),1);rect((13,4,19,20),1);line([(4,8),(10,8)]);line([(13,8),(19,8)])
    elif name=="map":
        circle((6,6,18,18));line([(3,16),(21,8)]);line([(3,8),(21,16)])
    elif name=="gift":
        rect((4,9,20,21),1);rect((3,6,21,10),1);line([(12,6),(12,21)]);line([(12,6),(7,2),(5,4),(8,6)]);line([(12,6),(17,2),(19,4),(16,6)])
    elif name=="review":
        rect((3,5,21,19),2);line([(4,7),(12,13),(20,7)])
    elif name=="collection":
        for x,y in ((4,4),(14,4),(4,14),(14,14)):rect((x,y,x+6,y+6),1)
    elif name=="notes":
        rect((5,3,19,21),2);line([(8,8),(16,8)]);line([(8,12),(16,12)]);line([(8,16),(13,16)])
    else:
        circle((6,6,18,18));circle((10,10,14,14))
        for p,q in (((12,2),(12,6)),((12,18),(12,22)),((2,12),(6,12)),((18,12),(22,12)),((5,5),(8,8)),((16,16),(19,19)),((5,19),(8,16)),((16,8),(19,5))):line([p,q])
    return image.resize((size,size),Image.Resampling.LANCZOS)

def icon(root,name,color,size=18):
    cache=getattr(root,"_omni_icons",{})
    key=(name,color,size)
    if key not in cache:cache[key]=ImageTk.PhotoImage(line_icon(name,color,size),master=root)
    root._omni_icons=cache
    return cache[key]


def card_corner_images(root,outer,inner,radius=10):
    """Four small anti-aliased masks for native frames; no impact on geometry."""
    cache=getattr(root,"_omni_card_corners",{})
    key=(outer,inner,radius)
    if key not in cache:
        scale=4;side=radius*2*scale
        img=Image.new("RGB",(side,side),outer)
        ImageDraw.Draw(img).rounded_rectangle((0,0,side-1,side-1),radius=radius*scale,fill=inner)
        img=img.resize((radius*2,radius*2),Image.Resampling.LANCZOS)
        cache[key]=[ImageTk.PhotoImage(img.crop((x*radius,y*radius,(x+1)*radius,(y+1)*radius)),master=root)
                    for x,y in ((0,0),(1,0),(0,1),(1,1))]
        root._omni_card_corners=cache
    return cache[key]
