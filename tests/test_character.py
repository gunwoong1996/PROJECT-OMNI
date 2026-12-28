import tempfile
import unittest
from pathlib import Path
from datetime import timedelta
from omni import character,core,life,life_story,cloud_state
from PIL import ImageChops

class CharacterTests(unittest.TestCase):
    def test_derived_growth_edit_delete_and_cross_pc(self):
        today=core.now().date().isoformat()
        yesterday=(core.now().date()-timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.db");b=core.Store(Path(tmp)/"b.db")
            try:
                def points(state):return {a.key:a.points for a in state.abilities}
                initial=character.calculate(s,today);self.assertEqual(initial.total,0)
                self.assertEqual(initial.title,"견습 탐험가")
                baseline=s.stats()
                r=life.put_activity(s,today,"운동","러닝",60,10,"",today)
                life.put_activity(s,today,"공부","파이썬",30,0,"",today)
                life.put_activity(s,today,"독서","책",45,0,"",today)
                life.put_activity(s,today,"업무","업무",120,0,"",today)
                life.put_activity(s,today,"창작","개발",30,0,"",today)
                life.put_activity(s,today,"생활","정리",60,0,"",today)
                first=character.calculate(s,today)
                self.assertEqual(points(first),dict(vitality=10,intellect=5,craft=5,insight=0,action=2,consistency=3))
                self.assertEqual(s.stats(),baseline)
                self.assertEqual(character.calculate(s,today),first)
                self.assertEqual(character.gains(initial,first)[0],("체력",10))
                life.put_activity(s,today,"운동","러닝",60,10,"설명 수정",today,r["id"])
                self.assertEqual(character.calculate(s,today),first)
                life.put_activity(s,today,"운동","러닝",40,4,"",today,r["id"])
                self.assertEqual(points(character.calculate(s,today))["vitality"],4)
                life.delete_activity(s,r["id"])
                self.assertEqual(points(character.calculate(s,today))["vitality"],0)
                # Splitting an exercise activity does not create additional credit.
                life.put_activity(s,yesterday,"운동","러닝 1",5,.5,"",today)
                life.put_activity(s,yesterday,"운동","러닝 2",5,.5,"",today)
                self.assertEqual(points(character.calculate(s,today))["vitality"],1)
                self.assertEqual(points(character.calculate(s,today))["consistency"],6)
                s.sync(today)
                s.save(today,[dict(title="독립 지식",category="자연과학",subcategory="과학",body="과학 설명",source="자료")],daily=False,
                    growth={"mission":{"title":"정리","body":"정리하기","action":"실천"},"idea":{"title":"아이디어","body":"개발하기","action":"구현"}})
                ident=s.rows("SELECT id FROM knowledge")[0][0]
                s.learn(ident,today);s.learn(ident,today)
                s.note("나의 생각")
                p=life_story.put_philosophy(s,"가치관","철학","나의 생각",today)
                life_story.put_philosophy(s,"가치관","새 제목","수정",today,p["id"])
                g=life_story.put_goal(s,"학습","단기","목표","","",100,today)
                s.advance_growth(today,"mission",0);s.advance_growth(today,"idea",0)
                self.assertEqual(points(character.calculate(s,today))["action"],14)
                s.advance_growth(today,"idea",1)
                final=character.calculate(s,today)
                self.assertEqual(points(final),dict(vitality=1,intellect=8,craft=5,insight=6,action=20,consistency=6))
                prior=cloud_state.snapshot(s);legacy=s.stats()
                self.assertEqual(character.calculate(s,today),final)
                self.assertEqual(cloud_state.snapshot(s),prior)
                cloud_state.restore(b,prior)
                self.assertEqual(character.calculate(b,today),final)
                self.assertEqual(b.stats(),legacy)
                s.delete_record("knowledge",ident)
                self.assertEqual(points(character.calculate(s,today))["intellect"],5)
                self.assertEqual(s.stats()[3:],legacy[3:])
                life_story.put_goal(s,"학습","단기","목표","","",50,today,g["id"])
                self.assertEqual(points(character.calculate(s,today))["action"],12)
            finally:s.close();b.close()

    def test_rank_thresholds_and_portrait_atlas(self):
        today=core.now().date().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.db")
            try:
                from datetime import date
                for i in range(3):
                    when=(date.fromisoformat(today)-timedelta(days=i)).isoformat()
                    life.put_activity(s,when,"업무","개발",1200,0,"",today)
                state=character.calculate(s,today)
                self.assertEqual(state.rank,1)
                self.assertEqual(state.title,"별빛 여행자")
                self.assertEqual(state.abilities[2].level,5)
                self.assertEqual(state.abilities[2].progress,0)
                self.assertEqual(state.next_rank,(450,"성운 탐구자"))
                self.assertTrue(0<=state.rank_percent<100)
                for rank in range(4):
                    portrait=character.portrait(rank)
                    self.assertGreater(portrait.width,300)
                    if rank:self.assertIsNotNone(ImageChops.difference(portrait,character.portrait(rank-1)).getbbox())
            finally:s.close()
