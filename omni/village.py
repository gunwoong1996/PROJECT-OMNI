"""Read-only, local village exploration state and original pixel walk sprites.

Coordinates are authored on the 623x465 village panel. The compact path graph
keeps the avatar on lanes rather than through buildings, trees or river water.
Movement never writes player records, grants rewards, or requests a service.
"""
import heapq
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

WIDTH,HEIGHT=623,465
# Foot positions, not the building interaction-marker positions.
NODES={
    "home":(119,359),"home_lane":(169,365),"west_bridge":(214,360),
    "bridge_w":(253,345),"bridge":(287,337),"bridge_e":(319,340),"crossing":(344,351),
    "south":(213,387),"south_turn":(236,421),"village_gate":(272,451),
    "archive_lane":(397,365),"archive_turn":(453,363),"world_archive":(507,353),
    "central":(344,322),"fountain_s":(321,299),"fountain_sw":(282,283),
    "fountain_w":(256,265),"west_turn":(238,247),"west_junction":(228,222),
    "training_lane":(183,225),"world_training":(104,227),
    "west_n":(229,199),"hill_turn":(246,173),"library_lane":(222,143),
    "world_library":(162,126),"north_fork":(258,137),"north_trail":(294,113),
    "north_turn":(328,96),"observatory_lane":(370,115),"world_observatory":(426,121),
    "fountain_se":(370,297),"east_turn":(410,276),"east_lane":(453,245),
    "museum_lane":(480,228),"world_museum":(505,219),
}
LANES=(
    ("home","home_lane","west_bridge","bridge_w","bridge","bridge_e","crossing","archive_lane","archive_turn","world_archive"),
    ("west_bridge","south","south_turn","village_gate"),
    ("crossing","central","fountain_s","fountain_sw","fountain_w","west_turn","west_junction","west_n","hill_turn","library_lane","world_library"),
    ("world_training","training_lane","west_junction"),
    ("library_lane","north_fork","north_trail","north_turn","observatory_lane","world_observatory"),
    ("central","fountain_se","east_turn","east_lane","museum_lane","world_museum"),
    ("fountain_s","fountain_se"),
)
DOORS=("home","world_library","world_observatory","world_training","world_museum","world_archive")
NEIGHBORS={k:[] for k in NODES}
for lane in LANES:
    for a,b in zip(lane,lane[1:]):
        if b not in NEIGHBORS[a]:NEIGHBORS[a].append(b)
        if a not in NEIGHBORS[b]:NEIGHBORS[b].append(a)
def distance(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def length(a,b):return distance(NODES[a],NODES[b])
def nearest(point,nodes=NODES):return min(nodes,key=lambda k:distance(point,NODES[k]))
def unit(a,b):
    x,y=NODES[a];xx,yy=NODES[b];d=length(a,b);return ((xx-x)/d,(yy-y)/d)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def path(start,goal):
    queue=[(0,start,())];seen=set()
    while queue:
        cost,node,route=heapq.heappop(queue)
        if node in seen:continue
        seen.add(node)
        if node==goal:return cost,route
        for n in NEIGHBORS[node]:
            if n not in seen:heapq.heappush(queue,(cost+length(node,n),n,route+(n,)))
    raise ValueError("연결되지 않은 마을 길")

class Walker:
    def __init__(self,node="home"):
        self.at=node if node in NODES else "home"
        self.to=None;self.offset=0.;self.route=[];self.automatic=False
        self.facing="down";self.walked=0.;self.moving=False
    @property
    def position(self):
        x,y=NODES[self.at]
        if self.to is None:return float(x),float(y)
        dx,dy=unit(self.at,self.to)
        return x+dx*self.offset,y+dy*self.offset
    @property
    def near_door(self):
        node=nearest(self.position,DOORS)
        return node if distance(self.position,NODES[node])<=24 else None
    @property
    def node(self):return nearest(self.position)
    def reverse(self):
        if self.to is not None:
            self.offset=length(self.at,self.to)-self.offset;self.at,self.to=self.to,self.at
    def cancel_route(self):
        self.route=[];self.automatic=False;self.moving=False
    def go(self,goal):
        if goal not in NODES:return False
        if self.to is None:
            self.route=list(path(self.at,goal)[1])
        else:
            back=path(self.at,goal);forward=path(self.to,goal)
            if self.offset+back[0]<length(self.at,self.to)-self.offset+forward[0]:
                self.reverse();self.route=list(back[1])
            else:self.route=list(forward[1])
        self.automatic=bool(self.route or self.to)
        return self.automatic
    def step(self,dt,direction=None):
        self.moving=False
        if direction:
            self.cancel_route()
            mag=math.hypot(*direction)
            if not mag:return False
            direction=(direction[0]/mag,direction[1]/mag)
            if self.to is not None and dot(unit(self.at,self.to),direction)<-.35:self.reverse()
        elif not self.automatic:return False
        budget=min(max(dt,0),.12)*130
        while budget>1e-6:
            if self.to is None:
                if direction:
                    nxt=max(NEIGHBORS[self.at],key=lambda n:dot(unit(self.at,n),direction))
                    if dot(unit(self.at,nxt),direction)<.30:break
                    self.to=nxt
                elif self.route:self.to=self.route.pop(0)
                else:self.automatic=False;break
            delta=unit(self.at,self.to)
            self.facing=("right" if delta[0]>0 else "left") if abs(delta[0])>=abs(delta[1]) else ("down" if delta[1]>0 else "up")
            move=min(budget,length(self.at,self.to)-self.offset)
            self.offset+=move;budget-=move;self.walked+=move
            if move>0:self.moving=True
            if self.offset>=length(self.at,self.to)-1e-6:self.at=self.to;self.to=None;self.offset=0.
        return self.moving

@lru_cache(maxsize=96)
def sprite(gender="male",rank=0,facing="down",frame=0,outfit="rank"):
    """Hand-authored 24×32 portrait-inspired field sprite, with 3 walk poses."""
    rank=max(0,min(3,int(rank)))
    if facing=="left":return ImageOps.mirror(sprite(gender,rank,"right",frame,outfit))
    im=Image.new("RGBA",(24,32));d=ImageDraw.Draw(im)
    def rect(box,c):d.rectangle(box,fill=c)
    def poly(points,c):d.polygon(points,fill=c)
    outline="#302a30";hair="#52372d";hairlight="#906044";skin="#e3b18a";shade="#bb805f"
    coat=("#687c58","#435e4b","#354a73","#303954")[rank]
    light=("#a1ac77","#80916b","#7184a7","#766fa0")[rank]
    if outfit!="rank":
        from .room_growth import OUTFITS
        coat,light=OUTFITS.get(outfit,OUTFITS["rank"])[2] or (coat,light)
    trim=("#d4ba88","#c6a25d","#e0bb76","#f2d38b")[rank]
    # Foot shadows and alternating stride poses.
    rect((5,29,18,30),"#22232a8c")
    stride=(0,-2,2)[frame%3]
    for x,off in ((8,stride),(14,-stride)):
        rect((x,24,x+3,28+off//2),outline);rect((x,25,x+2,27+off//2),"#625043")
        rect((x-1,28+off//2,x+3,29+off//2),"#30252b")
    # Body silhouette and sleeves.
    poly([(7,13),(16,13),(19,17),(18,24),(16,26),(7,26),(5,23),(4,18)],outline)
    poly([(7,14),(16,14),(18,18),(16,25),(8,25),(6,21),(6,17)],coat)
    rect((8,15,9,22),light);rect((6,21,7,23),shade);rect((17,21,18,23),skin)
    rect((8,24,16,25),trim if rank>=2 else "#494038")
    if rank>=1:
        rect((10,16,11,24),trim);rect((14,19,15,20),trim)
    if rank==3:poly([(7,15),(4,21),(3,26),(8,25)],"#535480");rect((4,25,7,25),trim)
    # Head, hair, and face different in each direction.
    if facing=="up":
        poly([(7,2),(15,2),(18,6),(18,11),(15,15),(8,14),(5,10),(5,5)],outline)
        poly([(7,3),(15,3),(17,6),(17,11),(14,13),(8,12),(6,9),(6,5)],hair)
        rect((8,4,12,5),hairlight);rect((7,6,9,7),hairlight);rect((11,12,13,14),shade)
        if gender=="female":
            poly([(10,11),(16,11),(17,14),(16,20),(12,19),(11,16)],hair)
            rect((13,13,14,17),hairlight);rect((12,11,15,12),trim)
    elif facing=="right":
        poly([(7,2),(15,2),(17,5),(19,7),(18,11),(15,14),(8,14),(5,10),(5,5)],outline)
        poly([(8,4),(14,4),(17,6),(17,10),(14,13),(9,13),(7,10),(7,6)],skin)
        poly([(7,3),(15,3),(17,5),(15,7),(12,6),(10,9),(7,9),(6,11),(6,5)],hair)
        rect((8,4,12,5),hairlight);rect((15,8,15,9),outline);rect((16,11,17,11),shade)
        if gender=="female":poly([(6,8),(3,10),(3,16),(7,18),(9,15),(7,12)],hair);rect((4,11,5,14),hairlight)
        rect((15,16,18,21),coat);rect((17,20,18,22),skin)
    else:
        poly([(7,2),(15,2),(18,5),(18,11),(15,14),(8,14),(5,11),(5,5)],outline)
        rect((7,5,16,11),skin);rect((9,12,14,13),shade)
        poly([(7,3),(15,3),(17,5),(17,8),(14,7),(11,5),(8,8),(6,8),(6,5)],hair)
        rect((8,4,12,4),hairlight);rect((8,9,9,10),outline);rect((14,9,15,10),outline)
        rect((10,12,13,12),"#d79b78")
        if gender=="female":
            rect((5,7,6,12),hair);rect((16,7,17,13),hair);rect((6,12,7,15),hair);rect((16,12,17,16),hair)
            rect((5,8,5,10),hairlight);rect((17,10,17,12),hairlight)
    if rank>=2:rect((12,15,13,16),trim)
    return im

def tint(image,phase):
    if phase=="밤":
        base=ImageEnhance.Brightness(image).enhance(.76)
        return Image.blend(base,Image.new("RGB",base.size,"#283449"),.11)
    if phase=="저녁":return ImageEnhance.Brightness(image).enhance(.93)
    if phase=="아침":return ImageEnhance.Brightness(image).enhance(1.06)
    return image
