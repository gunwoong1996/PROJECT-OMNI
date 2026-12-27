"""Original pixel-style room artwork, drawn at a low-resolution grid."""
import random
import tkinter as tk

PALETTES = {
    "아침": ("#f0d6ae","#b7d9dc","#e9b882","#f9e6c4","#a77853"),
    "낮": ("#eee0c6","#83b8cf","#fff0bd","#f7e8cf","#a77853"),
    "저녁": ("#cfb6a1","#d78e9d","#f9cc87","#e9c8ab","#875c50"),
    "밤": ("#4a4b60","#222c53","#f6dda0","#5e586b","#6b4d45"),
}

def draw_room(canvas, phase, gift, callback, season="여름"):
    canvas.delete("all")
    w=max(canvas.winfo_width(), 2); h=max(canvas.winfo_height(),2)
    scale=min(w/320,h/180); ox=(w-320*scale)/2; oy=(h-180*scale)/2
    wall,sky,sun,light,floor=PALETTES[phase]
    def rect(x,y,x2,y2,color,tag=None):
        canvas.create_rectangle(ox+x*scale,oy+y*scale,ox+x2*scale,oy+y2*scale,fill=color,outline="",tags=(tag,) if tag else ())
    def txt(x,y,word,color="#3c302c",tag=None):
        canvas.create_text(ox+x*scale,oy+y*scale,text=word,fill=color,font=("Malgun Gothic",max(8,int(scale*4.2)),"bold"),tags=(tag,) if tag else ())
    rect(0,0,320,180,wall)
    rect(0,124,320,180,floor)
    for y in range(128,180,13):
        rect(0,y,320,y+1,"#825a4a")
        for x in range((y%3)*15,320,46): rect(x,y,x+1,y+13,"#825a4a")
    rect(0,121,320,125,"#6e5147")
    # Window frame and sky
    rect(109,13,213,91,"#59483f"); rect(114,18,208,86,sky)
    if phase=="밤":
        rng=random.Random(27)
        for _ in range(27):
            x,y=rng.randrange(116,206),rng.randrange(20,77)
            rect(x,y,x+1,y+1,"#eee4bc")
        rect(181,25,191,39,sun); rect(187,22,195,34,sky)
    else:
        rect(177,26,190,39,sun)
        for x,y in [(119,33),(153,46),(189,59)]:
            rect(x,y,x+13,y+3,"#f6e9da"); rect(x+4,y-3,x+10,y+5,"#f6e9da")
    for i in range(9):
        x=114+i*11
        color={"봄":"#a9b89c","여름":"#77977d","가을":"#ba8958","겨울":"#d4e0e7"}[season]
        if phase=="밤":color={"봄":"#70838f","여름":"#445e67","가을":"#796475","겨울":"#6c8ba9"}[season]
        rect(x,72-(i%3)*5,x+12,86,color)
        if season=="겨울":rect(x,72-(i%3)*5,x+12,74-(i%3)*5,"#a3bdce" if phase=="밤" else "#f0f4f2")
    rect(159,18,163,86,"#59483f"); rect(114,50,208,54,"#59483f");rect(105,86,217,92,"#6f5145")
    # Bed, sheet, pillow
    rect(13,87,92,141,"#62453d")
    rect(16,92,89,132,"#d8b997")
    rect(22,95,45,112,"#f4e6c8")
    rect(45,95,89,132,"#7b9e8e")
    rect(46,122,89,129,"#a4bba2")
    rect(16,132,92,140,"#8e634a")
    rect(17,140,23,146,"#594238");rect(84,140,90,146,"#594238")
    # Bookcase
    for coords,col in [((15,19,87,80),"#77533f"),((19,23,83,74),"#4d3b35"),((15,46,87,50),"#b18459"),((15,76,87,80),"#b18459")]:
        rect(*coords,col,"library")
    for x,y,col in [(24,29,"#b97864"),(30,26,"#7d9582"),(38,32,"#d7b679")]:
        rect(x,y,x+5,46,col,"library")
    txt(51,85,"백과사전","#f7e6c6" if phase=="밤" else "#4d3b35","library")
    # Desk and computer
    rect(106,104,207,111,"#9e704d","learn");rect(110,111,116,143,"#704c3b","learn");rect(195,111,201,143,"#704c3b","learn")
    rect(133,77,175,101,"#4c4340","learn");rect(137,80,171,96,"#91b5a5","learn")
    rect(151,101,157,105,"#4c4340","learn")
    rect(134,107,175,109,"#d6bd9f","learn")
    # Lamp and note book
    rect(186,84,188,103,"#ad9465");rect(177,78,196,88,"#e5c27a");rect(182,103,193,106,"#77563e")
    rect(112,99,128,105,"#f5e6c4","notes");rect(119,99,120,105,"#a68466","notes")
    txt(153,117,"AI 학습","#f7e6c6","learn")
    # Telescope
    rect(244,46,269,56,"#c7b38c","map");rect(266,43,276,58,"#876f57","map")
    rect(252,56,257,91,"#55494a","map");rect(241,87,246,109,"#55494a","map");rect(262,87,267,109,"#55494a","map")
    txt(257,115,"지식 우주","#f7e6c6" if phase=="밤" else "#4d3b35","map")
    # Display cabinet
    rect(279,20,307,94,"#7b5b43","collection");rect(282,24,304,90,"#b7b2a0","collection")
    for y in [43,65,87]: rect(282,y,304,y+3,"#8e694e","collection")
    txt(293,100,"도감","#f7e6c6" if phase=="밤" else "#4d3b35","collection")
    # Rug and avatar
    rect(100,148,222,169,"#c2a17c");rect(104,151,218,166,"#8ca497")
    rect(149,127,171,145,"#594238")
    rect(151,130,169,146,"#ecbc96");rect(150,127,170,133,"#4a3831")
    rect(153,146,167,160,"#688c80");rect(149,148,153,156,"#ecbc96");rect(167,148,171,156,"#ecbc96")
    rect(153,160,159,166,"#454657");rect(161,160,167,166,"#454657")
    rect(152,166,159,169,"#3e3433");rect(161,166,168,169,"#3e3433")
    # Gift
    if gift:
        rect(232,139,259,161,"#ad716b","gift");rect(230,137,261,143,"#c18578","gift")
        rect(244,137,247,161,"#f0d79e","gift");rect(232,147,259,150,"#f0d79e","gift")
    else:
        rect(232,145,259,161,"#947c69","gift");rect(232,145,259,148,"#c0a68b","gift")
    txt(245,170,"선물","#f7e6c6","gift")
    for tag in ("learn","map","library","collection","gift","notes"):
        canvas.tag_bind(tag,"<Button-1>",lambda e,t=tag:callback(t))
        canvas.tag_bind(tag,"<Enter>",lambda e:canvas.configure(cursor="hand2"))
        canvas.tag_bind(tag,"<Leave>",lambda e:canvas.configure(cursor=""))
