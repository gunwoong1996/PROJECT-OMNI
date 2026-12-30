import random,unittest,tempfile
from pathlib import Path
from collections import Counter
from omni import curation,ai,core,knowledge
class CurationTests(unittest.TestCase):
    def test_coverage_weighted_and_distinct(self):
        counts=(Counter({"자연과학":1000}),Counter({("자연과학","물리학"):1000}),Counter({"게임기":1000}))
        rng=random.Random(9);picked=[];gifts=[]
        for _ in range(150):
            cats,gift=curation.schedule(3,([],[]),counts,rng)
            self.assertEqual(len(set(cats)),3)
            self.assertTrue(all(cats.middle[c] in knowledge.GROUPS[c] and cats.topics[c] in curation.TOPICS[cats.middle[c]] for c in cats))
            picked.extend(cats);gifts.append(gift)
        self.assertLess(picked.count("자연과학"),20)
        self.assertLess(gifts.count("게임기"),10)
    def test_all_categories_have_leads(self):
        self.assertEqual(set(curation.TOPICS),set(m for mids in knowledge.GROUPS.values() for m in mids))
        self.assertEqual(set(curation.GIFT_TOPICS),set(core.GIFT_CATEGORIES))
    def test_spec_middle_and_reference_labels(self):
        spec=ai.prepare(1,True,([],[]),"2026-12-31",coverage=(Counter(),Counter(),Counter()))
        c=spec[2][0];m=spec[2].middle[c];topic=spec[2].topics[c]
        raw={"knowledge":[dict(title=topic,body=topic+" 설명",category=c,subcategory=m+" > "+topic,source="출처 제안 https://invented.invalid")],"gift":dict(title="실물",body="자료",category=spec[3],source="참고")}
        result=ai.validate_response(raw,1,True,spec[2],spec[3])
        ref=dict(title=topic,snippet=topic,url="https://ko.wikipedia.org/?curid=12",publisher="위키",date="")
        refs=curation.grounding(spec[2],False,lambda q:[ref])
        self.assertEqual(refs[c],[ref])
        self.assertIn(ref["url"],curation.add_context(spec,refs)[0])
        mapping=curation.attach_references(result,spec[2],refs)
        self.assertEqual(mapping[core.normalized(topic)],[ref])
        self.assertIn("내용 검증 아님",raw["knowledge"][0]["source"])
        self.assertNotIn("invented.invalid",raw["knowledge"][0]["source"])
        self.assertIn("미검증",raw["gift"]["source"])
        raw["knowledge"][0]["subcategory"]="다른 학문"
        with self.assertRaises(ValueError):ai.validate_response(raw,1,True,spec[2],spec[3])
    def test_network_failure_does_not_block_plan(self):
        spec=ai.prepare(1,True,([],[]),"2026-12-31",coverage=(Counter(),Counter(),Counter()))
        def fail(q):raise OSError("offline")
        self.assertEqual(curation.grounding(spec[2],True,fail),{})
        self.assertEqual(curation.add_context(spec,{}),spec)
