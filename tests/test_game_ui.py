"""Check that visible action controls update the game immediately."""
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
import app
from omni import core

def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)

class GameUiTests(unittest.TestCase):
    def test_visible_actions_and_immediate_registration(self):
        with tempfile.TemporaryDirectory() as tmp,patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None),patch("omni.weather.fetch",return_value=None):
            try:w=app.Omni()
            except tk.TclError as exc:
                if "display" in str(exc).lower():self.skipTest("GUI display unavailable")
                raise
            try:
                w.geometry("1000x650+0+0");w.update()
                from omni import weather
                from datetime import datetime
                stamp=datetime(2026,12,27,22,30,tzinfo=core.KST)
                w.weather_current=weather.Weather(-3.2,0,stamp)
                w.weather_failed=False;w.season="겨울"
                w.update_weather_label(stamp)
                self.assertIn("겨울 · 서울 -3.2°C",w.weather_label.get())
                w.show("home");w.update()
                self.assertTrue(w._omni_button_skins)
                self.assertTrue(w._omni_icons)
                self.assertTrue(w._omni_card_corners)
                from omni import daily_event,life
                event=daily_event.for_day(w.day)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="오늘의 사건").invoke();w.update()
                self.assertEqual(w.page,"daily_event")
                picks=[v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="이 길 선택"]
                self.assertEqual(len(picks),2)
                # Every event has a route using a manual activity or a note.
                index=next(i for i,c in enumerate(event.choices) if c.metric!="learn")
                picks[index].invoke();w.update()
                claim=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="특별 보상 받기")
                self.assertTrue(claim.instate(["disabled"]))
                self.assertGreaterEqual(claim.winfo_height(),claim.winfo_reqheight())
                choice=event.choices[index]
                if choice.metric=="note":
                    w.store.note("테스트 사건")
                    note_id=w.store.rows("SELECT id FROM notes ORDER BY id DESC")[0][0]
                else:
                    category={"study":"공부","work":"업무","exercise":"운동","life":"생활","minutes":"업무"}[choice.metric]
                    rec=life.put_activity(w.store,w.day,category,"사건 완료",60,0,"",w.day)
                w.show("daily_event");w.update()
                claim=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="특별 보상 받기")
                self.assertFalse(claim.instate(["disabled"]));before=w.store.stats();claim.invoke();w.update()
                self.assertEqual(w.store.stats(),before);self.assertIsNotNone(w._reward_box)
                self.assertEqual(daily_event.state(w.store,w.day)[3],"보상 수령 완료")
                self.assertFalse(daily_event.claim(w.store,w.day,w.day))
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="수집록 열기").invoke();w.update()
                self.assertEqual(w.page,"event_journal")
                self.assertTrue(any(isinstance(v,tk.Label) and v.cget("text")==event.souvenir for v in descendants(w.content)))
                # Remove test fixtures physically to preserve legacy regression assertions.
                if choice.metric=="note":
                    with w.store.db:w.store.db.execute("DELETE FROM notes WHERE id=?",(note_id,))
                else:life.delete_activity(w.store,rec["id"])
                w.show("home");w.update()
                connect=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="AI 연결 설정")
                self.assertTrue(connect.winfo_ismapped())
                self.assertGreaterEqual(connect.winfo_height(),connect.winfo_reqheight())
                self.assertGreaterEqual(connect.winfo_width(),connect.winfo_reqwidth())
                connect.invoke();w.update();self.assertEqual(w.page,"settings")
                from omni import navigation,life,world,character
                self.assertTrue(world.spatial(w.store))
                self.assertIn("별빛 마을",w.nav_widgets["world_map"].cget("text"))
                w.show("world_training");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="캐릭터 상태").invoke();w.update()
                self.assertEqual(w.page,"character")
                self.assertEqual(len([v for v in descendants(w.content) if getattr(v,"_omni_meter",False)]),7)
                for spec in character.SPECS:
                    self.assertTrue(any(isinstance(v,tk.Label) and spec.title==v.cget("text").strip() for v in descendants(w.content)))
                self.assertTrue(all(v.winfo_ismapped() and v.winfo_rooty()+v.winfo_height()<=w.footer.winfo_rooty() for v in descendants(w.content) if getattr(v,"_omni_meter",False)))
                from omni import decor
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="여성").invoke();w.update()
                self.assertEqual(decor.load(w.store)["gender"],"female")
                w.show("home");w.update()
                room=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None))
                self.assertEqual(room._omni_atlas_source.name,"room_female_atlas.webp")
                daily=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text").strip().startswith("오늘의 지식"))
                self.assertIn("0/3",daily.cget("text"))
                daily.invoke();w.update();self.assertEqual(w.page,"learn")
                w.show("home");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="서재 꾸미기").invoke();w.update()
                self.assertEqual(w.page,"decor")
                locked=[v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="잠김"]
                self.assertEqual(len(locked),6);self.assertTrue(all(v.instate(["disabled"]) and v.winfo_ismapped() and v.winfo_height()>=v.winfo_reqheight() for v in locked))
                activity=life.put_activity(w.store,w.day,"업무","테스트 장식",450,0,"",w.day)
                w.show("decor");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="배치").invoke();w.update()
                self.assertEqual(decor.equipped(decor.load(w.store),character.calculate(w.store,w.day).total),("books",))
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="해제").invoke();w.update()
                self.assertEqual(decor.load(w.store)["equipped"],{})
                life.delete_activity(w.store,activity["id"])
                w.show("character");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="남성").invoke();w.update()
                self.assertEqual(decor.load(w.store)["gender"],"male")
                w.return_to_space();w.update();self.assertEqual(w.page,"world_training")
                self.assertEqual(set(w.nav_widgets),set(world.NAV_KEYS)|{"world_map","settings"})
                world_errors=[];w.report_callback_exception=lambda *args:world_errors.append(args)
                w.show("world_map");w.update()
                self.assertIsNotNone(w.world_scene.photo)
                self.assertEqual(set(w.world_scene.hotspots),set(world.NAV_KEYS))
                from omni import village
                # Actual Tk keyboard and pointer input; timer and canvas items stay bounded.
                w.show("home");w.update();w.show("world_map");w.update()
                sc=w.world_scene;sc.focus_force();w.update()
                self.assertEqual(sc.walker.near_door,"home")
                self.assertTrue(any(isinstance(v,tk.Label) and "WASD" in v.cget("text") for v in descendants(w.content)))
                start=sc.walker.position;items=len(sc.find_all())
                sc.event_generate("<KeyPress-Right>");w.update()
                time.sleep(.15);w.update()
                self.assertGreater(sc.walker.position[0],start[0])
                sc.event_generate("<KeyRelease-Right>");w.update()
                stopped=sc.walker.position;time.sleep(.12);w.update()
                self.assertEqual(sc.walker.position,stopped)
                self.assertEqual(len(sc.find_all()),items)
                x,y=map(round,sc.map_point(village.NODES["bridge"]))
                sc.event_generate("<Button-1>",x=x,y=y);w.update()
                self.assertTrue(sc.walker.automatic)
                sc.event_generate("<KeyPress-Escape>");w.update()
                self.assertFalse(sc.walker.automatic)
                w.show("home");w.update()
                self.assertTrue(sc._closed);self.assertIsNone(sc._job)
                w.show("world_map");w.update()
                sc=w.world_scene;sc.focus_force();w.update()
                self.assertEqual(sc.walker.near_door,"home")
                sc.event_generate("<KeyPress-e>");w.update()
                self.assertEqual(w.page,"home")
                self.assertTrue(sc._closed)
                for key in world.NAV_KEYS:
                    w.show("world_map");w.update()
                    sc=w.world_scene;hx,hy=map(round,sc.hotspots[key]);sc.event_generate("<Motion>",x=hx,y=hy)
                    self.assertEqual(sc.hover,key)
                    sc.event_generate("<Button-1>",x=hx,y=hy);w.update()
                    self.assertEqual(w.page,key)
                    if key=="home":continue
                    self.assertIsNotNone(w.world_scene.photo)
                    for action in world.BY_KEY[key].actions:
                        w.show(key);w.update()
                        sc=w.world_scene;hx,hy=map(round,sc.hotspots[action.page]);items=len(sc.find_all())
                        for dx in (0,4,20,0):
                            sc.event_generate("<Motion>",x=hx+dx,y=hy)
                        self.assertEqual(len(sc.find_all()),items)
                        sc.event_generate("<Button-1>",x=hx,y=hy);w.update()
                        self.assertEqual(w.page,action.page)
                        self.assertTrue(w.travel_back.winfo_ismapped())
                        w.return_to_space();w.update();self.assertEqual(w.page,key)
                    w.return_to_space();w.update();self.assertEqual(w.page,"world_map")
                    self.assertEqual(w.world_scene.walker.near_door,key)
                # 7.1 indoor exploration, live camera, E, and precise hit testing.
                from omni import interior
                w.show("home");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="서재 직접 탐험").invoke();w.update()
                self.assertEqual(w.page,"home_explore")
                sc=w.world_scene;sc.focus_force();w.update()
                self.assertIsInstance(sc,world.InteriorScene);self.assertEqual(set(sc.walker.floor.targets),set(sc.hotspots))
                before=w.store.stats();start=sc.walker.position
                sc.event_generate("<KeyPress-Left>");w.update();time.sleep(.15);w.update()
                sc.event_generate("<KeyRelease-Left>");w.update()
                self.assertLess(sc.walker.position[0],start[0])
                stopped=sc.walker.position;time.sleep(.12);w.update();self.assertEqual(stopped,sc.walker.position)
                zoom=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="카메라 1×")
                zoom.invoke();w.update();self.assertEqual(sc.zoom,1.5)
                origin=sc.view_rect;count=len(sc.find_all())
                sc.walker.position=sc.walker.floor.targets["library"];sc.paint()
                self.assertNotEqual(sc.view_rect[:2],origin[:2]);self.assertEqual(len(sc.find_all()),count)
                sc.focus_force();w.update();sc.event_generate("<KeyPress-e>");w.update()
                self.assertEqual(w.page,"library");self.assertTrue(sc._closed);self.assertIsNone(sc._job)
                self.assertEqual(w.store.stats(),before)
                w.show("world_museum");w.update();sc=w.world_scene
                self.assertIsInstance(sc,world.InteriorScene)
                goal=sc.walker.floor.targets["collection"];x,y=map(round,sc.map_point(goal))
                sc.event_generate("<Button-1>",x=x,y=y);w.update()
                self.assertIsNotNone(sc.walker.target)
                sc.focus_force();w.update()
                sc.event_generate("<KeyPress-Escape>");w.update();self.assertIsNone(sc.walker.target)
                sc.set_zoom(1.5);w.update()
                # The existing marker remains aligned after camera translation.
                sc.walker.position=sc.walker.floor.targets["honor"];sc.paint()
                sc.set_zoom(1);w.update()
                x,y=map(round,sc.hotspots["honor"]);sc.event_generate("<Button-1>",x=x,y=y);w.update()
                self.assertEqual(w.page,"honor");self.assertEqual(w.store.stats(),before)
                self.assertTrue(sc._closed);self.assertIsNone(sc._job)
                # 7.0 contextual dialogue, dog, and unified adventure board.
                from omni import adventure
                w.show("home");w.update()
                room=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None))
                hx,hy=map(round,room._omni_hotspots["companion"]);room.event_generate("<Button-1>",x=hx,y=hy);w.update()
                self.assertEqual(w._guide_key,"guide_home");self.assertEqual(w.page,"guide")
                w.show("world_map");w.update()
                sc=w.world_scene
                self.assertEqual(set(sc.npc_boxes),set(adventure.FIELD_GUIDES))
                self.assertIsNotNone(sc.dog_box)
                # Approach an NPC via keyboard-entry path (same interaction as a walk).
                sc.walker=village.Walker(sc.npc_walkers["guide_library"].node);sc.paint()
                sc.focus_force();w.update()
                prior=w.store.stats();sc.event_generate("<KeyPress-e>");w.update()
                self.assertEqual(w.page,"guide");self.assertEqual(w._guide_key,"guide_library")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="다음 이야기").invoke();w.update()
                self.assertEqual(w.store.stats(),prior)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="돌아가기").invoke();w.update()
                self.assertEqual(w.page,"world_map")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="동행").invoke();w.update()
                self.assertEqual(w._guide_key,"guide_home")
                from omni import companion
                with patch("app.simpledialog.askstring",return_value="구름"):
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="이름 변경").invoke();w.update()
                self.assertEqual(companion.load(w.store)["name"],"구름")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="쓰다듬기").invoke();w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="공놀이").invoke();w.update()
                self.assertEqual(companion.load(w.store)["days"],[w.day])
                for label in ("쓰다듬기","공놀이","인사하기","이름 변경","오늘의 모험","마을 산책"):
                    button=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label)
                    self.assertTrue(button.winfo_ismapped(),label)
                    self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),w.footer.winfo_rooty(),label)
                self.assertEqual(w.store.stats(),prior)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="오늘의 모험").invoke();w.update()
                self.assertEqual(w.page,"adventure")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="성장 수집록").invoke();w.update()
                meters=[v for v in descendants(w.content) if getattr(v,"_omni_meter",False)]
                self.assertEqual(len(meters),8)
                self.assertTrue(all(v.winfo_ismapped() and v.winfo_height()>=10 and v.winfo_rooty()+v.winfo_height()<=w.footer.winfo_rooty() for v in meters))
                self.assertEqual(w.store.stats(),prior)
                # 7.3: discoveries require walking within range, then explicit F.
                from omni import discoveries
                w.show("world_map");w.update();sc=w.world_scene
                find,node,_=discoveries.today(w.day)
                sc.walker=village.Walker("world_library" if node!="north_fork" else "home");sc.paint()
                self.assertIsNone(sc.discovery_box)
                sc.focus_force();w.update();sc.event_generate("<KeyPress-f>");w.update()
                self.assertEqual(discoveries.load(w.store)["days"],{})
                sc.walker=village.Walker(node);sc.paint();w.update()
                self.assertTrue(sc.discovery_near());self.assertIsNotNone(sc.discovery_box)
                count=len(sc.find_all());sc.focus_force();w.update();sc.event_generate("<KeyPress-f>");w.update()
                self.assertEqual(discoveries.load(w.store)["days"],{w.day:find.key})
                self.assertIsNone(sc.discovery_box);self.assertEqual(len(sc.find_all()),count)
                sc.event_generate("<KeyPress-f>");w.update()
                self.assertEqual(discoveries.load(w.store)["days"],{w.day:find.key})
                self.assertEqual(w.store.stats(),prior)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="발견 도감").invoke();w.update()
                self.assertEqual(w._adventure_mode,"discoveries")
                self.assertTrue(any(isinstance(v,tk.Label) and v.cget("text")==find.title and v.winfo_ismapped() for v in descendants(w.content)))
                for btn in (v for v in descendants(w.content) if isinstance(v,ttk.Button)):
                    self.assertTrue(btn.winfo_ismapped(),btn.cget("text"))
                    self.assertLessEqual(btn.winfo_rooty()+btn.winfo_height(),w.footer.winfo_rooty(),btn.cget("text"))
                w.show("world_map");w.update();self.assertIsNone(w.world_scene.discovery_node)
                # 7.4: date clock is inclusive, calendar only reads current records.
                from datetime import date,timedelta
                from omni import footprints,cloud_state
                original_start=w.store.get("start_day")
                yesterday=date.fromisoformat(w.day)-timedelta(days=1)
                w.store.set("start_day",(date.fromisoformat(w.day)-timedelta(days=40)).isoformat())
                snapshot=cloud_state.snapshot(w.store)
                w.show("home");w.update()
                clock_label=next(v for v in descendants(w.content) if isinstance(v,tk.Label) and v.cget("text")=="제2의 인생 41일차")
                self.assertTrue(clock_label.winfo_ismapped());clock_label.event_generate("<Button-1>");w.update()
                self.assertEqual(w._adventure_mode,"footprints")
                tiles=[v for v in descendants(w.content) if getattr(v,"_footprint_day",None)]
                self.assertTrue(tiles)
                self.assertTrue(all(v.winfo_ismapped() and v.winfo_rooty()+v.winfo_height()<=w.footer.winfo_rooty() for v in tiles))
                # Navigate to an earlier month, then return to today.
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="‹").invoke();w.update()
                self.assertLess(w._footprint_selected.month if w._footprint_selected.year==date.fromisoformat(w.day).year else 0,date.fromisoformat(w.day).month)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="오늘").invoke();w.update()
                self.assertEqual(w._footprint_selected,date.fromisoformat(w.day))
                if yesterday.month==date.fromisoformat(w.day).month:
                    next(v for v in descendants(w.content) if getattr(v,"_footprint_day",None)==yesterday).event_generate("<Button-1>");w.update()
                    self.assertEqual(w._footprint_selected,yesterday)
                self.assertEqual(cloud_state.snapshot(w.store),snapshot)
                self.assertEqual(w.store.stats(),prior)
                w.store.set("start_day",original_start)
                self.assertFalse(world_errors,world_errors)
                w.show("home");w.update()
                w.store.set("world_navigation","0");w.show("home");w.update()
                self.assertEqual(navigation.mode(w.store),"grouped")
                self.assertIn("real",w.nav_headers)
                self.assertGreater(w.nav_mode_button.winfo_rooty(),w.nav_headers["settings"].winfo_rooty())
                self.assertNotIn("collection",w.nav_widgets)
                # Exercise grouped navigation then keep free ordering for legacy drag regression.
                w.show("collection");w.update()
                self.assertIn("collection",w.nav_widgets)
                w.store.set("nav_mode","free");w.show("home");w.update()
                for key,_,name in app.NAV_ITEMS:
                    nav_label=w.nav_widgets[key]
                    self.assertTrue(nav_label.winfo_ismapped(),name)
                    self.assertTrue(nav_label.cget("image"),name)
                self.assertTrue(any(isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None) for v in descendants(w.content)))
                self.assertTrue(any(isinstance(v,tk.Canvas) and getattr(v,"_omni_meter",False) for v in descendants(w.content)))
                for name in ("오늘의 퀘스트","지식 학습","오늘의 선물","현실 미션","발전 아이디어"):
                    label=next(v for v in descendants(w.content) if isinstance(v,tk.Label) and name in v.cget("text"))
                    self.assertTrue(label.winfo_ismapped(),name)
                    self.assertLess(label.winfo_rooty()+label.winfo_height(),w.winfo_rooty()+w.winfo_height(),name)
                for name in ("오늘의 지식","망원경","선물","일기장"):
                    quick=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text").strip().startswith(name))
                    self.assertTrue(quick.winfo_ismapped(),name)
                    self.assertGreaterEqual(quick.winfo_width(),quick.winfo_reqwidth(),name)
                    self.assertLessEqual(quick.winfo_rootx()+quick.winfo_width(),w.winfo_rootx()+w.winfo_width(),name)
                # Exercise both native button layouts and palette changes.
                original_phase=w.phase
                for phase in ("낮","밤"):
                    w.phase=phase;w.show("home");w.update_idletasks()
                    self.assertTrue(any(isinstance(v,ttk.Button) and v.winfo_ismapped() for v in descendants(w.content)))
                    self.assertTrue(any(isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None) for v in descendants(w.content)))
                w.phase=original_phase;w.show("home");w.update()
                # Live animation: change pixels without creating canvas items;
                # redraw/resize and navigation cancel the previous timer.
                room=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None))
                anim=room._omni_animator
                self.assertTrue(anim.active)
                count=len(room.find_all())
                initial=anim.frames
                time.sleep(.18);w.update()
                self.assertGreater(anim.frames,initial)
                self.assertEqual(len(room.find_all()),count)
                from omni.art import room_image
                room_image(room,w.phase,False,w.show,w.season)
                self.assertFalse(anim.active);self.assertIsNone(anim.job)
                anim=room._omni_animator
                w.show("notes");w.update_idletasks()
                self.assertFalse(anim.active);self.assertIsNone(anim.job)
                w.show("settings");w.update_idletasks()
                toggle=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="서재 효과: 켜짐")
                self.assertTrue(toggle.winfo_ismapped())
                toggle.invoke();w.update_idletasks()
                self.assertEqual(w.store.get("room_animation"),"0")
                w.show("home");w.update_idletasks()
                room=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None))
                self.assertIsNone(room._omni_animator)
                w.show("settings");w.update_idletasks()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="서재 효과: 꺼짐").invoke()
                self.assertEqual(w.store.get("room_animation"),"1")
                # Exercise every illustrated hotspot before any knowledge or
                # gifts exist, and repeatedly cross the marker and tooltip edge.
                errors=[]
                w.report_callback_exception=lambda *args:errors.append(args)
                for target in ("learn","map","library","collection","gift"):
                    w.show("home");w.update_idletasks()
                    room=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and getattr(v,"_omni_photo",None))
                    self.assertEqual(room.cget("bg"),room.master.cget("bg"))
                    hx,hy=map(round,room._omni_hotspots[target])
                    count=len(room.find_all())
                    for _ in range(8):
                        for dx,dy in [(0,0),(4,4),(12,0),(14,0),(0,-25),(0,0)]:
                            room.event_generate("<Motion>",x=hx+dx,y=hy+dy)
                        self.assertEqual(room._omni_hover,target)
                        self.assertEqual(room.cget("cursor"),"hand2")
                        self.assertEqual(len(room.find_all()),count)
                        self.assertEqual(len(room.find_withtag("hot-tip")),2)
                    time.sleep(.14);w.update_idletasks()
                    room.event_generate("<Leave>")
                    self.assertIsNone(room._omni_hover)
                    self.assertEqual(room.cget("cursor"),"")
                    room.event_generate("<Button-1>",x=0,y=0)
                    self.assertEqual(w.page,"home")
                    room.event_generate("<Motion>",x=hx,y=hy)
                    room.event_generate("<Button-1>",x=hx,y=hy)
                    w.update_idletasks()
                    self.assertEqual(w.page,target)
                    self.assertTrue(w.winfo_exists())
                    self.assertFalse(errors,errors)
                w.show("home");w.update()
                items=[dict(title=f"지식 {i}",category=c,subcategory="학문",body=(f"아주 긴 지식 {i} 설명\n"*100),source="참고 자료") for i,c in enumerate(core.CATEGORIES[:3])]
                gift=dict(title="테스트 선물",category=core.GIFT_CATEGORIES[0],body="소장품 설명\n"*100,source="참고 자료")
                w.store.save(w.day,items,gift,growth={"mission":{"title":"10분 서재 정리","body":"책상을 정리해 집중 환경을 만들자","action":"물건 다섯 개 제자리에 놓기"},"idea":{"title":"별자리 테마","body":"새 지도 장식","action":"별자리 화면 설계"}})
                def button(label):
                    matches=[v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label]
                    self.assertEqual(len(matches),1,label);b=matches[0]
                    self.assertTrue(b.winfo_ismapped(),label)
                    self.assertGreater(b.winfo_height(),10)
                    self.assertLess(b.winfo_rooty()+b.winfo_height(),w.winfo_rooty()+w.winfo_height(),label)
                    self.assertLess(b.winfo_rooty(),w.winfo_rooty()+350,label)
                    return b
                w.show("learn");w.update()
                texts=[v for v in descendants(w.content) if isinstance(v,tk.Text)]
                self.assertTrue(any(v.image_names() and "video_link" in v.tag_names() and "visual_link" in v.tag_names() for v in texts))
                button("학습 완료 (+10 EXP)").invoke();w.update()
                self.assertEqual(w.store.stats()[:2],(1,0))
                self.assertIsNotNone(w._reward_box)
                self.assertTrue(any(isinstance(v,tk.Label) and "+10 EXP"==v.cget("text") for v in descendants(w._reward_box)))
                w._library_view="list";w.show("library");w.update()
                self.assertIsNone(w._reward_box)
                self.assertTrue(any(isinstance(v,tk.Label) and "지식 0" in v.cget("text") for v in descendants(w.content)))
                from PIL import Image
                from omni import record_images
                photo=Path(tmp)/"fixture.png";Image.new("RGB",(100,80),"red").save(photo)
                row=w.store.rows("SELECT * FROM knowledge WHERE learned=1")[0]
                self.assertTrue(any(isinstance(v,tk.Text) and "custom_image" in v.tag_names() for v in descendants(w.content)))
                with patch("app.filedialog.askopenfilename",return_value=str(photo)):
                    w.choose_record_image("knowledge",row,lambda:w.show("library"))
                w.update()
                self.assertIsNotNone(record_images.load(w.store,"knowledge",row,(320,144)))
                self.assertTrue(any(isinstance(v,tk.Text) and "이 PC" in v.get("1.0","end") for v in descendants(w.content)))
                w.reset_record_image("knowledge",row,lambda:w.show("library"));w.update()
                self.assertIsNone(record_images.load(w.store,"knowledge",row,(320,144)))
                w.show("map");w.update()
                self.assertTrue(any(isinstance(v,tk.Label) and "발견한 별  1개" in v.cget("text") for v in descendants(w.content)))
                w.show("gift");w.update()
                with patch("app.messagebox.showinfo"):
                    button("선물 열기 (+10 EXP)").invoke()
                w.update()
                self.assertEqual(w.page,"collection")
                self.assertIsNotNone(w._reward_box)
                self.assertTrue(any(isinstance(v,tk.Label) and v.cget("image") for v in descendants(w.content)))
                self.assertTrue(any(isinstance(v,ttk.Button) and v.cget("text")=="실물 이미지 검색" for v in descendants(w.content)))
                self.assertEqual(w.store.stats()[:2],(1,1))
                self.assertTrue(any(isinstance(v,tk.Label) and "테스트 선물" in v.cget("text") for v in descendants(w.content)))
                giftrow=w.store.rows("SELECT * FROM gifts WHERE day=?",(w.day,))[0]
                self.assertTrue(any(isinstance(v,tk.Text) and "gift_custom_image" in v.tag_names() for v in descendants(w.content)))
                with patch("app.filedialog.askopenfilename",return_value=str(photo)):
                    w.choose_record_image("gift",giftrow,lambda:w.show("collection"))
                w.update()
                self.assertIsNotNone(record_images.load(w.store,"gift",giftrow,(224,144)))
                w.reset_record_image("gift",giftrow,lambda:w.show("collection"));w.update()
                self.assertIsNone(record_images.load(w.store,"gift",giftrow,(224,144)))
                # Editing controls remain visible and deletion updates the collection.
                edit=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="수정")
                edit.invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                inputs=[v for v in descendants(dialog) if isinstance(v,tk.Text)]
                inputs[-1].insert("end","개인 감상")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                self.assertEqual(w.store.rows("SELECT personal FROM gifts WHERE day=?",(w.day,))[0][0],"개인 감상")
                # Drag encyclopedia to the first menu position.
                w.nav_canvas.yview_moveto(0);w.update_idletasks()
                source=w.nav_widgets["library"];dest=w.nav_widgets["home"]
                source.event_generate("<Button-1>",x=5,y=5,rootx=source.winfo_rootx()+5,rooty=source.winfo_rooty()+5)
                source.event_generate("<ButtonRelease-1>",x=5,y=5,rootx=dest.winfo_rootx()+5,rooty=dest.winfo_rooty()+5)
                w.update()
                self.assertEqual(w.store.nav_order([key for key,_,_ in app.NAV_ITEMS])[0],"library")
                w.show("gift");w.update()
                self.assertEqual(len(w.store.rows("SELECT * FROM gifts WHERE claimed=0 AND day=?",(w.day,))),0)
                w.show("growth");w.update()
                self.assertFalse(any(isinstance(v,tk.Label) and "별자리 테마" in v.cget("text") for v in descendants(w.content)))
                button("현실 미션 완료 (+10 EXP)").invoke();w.update()
                self.assertEqual(w.store.growth_stats(),(1,0))
                w.select_growth("idea");w.update();button("아이디어 채택").invoke();w.update()
                # Select the idea's row again; adoption does not mark implementation.
                labels=[v for v in descendants(w.content) if isinstance(v,tk.Label) and "별자리 테마" in v.cget("text")]
                labels[0].event_generate("<Button-1>");w.update()
                with patch("app.messagebox.askyesno",return_value=True):
                    button("실제 구현 완료 (+10 EXP)").invoke()
                w.update();self.assertEqual(w.store.growth_stats(),(1,1))
                # New private profile and activity forms work at minimum supported window size.
                w.show("profile");w.update()
                self.assertTrue(any(isinstance(v,tk.Label) and "성장 지표" in v.cget("text") for v in descendants(w.content)))
                self.assertLessEqual(w.footer.winfo_rooty()+w.footer.winfo_height(),w.winfo_rooty()+w.winfo_height())
                self.assertGreater(w.footer.winfo_height(),12)
                visible_meters=[v for v in descendants(w.content) if getattr(v,"_omni_meter",False)]
                self.assertEqual(len(visible_meters),7)
                self.assertTrue(all(v.winfo_ismapped() and v.winfo_height()>=13 and v.winfo_rooty()+v.winfo_height()<=w.footer.winfo_rooty() for v in visible_meters))
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="프로필 수정").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry)]
                entries[0].insert(0,"개발자")
                save=next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장")
                self.assertTrue(save.winfo_ismapped());save.invoke();w.update()
                self.assertEqual(life.load(w.store)["profile"]["occupation"],"개발자")
                w._activity_view="list";w.show("activity");w.update()
                self.assertLessEqual(w.footer.winfo_rooty()+w.footer.winfo_height(),w.winfo_rooty()+w.winfo_height())
                self.assertGreater(w.footer.winfo_height(),12)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="활동 추가").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                dialog.geometry("470x450");w.update()
                for label in ("저장","취소"):
                    btn=next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")==label)
                    self.assertGreaterEqual(btn.winfo_height(),btn.winfo_reqheight())
                    self.assertLessEqual(btn.winfo_rooty()+btn.winfo_height(),dialog.winfo_rooty()+dialog.winfo_height())
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[1].insert(0,"러닝");entries[2].insert(0,"60");entries[3].insert(0,"10")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                rows=life.load(w.store)["activities"];self.assertEqual(len(rows),1);self.assertEqual(rows[0]["km"],10)
                self.assertEqual(character.calculate(w.store,w.day).abilities[0].points,10)
                self.assertIsNotNone(w._reward_box)
                self.assertTrue(any(isinstance(v,tk.Label) and "체력 +10P" in v.cget("text") for v in descendants(w._reward_box)))
                w.dismiss_reward()
                tree=next(v for v in descendants(w.content) if isinstance(v,ttk.Treeview));tree.selection_set(rows[0]["id"])
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="수정").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[2].delete(0,"end");entries[2].insert(0,"45")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                self.assertEqual(life.load(w.store)["activities"][0]["minutes"],45)
                tree=next(v for v in descendants(w.content) if isinstance(v,ttk.Treeview));tree.selection_set(rows[0]["id"])
                with patch("app.messagebox.askyesno",return_value=True):
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="삭제").invoke()
                self.assertFalse(life.load(w.store)["activities"])
                self.assertEqual(character.calculate(w.store,w.day).abilities[0].points,0)
                from omni import life_expansion as ex
                life.put_activity(w.store,w.day,"운동","러닝",60,10,"",w.day)
                w.show("skills");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="스킬 추가").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[0].insert(0,"러닝");entries[1].insert(0,"러닝")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                skill=ex.load(w.store)["skills"][0]
                self.assertEqual(ex.progress(skill,life.summary(w.store,w.day)["rows"])["minutes"],60)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="수정").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[2].delete(0,"end");entries[2].insert(0,"120")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                self.assertEqual(ex.load(w.store)["skills"][0]["goal_minutes"],120)
                with patch("app.messagebox.askyesno",return_value=True):
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="삭제").invoke()
                w.update();self.assertFalse(ex.load(w.store)["skills"]);self.assertEqual(len(life.load(w.store)["activities"]),1)
                w.show("honor");w.update()
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="업적 추가").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[1].insert(0,"마라톤 완주")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                self.assertEqual(ex.load(w.store)["honors"][0]["title"],"마라톤 완주")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="전시 갤러리").invoke();w.update()
                for label in ("이전","다음","기록 보기"):
                    btn=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label)
                    self.assertGreaterEqual(btn.winfo_height(),btn.winfo_reqheight(),label)
                    self.assertLessEqual(btn.winfo_rooty()+btn.winfo_height(),w.footer.winfo_rooty(),label)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="기록 보기").invoke();w.update()
                self.assertEqual(w._honor_mode,"records")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="수정").invoke();w.update()
                dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                entries[1].delete(0,"end");entries[1].insert(0,"완주 기록")
                next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                self.assertEqual(ex.load(w.store)["honors"][0]["title"],"완주 기록")
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and "성장 배지" in v.cget("text")).invoke();w.update()
                tree=next(v for v in descendants(w.content) if isinstance(v,ttk.Treeview));self.assertEqual(len(tree.get_children()),10)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and "나의 업적" in v.cget("text")).invoke();w.update()
                with patch("app.messagebox.askyesno",return_value=True):
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="삭제").invoke()
                w.update();self.assertFalse(ex.load(w.store)["honors"])
                from omni import life_story as story
                def fill_story(page,label,title,body):
                    w.show(page);w.update()
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label).invoke();w.update()
                    dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                    entries=[v for v in descendants(dialog) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox)]
                    entries[1 if page=="timeline" else 0].insert(0,title)
                    next(v for v in descendants(dialog) if isinstance(v,tk.Text)).insert("1.0",body)
                    next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장").invoke();w.update()
                fill_story("timeline","사건 추가","나의 사건","공유할 이야기")
                fill_story("philosophy","철학 추가","나의 철학","비공개 철학")
                fill_story("journey","목표 추가","나의 목표","도전")
                with patch("app.messagebox.askyesno",return_value=True):
                    next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="목표 완료").invoke();w.update()
                self.assertEqual(story.load(w.store)["goals"][0]["progress"],100)
                self.assertEqual(len(story.timeline(w.store)),2)
                w.show("proof");w.update()
                export=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="HTML 저장")
                self.assertTrue(export.instate(["disabled"]))
                box=next(v for v in descendants(w.content) if isinstance(v,tk.Listbox))
                idx=next(i for i in range(box.size()) if "나의 사건" in box.get(i))
                box.selection_set(idx);box.event_generate("<<ListboxSelect>>");w.update()
                self.assertFalse(export.instate(["disabled"]))
                with tempfile.TemporaryDirectory() as temp:
                    path=Path(temp)/"portfolio.html"
                    with patch("app.messagebox.askyesno",return_value=True),patch("app.filedialog.asksaveasfilename",return_value=str(path)):
                        export.invoke();w.update()
                    html=path.read_text(encoding="utf-8")
                    self.assertIn("공유할 이야기",html);self.assertNotIn("비공개 철학",html)
                next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="선택 모두 해제").invoke();w.update()
                self.assertTrue(export.instate(["disabled"]))
                self.assertFalse(errors,errors)
                from datetime import date,timedelta
                w.day=(date.fromisoformat(w.day)+timedelta(days=7)).isoformat()
                w.show("review");w.update()
                self.assertTrue(any(isinstance(v,tk.Label) and "미개봉 복습 편지 1개" in v.cget("text") for v in descendants(w.content)))
                self.assertFalse(errors,errors)
            finally:
                w.store.close();w.destroy()

    def test_room_expansion_and_connection_lab(self):
        from datetime import date,timedelta
        from omni import life,life_expansion,room_growth,knowledge_links,decor,character
        with tempfile.TemporaryDirectory() as tmp,patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None),patch("omni.weather.fetch",return_value=None):
            try:w=app.Omni()
            except tk.TclError as exc:
                if "display" in str(exc).lower():self.skipTest("GUI display unavailable")
                raise
            try:
                w.geometry("1000x650+0+0");w.update();day=w.day
                errors=[];w.report_callback_exception=lambda *args:errors.append(args)
                for offset in range(3):
                    life.put_activity(w.store,(date.fromisoformat(day)-timedelta(days=offset)).isoformat(),"공부","시험 공부",600,0,"",day)
                self.assertGreaterEqual(character.calculate(w.store,day).total,120)
                h=life_expansion.put_honor(w.store,day,"첫 업적","기타","테스트","",day)
                for title,cat in (("별의 복사 에너지","자연과학"),("철학의 인식론","인문·철학")):
                    w.store.save(day,[dict(title=title,category=cat,subcategory=title,body=title,source="자료")],daily=False)
                w.store.learn(1,day);w.store.learn(2,day);stats=w.store.stats()
                def button(label):
                    item=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label)
                    self.assertTrue(item.winfo_ismapped(),label);item.invoke();w.update()
                w.show("decor");w.update();button("배치")
                cv=next(v for v in descendants(w.content) if isinstance(v,tk.Canvas) and hasattr(v,"_decor_positions"))
                x,y=cv._decor_positions["books"];ox,oy,sx,sy=cv._decor_view
                cv.event_generate("<Button-1>",x=round(ox+x*sx),y=round(oy+(y-20)*sy));w.update()
                cv.event_generate("<B1-Motion>",x=round(ox+201*sx),y=round(oy+269*sy));w.update()
                cv.event_generate("<ButtonRelease-1>",x=round(ox+201*sx),y=round(oy+269*sy));w.update()
                self.assertEqual(room_growth.load(w.store)["positions"]["books"][1],284)
                button("서재 확장")
                selectors=[v for v in descendants(w.content) if isinstance(v,ttk.Combobox)]
                selectors[1].current(0);button("전시하기")
                self.assertEqual(room_growth.load(w.store)["exhibits"][0],h["id"])
                button("서재 꾸미기");button("의상 꾸미기");button("착용")
                self.assertEqual(room_growth.load(w.store)["outfit"],"forest")
                w.show("world_map");w.update();self.assertEqual(w.world_scene.outfit,"forest")
                w.show("map");w.update();button("지식 연결 실험실");button("다른 분야 추천")
                entry=next(v for v in descendants(w.content) if isinstance(v,ttk.Entry) and not isinstance(v,ttk.Combobox))
                entry.insert(0,"나의 연결")
                note=next(v for v in descendants(w.content) if isinstance(v,tk.Text) and v.cget("state")=="normal")
                note.insert("1.0","두 지식의 관점 차이");button("저장")
                self.assertEqual(knowledge_links.load(w.store)["rows"][0]["name"],"나의 연결")
                button("나의 연결망")
                self.assertTrue(any(isinstance(v,tk.Canvas) and len(v.find_all())>=5 for v in descendants(w.content)))
                button("연결 실험실")
                with patch("app.messagebox.askyesno",return_value=True):button("삭제")
                self.assertEqual(knowledge_links.load(w.store)["rows"],[])
                self.assertEqual(w.store.stats(),stats)
                self.assertFalse(errors,errors)
            finally:
                w.dismiss_reward();w.store.close();w.destroy()

    def test_festival_and_card_catalogues(self):
        from datetime import datetime
        from omni import festivals,weather,life,life_story,world
        stamp=datetime(2026,12,25,14,tzinfo=core.KST)
        with patch("omni.core.now",return_value=stamp),tempfile.TemporaryDirectory() as tmp,patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None),patch("omni.weather.fetch",return_value=None):
            try:w=app.Omni()
            except tk.TclError as exc:
                if "display" in str(exc).lower():self.skipTest("GUI display unavailable")
                raise
            try:
                w.geometry("1000x650+0+0");w.update()
                errors=[];w.report_callback_exception=lambda *a:errors.append(a)
                with patch("omni.core.now",return_value=stamp):
                    w.day=stamp.date().isoformat();w.phase="낮";w.season="겨울";w.store.sync(w.day)
                    w.weather_current=weather.Weather(-2,71,stamp)
                    def button(label):
                        b=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label)
                        self.assertTrue(b.winfo_ismapped(),label)
                        self.assertGreaterEqual(b.winfo_height(),b.winfo_reqheight(),label)
                        self.assertLessEqual(b.winfo_rooty()+b.winfo_height(),w.footer.winfo_rooty(),label)
                        b.invoke();w.update()
                    w.show("world_map");w.update();sc=w.world_scene
                    self.assertEqual(sc.weather_kind,"snow");self.assertEqual(sc.holiday,"christmas")
                    n=len(sc.find_all());w.weather_current=weather.Weather(3,61,stamp);sc.set_weather("rain");w.update();self.assertEqual(len(sc.find_all()),n)
                    self.assertEqual(sc.weather_kind,"rain")
                    button("계절 축제")
                    self.assertEqual(w.page,"festivals")
                    before=w.store.stats();button("축제 참여")
                    self.assertEqual(festivals.collected(festivals.load(w.store),"winter"),[w.day])
                    button("축제 참여");self.assertEqual(festivals.collected(festivals.load(w.store),"christmas"),[w.day])
                    with patch("app.simpledialog.askstring",return_value="12-25"):button("생일 설정")
                    button("축제 참여");self.assertEqual(festivals.collected(festivals.load(w.store),"birthday"),[w.day])
                    self.assertEqual(w.store.stats(),before)
                    w.return_to_space();w.update();self.assertEqual(w.page,"world_map")
                    shortcut=next(v for v in descendants(w.nav) if isinstance(v,(ttk.Button,tk.Button)) and v.cget("text")=="내 프로필")
                    self.assertTrue(shortcut.winfo_ismapped());self.assertGreaterEqual(shortcut.winfo_width(),shortcut.winfo_reqwidth())
                    atlas=next(v for v in descendants(w.nav) if isinstance(v,(ttk.Button,tk.Button)) and v.cget("text")=="기능 도감")
                    self.assertTrue(atlas.winfo_ismapped());self.assertGreaterEqual(atlas.winfo_width(),atlas.winfo_reqwidth())
                    shortcut.invoke();w.update();self.assertEqual(w.page,"profile")
                    with patch("app.simpledialog.askstring",return_value="2000-12-25"):button("생년월일 설정")
                    born=next(v for v in descendants(w.content) if isinstance(v,tk.Label) and "2000년 12월 25일생" in v.cget("text"))
                    self.assertIn("만 26세",born.cget("text"));self.assertTrue(born.winfo_ismapped())
                    self.assertEqual(festivals.load(w.store)["birthday"],"12-25")
                    self.assertEqual(festivals.collected(festivals.load(w.store),"birthday"),[w.day])
                    w.show("home");w.update()
                    born_home=next(v for v in descendants(w.content) if isinstance(v,tk.Label) and "2000년 12월 25일생" in v.cget("text"))
                    self.assertIn("만 26세",born_home.cget("text"));self.assertTrue(born_home.winfo_ismapped())
                    self.assertGreaterEqual(born_home.winfo_width(),born_home.winfo_reqwidth())
                    self.assertLessEqual(born_home.winfo_rooty()+born_home.winfo_height(),w.footer.winfo_rooty())
                    w.show("settings");w.update();button("소리 설정")
                    dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel))
                    sliders=[v for v in descendants(dialog) if isinstance(v,tk.Scale)]
                    self.assertEqual(len(sliders),3);sliders[0].set(15)
                    save=next(v for v in descendants(dialog) if isinstance(v,ttk.Button) and v.cget("text")=="저장")
                    self.assertTrue(save.winfo_ismapped());save.invoke();w.update()
                    self.assertEqual(w.store.get("sound_music"),"15")
                    self.assertEqual(w.store.get("sound_enabled"),"0")
                    w.show("feature_atlas");w.update();button("대도서관");button("백과사전")
                    self.assertEqual(w.page,"library")
                    for title,cat in (("별의 복사 에너지","자연과학"),("철학의 인식론","인문·철학")):
                        w.store.save(w.day,[dict(title=title,category=cat,subcategory=title,body=title,source="자료")],daily=False)
                    for r in w.store.rows("SELECT id FROM knowledge"):w.store.learn(r["id"],w.day)
                    w.show("library");w.update();button("기록 보기")
                    self.assertTrue(any(isinstance(v,tk.Text) and "source_link" in v.tag_names() for v in descendants(w.content)))
                    button("도감 보기")
                    w.show("activity");w.update()
                    r=life.put_activity(w.store,w.day,"공부","테스트 활동",45,0,"",w.day)
                    w.show("activity");w.update();button("선택")
                    button("수정");dialog=next(v for v in w.winfo_children() if isinstance(v,tk.Toplevel));dialog.destroy()
                    button("목록 보기");self.assertTrue(any(isinstance(v,ttk.Treeview) and v.winfo_ismapped() for v in descendants(w.content)))
                    life_story.put_goal(w.store,"건강","장기","목표 테스트","설명","",20,w.day)
                    w.show("journey");w.update();button("기록 보기");button("목록 보기")
                    self.assertTrue(any(isinstance(v,ttk.Treeview) and v.winfo_ismapped() for v in descendants(w.content)))
                    # Museum entry and filter preserve explicit selection, not entire store.
                    from omni import cloud_state
                    w.store.note("secret museum note")
                    w.show("world_museum");w.update();button("나의 인생 박물관")
                    self.assertEqual(w.page,"life_museum")
                    start=next(v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")=="관람 시작")
                    self.assertTrue(start.instate(["disabled"]))
                    box=next(v for v in descendants(w.content) if isinstance(v,tk.Listbox))
                    n=next(i for i in range(box.size()) if "별의 복사 에너지" in box.get(i))
                    box.selection_set(n);box.event_generate("<<ListboxSelect>>");w.update()
                    group=next(v for v in descendants(w.content) if isinstance(v,ttk.Combobox) and "지식 전시관" in v.cget("values"))
                    group.set("활동의 발자취");group.event_generate("<<ComboboxSelected>>");w.update()
                    n=next(i for i in range(box.size()) if "테스트 활동" in box.get(i))
                    box.selection_set(n);box.event_generate("<<ListboxSelect>>");w.update()
                    self.assertFalse(start.instate(["disabled"]))
                    before=cloud_state.snapshot(w.store)
                    # Startup's silent update check is not part of this interaction fixture.
                    w.update_busy=False
                    start.invoke();w.update()
                    win=w._visitor_window;self.assertIsNotNone(win)
                    self.assertTrue(win.winfo_viewable());self.assertEqual(w.state(),"withdrawn")
                    labels=[v.cget("text") for v in descendants(win) if isinstance(v,tk.Label)]
                    self.assertIn("별의 복사 에너지",labels);self.assertIn("테스트 활동",labels)
                    self.assertNotIn("철학의 인식론",labels);self.assertFalse(any("secret museum note" in x for x in labels))
                    record=next(v for v in descendants(win) if isinstance(v,tk.Button) and v.cget("text")=="전시 보기")
                    self.assertTrue(record.winfo_ismapped());record.invoke();w.update()
                    detail=next(v for v in descendants(win) if isinstance(v,tk.Text))
                    self.assertEqual(detail.cget("state"),"disabled");self.assertIn("별의 복사 에너지",detail.get("1.0","end"))
                    next(v for v in descendants(win) if isinstance(v,tk.Button) and v.cget("text")=="관람 종료").invoke();w.update()
                    self.assertIsNone(w._visitor_window);self.assertEqual(w.state(),"normal")
                    self.assertEqual(cloud_state.snapshot(w.store),before)
                    button("선택 모두 해제");self.assertTrue(start.instate(["disabled"]))
                    from datetime import date
                    # Entry from the record hall, period switching, metric selection and no data writes.
                    life.put_activity(w.store,"2026-11-20","운동","지난달 러닝",50,8,"",w.day)
                    before=cloud_state.snapshot(w.store)
                    w.show("world_archive");w.update();button("인생 결산")
                    self.assertEqual(w.page,"life_report")
                    self.assertEqual(w._report_date,date(2026,12,1))
                    self.assertTrue(any(isinstance(v,tk.Label) and v.cget("text")=="2026년 12월" for v in descendants(w.content)))
                    charts=[v for v in descendants(w.content) if isinstance(v,tk.Canvas) and hasattr(v,"_report_values")]
                    self.assertEqual(len(charts),1);self.assertEqual(sum(charts[0]._report_values),1)
                    selector=next(v for v in descendants(w.content) if isinstance(v,ttk.Combobox) and "활동 시간" in v.cget("values"))
                    selector.set("활동 시간");selector.event_generate("<<ComboboxSelected>>");w.update()
                    self.assertEqual(sum(charts[0]._report_values),45)
                    button("‹ 이전");self.assertEqual(w._report_date,date(2026,11,1))
                    button("다음 ›");self.assertEqual(w._report_date,date(2026,12,1))
                    button("연간");self.assertEqual(w._report_date,date(2026,1,1))
                    charts=[v for v in descendants(w.content) if isinstance(v,tk.Canvas) and hasattr(v,"_report_values")]
                    self.assertEqual(len(charts[0]._report_values),12);self.assertEqual(sum(charts[0]._report_values),95)
                    for v in descendants(w.content):
                        if isinstance(v,ttk.Button) and v.winfo_ismapped():
                            self.assertGreaterEqual(v.winfo_width(),v.winfo_reqwidth(),v.cget("text"))
                            self.assertGreaterEqual(v.winfo_height(),v.winfo_reqheight(),v.cget("text"))
                            self.assertLessEqual(v.winfo_rooty()+v.winfo_height(),w.footer.winfo_rooty())
                    button("월간");self.assertEqual(w._report_date,date(2026,12,1))
                    self.assertEqual(cloud_state.snapshot(w.store),before)
                    button("인생 발자취");self.assertEqual(w._adventure_mode,"footprints")
                    button("인생 결산");self.assertEqual(w.page,"life_report")
                    w.show("feature_atlas");w.update();button("인생 기록관");button("인생 결산");self.assertEqual(w.page,"life_report")
                    from omni import engine_bridge
                    from unittest.mock import Mock
                    w.show("home");w.update()
                    w.update_busy=False
                    fake=Mock();fake.poll.return_value=None
                    with patch("omni.engine_bridge.command",return_value=["mock-godot"]),patch("omni.engine_bridge.spawn",return_value=fake):
                        button("Godot 서재 베타")
                    preview=w._engine_preview;folder=preview.folder
                    self.assertTrue((folder/"room.png").is_file())
                    engine_bridge.atomic_json(folder/"request.json",{"protocol":1,"nonce":preview.nonce,"page":"learn"})
                    w.poll_engine_preview();w.update()
                    self.assertEqual(w.page,"learn");self.assertIsNone(w._engine_preview)
                    self.assertFalse(folder.exists())
                    self.assertEqual(cloud_state.snapshot(w.store),before)
                    # Default engine launch waits for confirmed storage and the ready handshake.
                    w.show("home");w.update();w.update_busy=False;w.cloud_mode_unconfirmed=False
                    w._native_start_pending=True;w._startup_update_done=True
                    fake=Mock();fake.poll.return_value=None
                    with patch("omni.engine_bridge.command",return_value=["mock-godot"]),patch("omni.engine_bridge.spawn",return_value=fake):
                        w.maybe_open_default_engine()
                    preview=w._engine_preview;folder=preview.folder
                    self.assertFalse(w._native_hidden)
                    engine_bridge.atomic_json(folder/"ready.json",{"protocol":1,"nonce":"wrong"})
                    w.poll_engine_preview();self.assertFalse(w._native_hidden)
                    engine_bridge.atomic_json(folder/"ready.json",{"protocol":1,"nonce":preview.nonce})
                    w.poll_engine_preview();w.update()
                    self.assertTrue(w._native_hidden);self.assertEqual(w.state(),"withdrawn")
                    fake.poll.return_value=1
                    w.poll_engine_preview();w.update()
                    self.assertFalse(w._native_hidden);self.assertEqual(w.state(),"normal");self.assertIsNone(w._engine_preview)
                    self.assertEqual(cloud_state.snapshot(w.store),before)
                    w.store.set("startup_ui","legacy")
                    w._native_start_pending=True
                    with patch.object(w,"open_engine_preview") as opened:
                        w.maybe_open_default_engine();opened.assert_not_called()
                    w.store.set("startup_ui","godot")
                    fake=Mock();fake.poll.return_value=None
                    with patch("omni.engine_bridge.command",return_value=["mock-godot"]),patch("omni.engine_bridge.spawn",return_value=fake):
                        w.open_engine_preview()
                    preview=w._engine_preview
                    engine_bridge.atomic_json(preview.folder/"request.json",{"protocol":1,"nonce":preview.nonce,"page":"exit"})
                    with patch.object(w,"close",return_value=False) as close:
                        w.poll_engine_preview();close.assert_called_once()
                    self.assertFalse(w._native_hidden);self.assertEqual(cloud_state.snapshot(w.store),before)
                    self.assertFalse(errors,errors)
            finally:w.dismiss_reward();w.store.close();w.destroy()

if __name__=="__main__":unittest.main()
