"""Authored village routines, driven by the existing Seoul solar phase."""
from datetime import date
from functools import lru_cache
from PIL import Image
from . import village, adventure

PHASES=("아침","낮","저녁","밤")
ROUTES={
    "guide_library":(("library_lane","hill_turn"),("fountain_sw","fountain_w"),("fountain_s","fountain_sw"),("fountain_sw","fountain_w")),
    "guide_training":(("training_lane","west_junction"),("west_junction","west_turn"),("west_n","west_junction"),("training_lane","west_junction")),
    "guide_observatory":(("north_fork","north_trail"),("observatory_lane","north_turn"),("north_turn","north_trail"),("north_trail","north_turn")),
    "guide_museum":(("east_lane","museum_lane"),("east_turn","fountain_se"),("east_lane","east_turn"),("east_turn","east_lane")),
    "guide_archive":(("archive_turn","archive_lane"),("archive_lane","crossing"),("archive_turn","archive_lane"),("archive_lane","archive_turn")),
}
ROUTINES={
    "guide_library":(("책장 정리","햇살이 들어올 때 책을 정리해요."),("도서관 산책","오늘은 어떤 질문이 떠올랐나요?"),("책 읽기","하루의 발견을 한 문장으로 남겨 봐요."),("늦은 독서","조용한 밤에는 책장이 속삭이는 듯해요.")),
    "guide_training":(("아침 준비 운동","작은 움직임으로 하루를 시작해요."),("훈련장 순찰","오늘의 속도보다 꾸준함이 중요해요."),("산책","오늘 해낸 일을 돌아보는 중이에요."),("휴식","쉬는 시간도 여정의 일부예요.")),
    "guide_observatory":(("관측 기록 정리","밤새 본 하늘을 기록했어요."),("망원경 점검","보이지 않는 별도 그 자리에 있어요."),("관측 준비","곧 하늘의 색이 달라질 거예요."),("별 관측","오늘 밤에는 어떤 별을 발견할까요?")),
    "guide_museum":(("전시 준비","전시품의 먼지를 털어 주고 있어요."),("전시장 둘러보기","물건 뒤에 숨은 이야기를 찾아봐요."),("수집 기록 정리","오늘의 작은 발견도 소중해요."),("마감 산책","조용한 마을에서 오래된 물건을 생각해요.")),
    "guide_archive":(("기록 정리","새로운 페이지를 준비하고 있어요."),("마을 기록","평범한 순간에도 이야기가 있죠."),("하루 돌아보기","오늘의 나에게 어떤 말을 남길까요?"),("기록관 순찰","빈 페이지도 내일을 위한 공간이에요.")),
}
DAILY=("마을의 작은 변화도 눈여겨보세요.","오늘과 똑같은 하루는 다시 오지 않아요.","서두르지 않아도 괜찮아요.","한 가지 발견이면 충분한 날도 있어요.","당신만의 속도로 걸어가요.","어제의 나에게 작은 인사를 건네요.","새로운 이야기는 가까운 곳에도 있어요.")

def routine(key,phase):return ROUTINES[key][PHASES.index(phase)][0]
def dialogue(key,phase,today):
    i=PHASES.index(phase);n=date.fromisoformat(today).toordinal()
    return (ROUTINES[key][i][1], DAILY[(n+list(ROUTES).index(key))%len(DAILY)])+adventure.GUIDES[key].lines

class Patrol:
    def __init__(self,key,phase):
        self.nodes=ROUTES[key][PHASES.index(phase)]
        self.walker=village.Walker(self.nodes[0]);self.index=0
        self.delay=2+list(ROUTES).index(key)*.7
    def step(self,dt):
        if self.walker.automatic:
            self.walker.step(dt*.24)
            if not self.walker.automatic:self.delay=3
        else:
            self.delay-=dt
            if self.delay<=0:
                self.index=1-self.index
                self.walker.go(self.nodes[self.index])

@lru_cache(maxsize=64)
def sprite(key,facing="down",frame=0):
    gender="female" if key in ("guide_library","guide_museum") else "male"
    im=village.sprite(gender,2,facing,frame).copy()
    # Distinguish residents by their role's palette, preserving the existing sprite.
    from PIL import ImageColor
    color=ImageColor.getrgb(adventure.GUIDES[key].color)
    pixels=im.load()
    for y in range(12,24):
        for x in range(im.width):
            r,g,b,a=pixels[x,y]
            if a and b>r+8 and b>g:
                shade=max(.55,min(1.3,(r+g+b)/420))
                pixels[x,y]=tuple(min(255,round(c*shade)) for c in color)+(a,)
    return im
