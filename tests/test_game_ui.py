"""Check that visible action controls update the game immediately."""
import tempfile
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
        with tempfile.TemporaryDirectory() as tmp,patch("omni.core.data_dir",return_value=Path(tmp)),patch("omni.chatgpt.load",return_value={}),patch("omni.chatgpt.storage_error",return_value=""),patch("omni.updater.check",return_value=None):
            try:w=app.Omni()
            except tk.TclError:self.skipTest("GUI display unavailable")
            try:
                w.geometry("1000x650+0+0");w.update()
                items=[dict(title=f"지식 {i}",category=c,subcategory="학문",body="아주 긴 지식 설명\n"*100,source="참고 자료") for i,c in enumerate(core.CATEGORIES[:3])]
                gift=dict(title="테스트 선물",category=core.GIFT_CATEGORIES[0],body="소장품 설명\n"*100,source="참고 자료")
                w.store.save(w.day,items,gift)
                def button(label):
                    matches=[v for v in descendants(w.content) if isinstance(v,ttk.Button) and v.cget("text")==label]
                    self.assertEqual(len(matches),1,label);b=matches[0]
                    self.assertTrue(b.winfo_ismapped(),label)
                    self.assertGreater(b.winfo_height(),10)
                    self.assertLess(b.winfo_rooty()+b.winfo_height(),w.winfo_rooty()+w.winfo_height(),label)
                    self.assertLess(b.winfo_rooty(),w.winfo_rooty()+350,label)
                    return b
                w.show("learn");w.update();button("학습 완료 (+10 EXP)").invoke();w.update()
                self.assertEqual(w.store.stats()[:2],(1,0))
                w.show("library");w.update()
                self.assertTrue(any(isinstance(v,tk.Label) and "지식 0" in v.cget("text") for v in descendants(w.content)))
                w.show("map");w.update()
                self.assertTrue(any(isinstance(v,tk.Label) and "발견한 별  1개" in v.cget("text") for v in descendants(w.content)))
                w.show("gift");w.update()
                with patch("app.messagebox.showinfo"):
                    button("선물 열기 (+10 EXP)").invoke()
                w.update()
                self.assertEqual(w.page,"collection")
                self.assertEqual(w.store.stats()[:2],(1,1))
                self.assertTrue(any(isinstance(v,tk.Label) and "테스트 선물" in v.cget("text") for v in descendants(w.content)))
                w.show("gift");w.update()
                self.assertEqual(len(w.store.rows("SELECT * FROM gifts WHERE claimed=0 AND day=?",(w.day,))),0)
            finally:
                w.store.close();w.destroy()

if __name__=="__main__":unittest.main()
