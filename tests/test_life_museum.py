import tempfile
import unittest
from pathlib import Path
from omni import core,life,festivals,life_museum,portfolio,cloud_state

DAY="2026-12-29"
class MuseumTests(unittest.TestCase):
    def test_candidates_and_readonly_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"museum.db")
            try:
                s.set("start_day",DAY);s.sync(DAY);s.set("nickname","별빛")
                festivals.set_birth_date(s,"2000-06-15",DAY)
                life.save_profile(s,{"intro":"비공개 자기소개"})
                life.put_activity(s,DAY,"운동","러닝",30,5,"private-activity-note",DAY)
                s.note("secret-note")
                for title,cat in (("심해 열수 분출공","자연과학"),("고대 로마의 도로","역사"),("수학적 귀납법","수학·논리")):
                    s.save(DAY,[dict(title=title,category=cat,subcategory=title,body=title+" 설명",source="private-source")],daily=False)
                rows=s.rows("SELECT id,title FROM knowledge ORDER BY id")
                s.learn(rows[0]["id"],DAY);s.learn(rows[1]["id"],DAY)
                s.delete_record("knowledge",rows[1]["id"])
                with s.db:s.db.execute("UPDATE knowledge SET personal='private-reflection' WHERE id=?",(rows[0]["id"],))
                s.save(DAY,gift=dict(title="유리 문진",category="기타 수집품",body="문진 설명",source="private-gift-source"))
                # Unclaimed collection does not appear.
                self.assertFalse(any(i.section=="소장품 전시관" for i in life_museum.candidates(s,DAY)))
                s.claim(DAY)
                with s.db:s.db.execute("UPDATE gifts SET personal='private-gift-reflection' WHERE day=?",(DAY,))
                before=cloud_state.snapshot(s);items=life_museum.candidates(s,DAY)
                self.assertEqual([i.title for i in items if i.section=="지식 전시관"],["심해 열수 분출공"])
                self.assertEqual([i.title for i in items if i.section=="소장품 전시관"],["유리 문진"])
                self.assertEqual(next(i.body for i in items if i.key=="age"),"만 26세")
                all_text=" ".join(i.title+" "+i.body for i in items)
                for private in ("2000-06-15","2000년 6월 15일","private-","secret-note","고대 로마의 도로","수학적 귀납법"):
                    self.assertNotIn(private,all_text)
                chosen=portfolio.selected(items,["knowledge:"+str(rows[0]["id"]),"missing"])
                html=portfolio.html_document(chosen,portfolio.MODES[0])
                self.assertIn("심해 열수 분출공 설명",html)
                for hidden in ("별빛","비공개 자기소개","만 26세","러닝","유리 문진"):
                    self.assertNotIn(hidden,html)
                self.assertEqual(cloud_state.snapshot(s),before)
            finally:s.close()
    def test_pagination_and_filter_only_selected_items(self):
        items=tuple(portfolio.Item(str(i),"지식" if i<8 else "성장",f"기록 {i}","내용") for i in range(10))
        self.assertEqual(life_museum.sections(items),("지식","성장"))
        page,index,pages=life_museum.page(items,"지식",99)
        self.assertEqual((index,pages), (1,2))
        self.assertEqual([i.key for i in page],["6","7"])
        self.assertEqual(life_museum.page(items,"성장",0)[0],items[8:])
        self.assertEqual(life_museum.page(items,"없는 분야",0),((),0,1))
