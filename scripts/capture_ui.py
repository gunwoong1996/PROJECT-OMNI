"""Render review screenshots with synthetic records only, on the Windows CI desktop."""
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from datetime import date,timedelta
from PIL import ImageGrab
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from omni import core,life,life_expansion,life_story,decor,character,daily_event,village,companion,discoveries,room_growth,knowledge_links,festivals,weather

def main():
    out=Path("ui-preview");out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None),patch("omni.weather.fetch",return_value=None):
        w=app.Omni();w.geometry("1000x650+0+0");w.update()
        try:
            s=w.store;day=w.day
            articles=[
                dict(title="겨울 호수는 왜 위에서부터 얼어붙을까?",category="자연과학",subcategory="물리학",body="주제 삽화 검증용 기록입니다.",source="검증용 기록"),
                dict(title="‘나’와 ‘여기’는 왜 말할 때마다 의미가 달라질까?",category="인문·철학",subcategory="화용론과 직시 표현",body="주제 삽화 검증용 기록입니다.",source="검증용 기록"),
                dict(title="13명이 모이면 생일이 같은 달인 사람이 반드시 있다",category="수학·논리",subcategory="수학",body="주제 삽화 검증용 기록입니다.",source="검증용 기록")
            ]
            s.save(day,articles,dict(title="휴대용 디지털 게임기",category="게임기",body="픽셀 표현을 사용한 시험용 전시품 설명입니다.",source="검증용 기록"),growth={"mission":{"title":"오늘의 서재 정리","body":"책상을 정리합니다.","action":"정리 완료"},"idea":{"title":"별자리 기록","body":"기록 도감을 제안합니다.","action":"관련 기록 검토"}})
            s.set("nickname","별빛 탐구자")
            life.save_profile(s,{"occupation":"데이터 탐험가","interests":"러닝 · 개발 · 독서","personality":"꾸준히 성장하는 사람","values":"매일 조금씩 나아가기","intro":"인생도감의 화면을 검증하는 예시입니다."})
            for n in range(36):
                when=(date.fromisoformat(day)-timedelta(days=n*2)).isoformat()
                life.put_activity(s,when,"운동" if n%2==0 else "공부","러닝" if n%2==0 else "Python 공부",60 if n%2==0 else 30,10 if n%2==0 else 0,"검증용 예시",day)

            for r in s.rows("SELECT id FROM knowledge ORDER BY id LIMIT 2"):s.learn(r["id"],day)
            s.advance_growth(day,"mission",0)
            for n,cat in enumerate(core.GIFT_CATEGORIES[:6]):
                d=(date.fromisoformat(day)-timedelta(days=n+1)).isoformat()
                with s.db:
                    s.db.execute("INSERT OR IGNORE INTO days VALUES (?)",(d,))
                    s.db.execute("INSERT OR IGNORE INTO gifts(day) VALUES (?)",(d,))
                s.save(d,gift=dict(title="1952년 톱스 미키 맨틀 야구 카드 #311" if n==0 else cat+" · 전시 기록 "+str(n+1),category="트레이딩 카드" if n==0 else cat,body="도감 UI 검증을 위한 예시 기록입니다.",source="검증용 기록"));s.claim(d)
            def snap(name,page,phase="밤",size=(1000,650)):
                w.geometry(f"{size[0]}x{size[1]}+0+0")
                stamp=core.now().replace(hour={"밤":22,"낮":14}[phase])
                with patch("omni.core.now",return_value=stamp):
                    w.phase=phase;w.time_label.set(f"{stamp:%H:%M:%S}  ·  {phase}");w.show(page);w.update()
                    for _ in range(15):
                        time.sleep(.08);w.update()
                    x,y=w.winfo_rootx(),w.winfo_rooty()
                    im=ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height()))
                    if page=="home":
                        for _ in range(10):
                            time.sleep(.08);w.update()
                        ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/(name+"-motion.png"))
                im.save(out/(name+".png"))
                print(name,im.size)
            snap("world-map","world_map")
            # The walk screenshot uses the live timer and click route, not a fabricated frame.
            sc=w.world_scene;x,y=map(round,sc.map_point(village.NODES["bridge"]))
            with patch("omni.core.now",return_value=core.now().replace(hour=22)):
                sc.event_generate("<Button-1>",x=x,y=y)
                for _ in range(12):time.sleep(.06);w.update()
            x,y=w.winfo_rootx(),w.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/"village-walking.png")
            snap("village-day","world_map","낮")
            find,node,_=discoveries.today(day)
            w._village_node=node;snap("discovery-sparkle","world_map","낮")
            sc=w.world_scene;sc.discover()
            snap("discovery-complete","world_map","낮")
            w._adventure_mode="discoveries";snap("discovery-album","adventure")
            w._adventure_mode="today"

            # A synthetic earlier start day makes the day count and calendar test visible.
            s.set("start_day",(date.fromisoformat(day)-timedelta(days=40)).isoformat())
            snap("adventure-today","adventure")
            w._adventure_mode="footprints";snap("life-footprints","adventure","낮")
            snap("life-footprints-night","adventure")

            w._adventure_mode="rewards";snap("adventure-rewards","adventure","낮")
            w._adventure_mode="today";w.open_guide("guide_home");snap("companion","guide")
            companion.rename(s,"구름");companion.interact(s,day,"pet")
            snap("companion-named","guide","낮")
            w.open_guide("guide_library");snap("village-guide","guide","낮")
            for space in ("world_library","world_observatory","world_training","world_museum","world_archive"):
                snap(space,space)
            snap("character-night","character")
            snap("character-day","character","낮")
            snap("home-night","home")
            snap("home-day","home","낮")
            snap("interior-home","home_explore","낮")
            stamp=core.now().replace(hour=14)
            with patch("omni.core.now",return_value=stamp):
                sc=w.world_scene;sc.walker.position=sc.walker.floor.targets["library"];sc.paint();sc.set_zoom(1.5);w.update()
                x,y=w.winfo_rootx(),w.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/"interior-camera.png")
            snap("event-new","daily_event")
            event=daily_event.for_day(day)
            idx=next(i for i,c in enumerate(event.choices) if c.metric!="learn")
            daily_event.choose(s,day,idx,day)
            snap("event-in-progress","daily_event","낮")
            choice=event.choices[idx]
            if choice.metric=="note":s.note("예시 사건 기록")
            else:life.put_activity(s,day,{"study":"공부","work":"업무","exercise":"운동","life":"생활","minutes":"업무"}[choice.metric],"예시 사건 활동",60,0,"",day)
            snap("event-ready","daily_event")
            daily_event.claim(s,day,day)
            snap("event-done","daily_event")
            snap("event-journal","event_journal")
            snap("event-journal-day","event_journal","낮")
            decor.set_gender(s,"female")
            total=character.calculate(s,day).total
            for key in ("tomes","plant","globe"):decor.toggle(s,key,total)
            snap("decor-night","decor")
            # Synthetic wardrobe and drag-layout settings, no production records.
            room_growth.move(s,"tomes",201,284,total)
            room_growth.set_outfit(s,"indigo",total)
            snap("decor-custom","decor","낮")
            snap("wardrobe","wardrobe","낮")

            snap("female-character","character")
            snap("female-home","home")
            snap("female-home-day","home","낮")
            decor.set_gender(s,"male")
            for key in ("tomes","plant","globe"):decor.toggle(s,key,total)
            festivals.set_birth_date(s,"2000-06-15",day)
            snap("profile","profile")
            snap("profile-day","profile","낮")
            snap("home-birthday","home","낮")
            snap("sound-settings","settings","낮");w.edit_sound();w.update()
            dialog=next(v for v in w.winfo_children() if isinstance(v,app.tk.Toplevel))
            dialog.geometry("440x420+20+20");w.update();time.sleep(.15);w.update()
            x,y=dialog.winfo_rootx(),dialog.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+dialog.winfo_width(),y+dialog.winfo_height())).save(out/"sound-dialog.png")
            dialog.destroy()
            snap("activity","activity","낮")
            w.edit_activity();w.update();dialog=next(v for v in w.winfo_children() if isinstance(v,app.tk.Toplevel))
            dialog.geometry("470x450+20+20");w.update();time.sleep(.15);w.update()
            x,y=dialog.winfo_rootx(),dialog.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+dialog.winfo_width(),y+dialog.winfo_height())).save(out/"activity-dialog.png")
            dialog.destroy()
            life_expansion.put_skill(s,"러닝","운동","러닝",1200,"현실 활동과 연동된 예시")
            life_expansion.put_skill(s,"Python","공부","Python",600,"개발 역량 기록")
            life_expansion.put_honor(s,day,"첫 마라톤 완주","운동","화면 검증용 예시 업적입니다.","",day)
            life_expansion.put_honor(s,day,"개인 프로젝트 완성","개발·프로젝트","화면 검증용 예시 업적입니다.","",day)
            life_story.put_event(s,day,"성장","나만의 프로젝트 시작","새로운 여정의 첫날",day)
            life_story.put_philosophy(s,"가치관","꾸준함","매일 조금씩 성장하기",day)
            life_story.put_goal(s,"건강","장기","마라톤 도전","기록을 이어가기","",40,day)
            snap("timeline","timeline")
            snap("philosophy","philosophy")
            snap("journey","journey")
            snap("proof","proof")
            snap("report-month","life_report","낮")
            w._report_mode="year";w._report_metric="minutes";snap("report-year","life_report")
            w._report_mode="month";w._report_metric="days"
            snap("museum-curation","life_museum","낮")
            from omni import life_museum,portfolio
            selected=[i for i in life_museum.candidates(s,day) if i.key in ("nickname","age","stat:knowledge","stat:days") or i.section=="현실 업적"][:6]
            w.update_busy=False;w.open_museum_visitor(selected,portfolio.MODES[0]);w.update();time.sleep(.2);w.update()
            win=w._visitor_window;x,y=win.winfo_rootx(),win.winfo_rooty()
            ImageGrab.grab(bbox=(x,y,x+win.winfo_width(),y+win.winfo_height())).save(out/"museum-visitor.png")
            next(v for v in win.winfo_children()[0].winfo_children()[0].winfo_children() if isinstance(v,app.tk.Button) and v.cget("text")=="관람 종료").invoke();w.update()

            snap("skills","skills")
            snap("honor","honor")
            records=life_expansion.load(s)["honors"]
            if room_growth.tier(total)[1]:
                room_growth.set_exhibit(s,0,records[0]["id"],total)
                if room_growth.tier(total)[1]>1:room_growth.set_exhibit(s,1,records[1]["id"],total)
            snap("room-gallery","room_gallery","낮")
            pair=knowledge_links.recommend(knowledge_links.learned(s))
            if pair:
                link=knowledge_links.save_link(s,pair,"두 지식의 새로운 관점","서로 다른 분야의 관점을 비교하며 새로운 질문을 떠올렸습니다.",day)
                w._connection_selected=link["id"]
            snap("connection-lab","connections","낮")
            snap("connection-graph","connection_graph")
            snap("connection-universe","map")

            w._honor_mode="gallery";snap("honor-gallery","honor");w._honor_mode="records"
            w._honor_mode="badges";snap("honor-badges","honor","낮");w._honor_mode="records"

            w.library_selected=s.rows("SELECT id FROM knowledge ORDER BY id LIMIT 1 OFFSET 1")[0][0]
            snap("codex","library")
            snap("collection","collection")
            w._library_view="cards";snap("codex-cards","library","낮")
            w._atlas_zone="world_training";snap("feature-atlas","feature_atlas","낮")
            festivals.claim(s,day,festivals.SEASONS[w.season])
            snap("festivals","festivals","낮")
            w.weather_current=weather.Weather(-2,71,core.now().replace(hour=14))
            snap("village-snow","world_map","낮")
            w.weather_current=None
            snap("activity-cards","activity","낮")
            snap("journey-cards","journey","낮")
            if w.winfo_screenwidth()>=1280 and w.winfo_screenheight()>=820:
                snap("home-wide","home","밤",(1280,820))
                snap("collection-wide","collection","밤",(1280,820))
            w.geometry("1000x650+0+0");w.show("learn");w.update()
            before=s.stats();s.learn(s.rows("SELECT id FROM knowledge WHERE learned=0")[0][0],day)
            w.show("learn");w.reward(before,"새로운 지식 발견","13명이 모이면 생일이 같은 달인 사람이 반드시 있다");w.update();time.sleep(.25);w.update()
            x,y=w.winfo_rootx(),w.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/"reward.png")
        finally:
            w.dismiss_reward();w.store.close();w.destroy()

if __name__=="__main__":main()
