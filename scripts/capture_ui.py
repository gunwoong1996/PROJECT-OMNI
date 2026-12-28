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
from omni import core

def main():
    out=Path("ui-preview");out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None),patch("omni.weather.fetch",return_value=None):
        w=app.Omni();w.geometry("1000x650+0+0");w.update()
        try:
            s=w.store;day=w.day
            articles=[
                dict(title="나선 은하의 구조",category="자연과학",subcategory="천문학",body="은하의 별과 가스는 중력에 의해 움직입니다.\n\n핵심 정리\n별은 일정한 궤도를 따라 움직이며, 다양한 파장으로 관측할 수 있습니다.",source="천문학 입문"),
                dict(title="고대의 해상 교역로",category="역사·지리",subcategory="해양사",body="항해 기술과 계절풍은 교역 경로에 영향을 주었습니다.\n\n실생활 비유\n항구는 서로 다른 문화가 만나는 교차로입니다.",source="세계사 입문"),
                dict(title="색의 대비와 명도",category="문화·예술",subcategory="디자인",body="색의 밝기와 주변 색상은 같은 색의 인상을 다르게 보이게 합니다.\n\n핵심 정리\n명도 대비가 정보의 우선순위를 만드는 데 도움을 줍니다.",source="색채학 입문")
            ]
            s.save(day,articles,dict(title="휴대용 디지털 게임기",category="게임기",body="픽셀 표현을 사용한 시험용 전시품 설명입니다.",source="검증용 기록"),growth={"mission":{"title":"오늘의 서재 정리","body":"책상을 정리합니다.","action":"정리 완료"},"idea":{"title":"별자리 기록","body":"기록 도감을 제안합니다.","action":"관련 기록 검토"}})
            s.set("nickname","별빛 탐구자")
            for r in s.rows("SELECT id FROM knowledge ORDER BY id LIMIT 2"):s.learn(r["id"],day)
            s.advance_growth(day,"mission",0)
            for n,cat in enumerate(core.GIFT_CATEGORIES[:6]):
                d=(date.fromisoformat(day)-timedelta(days=n+1)).isoformat()
                with s.db:
                    s.db.execute("INSERT OR IGNORE INTO days VALUES (?)",(d,))
                    s.db.execute("INSERT OR IGNORE INTO gifts(day) VALUES (?)",(d,))
                s.save(d,gift=dict(title=cat+" · 전시 기록 "+str(n+1),category=cat,body="도감 UI 검증을 위한 예시 기록입니다.",source="검증용 기록"));s.claim(d)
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
            snap("home-night","home")
            snap("home-day","home","낮")
            snap("codex","library")
            snap("collection","collection")
            if w.winfo_screenwidth()>=1280 and w.winfo_screenheight()>=820:
                snap("home-wide","home","밤",(1280,820))
                snap("collection-wide","collection","밤",(1280,820))
            w.geometry("1000x650+0+0");w.show("learn");w.update()
            before=s.stats();s.learn(s.rows("SELECT id FROM knowledge WHERE learned=0")[0][0],day)
            w.show("learn");w.reward(before,"새로운 지식 발견","색의 대비와 명도");w.update();time.sleep(.25);w.update()
            x,y=w.winfo_rootx(),w.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/"reward.png")
        finally:
            w.dismiss_reward();w.store.close();w.destroy()

if __name__=="__main__":main()
