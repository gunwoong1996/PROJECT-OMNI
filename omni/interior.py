"""Local interior walk areas authored against the existing pixel artwork.

Coordinates are normalized against the *original* artwork (x,y can be below
the image for the two rooms with a small additional foreground floor).
Movement is confined to convex floor polygons, so click routes cannot cut
through a wall or desk. This module never reads or writes the user's records.
"""
from dataclasses import dataclass
from math import hypot

@dataclass(frozen=True)
class Floor:
    polygon:tuple
    spawn:tuple
    targets:dict
    extension:float=0

FLOORS={
    "home":Floor(((.19,.86),(.84,.86),(.95,.97),(.13,.97)),(.53,.95),
        {"library":(.23,.89),"learn":(.37,.89),"notes":(.48,.88),"map":(.72,.88),"collection":(.88,.92),"gift":(.80,.95),"companion":(.64,.93)}),
    "world_library":Floor(((.27,.96),(.75,.96),(.88,1.12),(.12,1.12)),(.50,1.10),
        {"library":(.29,.99),"review":(.71,.99)},.16),
    "world_observatory":Floor(((.30,.84),(.70,.84),(.78,.98),(.23,.98)),(.50,.96),
        {"map":(.50,.86)}),
    "world_training":Floor(((.29,.83),(.70,.83),(.85,.97),(.15,.97)),(.50,.95),
        {"activity":(.26,.90),"growth":(.43,.85),"skills":(.55,.92),"journey":(.74,.91)}),
    "world_museum":Floor(((.42,.65),(.58,.65),(.87,.97),(.13,.97)),(.50,.95),
        {"collection":(.33,.89),"honor":(.67,.89)}),
    "world_archive":Floor(((.14,1.025),(.86,1.025),(.94,1.19),(.06,1.19)),(.50,1.17),
        {"profile":(.19,1.06),"timeline":(.40,1.06),"philosophy":(.59,1.06),"proof":(.80,1.06)},.23),
}
def inside(poly,point):
    x,y=point
    signs=[]
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        v=(c-a)*(y-b)-(d-b)*(x-a)
        if abs(v)>1e-9:signs.append(v>0)
    return not signs or all(s==signs[0] for s in signs)
def distance(a,b):
    # Original panels are landscape. Scale the vertical axis for movement and proximity.
    return hypot(b[0]-a[0],(b[1]-a[1])*.67)
def camera(view,art,zoom,position,extension=0):
    """The image stays centered when smaller than viewport; otherwise clamp camera."""
    w,h=view;aw,ah=art
    scale=min(w/aw,h/(ah*(1+extension)))*zoom
    iw,ih=max(1,round(aw*scale)),max(1,round(ah*scale))
    total=ih*(1+extension)
    def offset(screen,extent,point):
        if extent<=screen:return (screen-extent)/2
        return max(screen-extent,min(0,screen/2-point))
    return (offset(w,iw,position[0]*iw),offset(h,total,position[1]*ih),iw,ih)

class Walker:
    def __init__(self,key,position=None):
        self.floor=FLOORS[key]
        self.position=tuple(position) if position is not None and inside(self.floor.polygon,position) else self.floor.spawn
        self.target=None;self.facing="up";self.walked=0.;self.moving=False
    @property
    def near(self):
        target=min(self.floor.targets,key=lambda k:distance(self.position,self.floor.targets[k]))
        return target if distance(self.position,self.floor.targets[target])<=.057 else None
    def go(self,point):
        if not inside(self.floor.polygon,point):return False
        self.target=tuple(point);return True
    def cancel(self):
        self.target=None;self.moving=False
    def step(self,dt,direction=None):
        self.moving=False
        if direction:
            self.cancel();dx,dy=direction;dy/=.67
        elif self.target:
            dx=self.target[0]-self.position[0];dy=self.target[1]-self.position[1]
        else:return False
        length=hypot(dx,dy*.67)
        if length<1e-9:self.target=None;return False
        amount=min(length,max(0,min(.12,dt))*.34) if not direction else max(0,min(.12,dt))*.34
        dx*=amount/length;dy*=amount/length
        x,y=self.position;candidate=(x+dx,y+dy)
        if not inside(self.floor.polygon,candidate):
            if not direction:self.cancel();return False
            # Along a wall allow movement on the unobstructed axis.
            candidate=next((p for p in ((x+dx,y),(x,y+dy)) if inside(self.floor.polygon,p) and distance(p,self.position)>1e-9),self.position)
        moved=distance(self.position,candidate)
        if moved>1e-9:
            self.facing=("right" if dx>0 else "left") if abs(dx)>=abs(dy*.67) else ("down" if dy>0 else "up")
            self.position=candidate;self.walked+=moved;self.moving=True
        if self.target and distance(self.position,self.target)<1e-7:self.target=None
        return self.moving
