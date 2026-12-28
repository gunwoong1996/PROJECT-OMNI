"""OMNI account UI. Cloud identity is independent of the local AI identity."""
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from . import core, cloud_state, cloud_client, cloud_sync, vault
from .cloud_config import CONFIG

class CloudUI:
    def init_cloud(self):
        self.cloud=cloud_client.Client(CONFIG)
        self.cloud_sync=None
        self.cloud_pending=vault.record_path(self.cloud._vault_key()).exists()
        self.cloud_next=0
        self.cloud_finish_pending=None
        self.cloud_busy=False
        self.cloud_status="로그인하지 않음 · 이 PC에 저장"
        self.cloud_login_window=None

    def cloud_startup(self):
        if self.cloud_pending:
            self.show("settings")
            self.cloud_work("resume",self.cloud.resume)

    def cloud_work(self,action,fn):
        if self.cloud_busy:return
        self.cloud_busy=True
        self.status.set("OMNI 계정 서버 연결 중…")
        def worker():
            try:self.results.put(("cloud_result",action,fn(),None))
            except Exception as exc:self.results.put(("cloud_result",action,None,str(exc)))
        threading.Thread(target=worker,daemon=True).start()

    def cloud_attach(self):
        if not self.cloud.user_id:raise cloud_client.CloudError("OMNI 로그인이 필요합니다.")
        root=core.data_dir()
        legacy=self.store
        candidate=core.Store(cloud_state.account_db(root,CONFIG.url,self.cloud.user_id))
        sync=cloud_sync.Sync(self.cloud,candidate)
        initial=None
        try:
            remote=self.cloud.read()
            if remote.get("snapshot") is None and not candidate.get("cloud_digest"):
                if messagebox.askyesno("기존 기록 이전","이 PC의 기존 OMNI 기록을 새 계정으로 복사할까요?\n원본 기록은 이 PC에 그대로 보존됩니다.\n아니요: 새 기록으로 시작합니다."):
                    initial=cloud_state.snapshot(legacy)
                    # First migration only: AI configuration remains local to this PC.
                    for key in ("plan_model","plan_enabled","plan_paused","local_enabled","local_model","chatgpt_host_id"):
                        value=legacy.get(key)
                        if value:candidate.set(key,value)
            sync.attach(initial)
        except Exception:
            candidate.close()
            raise
        self.store=candidate
        legacy.close()
        self.cloud_sync=sync
        self.cloud_pending=False
        self.cloud_finish_pending=None
        self.cloud_next=time.monotonic()+20
        saved=self.cloud.persist()
        self.cloud_status="동기화됨 · "+self.cloud.session.get("email","")
        if not saved:self.cloud_status+=" · 자동 로그인 저장 실패"
        self.reload_device_preferences()
        self.store.sync(self.day or core.now().date().isoformat())
        self.store.prepare_review(self.day or core.now().date().isoformat())
        self.attempted.clear()
        self.show("home")
        self.status.set(self.cloud_status)
        self.auto()

    def cloud_result(self,action,result,error):
        self.cloud_busy=False
        if error:
            self.status.set("OMNI 계정: "+error)
            messagebox.showwarning("OMNI 계정",error)
            return
        if action in ("login","resume","recover"):
            if action=="resume" and not result:
                self.status.set("저장된 계정을 열 수 없습니다. OMNI 로그인을 다시 해 주세요.")
                return
            self.cloud_pending=True
            try:
                self.cloud_attach()
                if self.cloud_login_window and self.cloud_login_window.winfo_exists():
                    self.cloud_login_window.destroy()
            except Exception as exc:
                self.cloud.persist()
                self.cloud_status=str(exc)
                self.status.set(self.cloud_status)
                self.show("settings")
                messagebox.showwarning("OMNI 계정",str(exc))
        elif action=="signup":
            messagebox.showinfo("회원가입","이메일의 가입 확인 링크를 클릭한 뒤 OMNI 로그인 버튼으로 로그인하세요. 브라우저에서 localhost 연결 오류가 나더라도 이메일 인증이 완료되었을 수 있습니다.")
        elif action=="send_recovery":
            messagebox.showinfo("비밀번호 재설정","메일을 받을 수 있는 계정이면 재설정 링크가 전송됩니다. 링크를 클릭하지 말고 원본 링크 주소를 복사해 OMNI에 붙여 넣으세요.")

    def cloud_dialog(self):
        if self.busy or self.login_busy or self.update_busy or self.cloud_busy or self.source_pending:return
        if self.cloud_sync:
            self.cloud_reconnect();return
        if self.cloud.user_id:
            try:self.cloud_attach()
            except Exception as exc:messagebox.showwarning("OMNI 계정",str(exc))
            return
        if self.cloud_login_window and self.cloud_login_window.winfo_exists():
            self.cloud_login_window.lift();return
        win=tk.Toplevel(self);self.cloud_login_window=win
        win.title("OMNI 계정");win.transient(self);win.geometry("480x410");win.grab_set()
        f=ttk.Frame(win,padding=14);f.pack(fill="both",expand=True)
        ttk.Label(f,text="OMNI 계정 · 다른 PC에서도 같은 기록",font=("Malgun Gothic",12,"bold")).pack(anchor="w",pady=(0,12))
        email=tk.StringVar();password=tk.StringVar();code=tk.StringVar()
        for label,var,mask in (("이메일",email,""),("비밀번호 (8자 이상)",password,"*"),("비밀번호 재설정 링크 또는 코드",code,"")):
            ttk.Label(f,text=label).pack(anchor="w")
            ttk.Entry(f,textvariable=var,show="*" if var is code else mask).pack(fill="x",pady=(2,8))
        def run(action):
            if self.cloud_busy:return
            e=email.get().strip();p=password.get();c=code.get().strip()
            if "@" not in e or (action in ("signup","recover") and len(p)<8) or (action=="login" and not p) or (action=="recover" and not c):
                messagebox.showwarning("OMNI 계정","이메일, 비밀번호와 필요한 인증 코드를 확인하세요.",parent=win);return
            if action=="signup":
                self.cloud_work(action,lambda:self.cloud.signup(e,p))
            elif action=="login":
                self.cloud_work(action,lambda:self.cloud.login(e,p))
            elif action=="send_recovery":
                self.cloud_work(action,lambda:self.cloud.send_recovery(e))
            else:self.cloud_work(action,lambda:self.cloud.recover(e,c,p))
            password.set("");code.set("")
        row=ttk.Frame(f);row.pack(fill="x",pady=4)
        self.button(row,"로그인",lambda:run("login"),True).pack(side="left")
        self.button(row,"회원가입",lambda:run("signup")).pack(side="left",padx=4)
        self.button(f,"비밀번호 찾기 · 재설정 메일 받기",lambda:run("send_recovery")).pack(fill="x",pady=4)
        self.button(f,"재설정 링크로 비밀번호 변경",lambda:run("recover")).pack(fill="x",pady=4)
        ttk.Label(f,text="AI 연결은 각 PC의 설정에서 별도로 진행합니다.",wraplength=390).pack(anchor="w",pady=6)

    def cloud_reconnect(self):
        if self.cloud_busy or self.busy or self.source_pending:return
        if not self.cloud_sync:return self.cloud_dialog()
        try:
            if self.cloud_sync.active:self.cloud_sync.heartbeat()
            else:self.cloud_sync.attach()
            if self.cloud_finish_pending is not None:
                self.cloud_sync.finish(self.cloud_finish_pending);self.cloud_finish_pending=None
            self.cloud_sync.flush()
            self.cloud_status="동기화됨 · "+self.cloud.session.get("email","")
            self.status.set(self.cloud_status);self.show(self.page);self.auto()
        except Exception as exc:self.status.set(str(exc));messagebox.showwarning("OMNI 동기화",str(exc))

    def cloud_tick(self):
        if not self.cloud_sync or time.monotonic()<self.cloud_next:return
        self.cloud_next=time.monotonic()+20
        if not self.cloud_sync.active:return
        try:
            self.cloud_sync.heartbeat()
            if self.cloud_finish_pending is not None:
                self.cloud_sync.finish(self.cloud_finish_pending);self.cloud_finish_pending=None
            else:self.cloud_sync.flush()
            self.cloud_status="동기화됨 · "+self.cloud.session.get("email","")
        except Exception as exc:
            self.cloud_status="동기화 지연 · "+str(exc)
            self.status.set(self.cloud_status)

    def cloud_begin(self):
        if self.cloud_pending or self.cloud_busy:
            self.status.set("OMNI 계정 연결을 먼저 완료하세요.");return False
        if not self.cloud_sync:return True
        try:
            if not self.cloud_sync.active:raise cloud_sync.CloudConflict("현재 계정의 클라우드 저장 상태를 확인할 수 없습니다.")
            if self.cloud_finish_pending is not None or not self.cloud_sync.begin():
                self.status.set("계정에 다른 AI 작업 또는 미동기화 작업이 있습니다.");return False
            return True
        except Exception as exc:
            self.status.set(str(exc));return False

    def cloud_finish(self,success):
        if not self.cloud_sync:return
        try:self.cloud_sync.finish(success)
        except Exception as exc:
            self.cloud_finish_pending=success
            self.cloud_status="동기화 대기 · "+str(exc)
            self.status.set(self.cloud_status)

    def cloud_exit(self):
        if not self.cloud_sync:return True
        try:
            if not self.cloud_sync.active:raise cloud_sync.CloudConflict("현재 계정의 클라우드 저장 상태를 확인할 수 없습니다.")
            if self.cloud_finish_pending is not None:
                self.cloud_sync.finish(self.cloud_finish_pending);self.cloud_finish_pending=None
            self.cloud_sync.close()
            return True
        except Exception as exc:
            self.status.set(str(exc))
            return messagebox.askyesno("클라우드 저장 확인",str(exc)+"\n\n로컬 기록을 보존한 상태로 종료할까요? 다음 로그인 시 동기화를 다시 시도합니다.")

    def cloud_logout(self):
        if self.cloud_busy or self.busy or self.login_busy or self.update_busy or self.source_pending:return
        if not messagebox.askyesno("OMNI 로그아웃","이 PC의 OMNI 계정 연결을 해제할까요?\n클라우드 및 로컬 기록은 삭제하지 않습니다."):return
        if self.cloud_sync:
            try:
                if self.cloud_finish_pending is not None:self.cloud_sync.finish(self.cloud_finish_pending)
                if not self.cloud_sync.active:raise cloud_sync.CloudConflict("먼저 동기화를 다시 시도하세요. 미저장 기록은 이 PC에 보존됩니다.")
                self.cloud_sync.close()
            except Exception as exc:messagebox.showwarning("OMNI 로그아웃",str(exc));return
        try:self.cloud.forget()
        except OSError as exc:messagebox.showwarning("OMNI 로그아웃","세션 삭제 실패. 다시 시도하세요.");return
        if self.cloud_sync:
            self.store.close()
            self.store=core.Store(core.data_dir()/"omni.sqlite3")
        self.cloud=cloud_client.Client(CONFIG);self.cloud_sync=None;self.cloud_pending=False;self.cloud_finish_pending=None
        self.cloud_status="로그인하지 않음 · 이 PC에 저장"
        self.reload_device_preferences();self.attempted.clear()
        self.store.sync(self.day);self.store.prepare_review(self.day)
        self.show("settings")
        self.status.set("OMNI 로그아웃 완료 · 로컬 모드")

    def cloud_settings(self,parent):
        row=ttk.Frame(parent);row.pack(fill="x",pady=(0,6))
        ttk.Label(row,text="OMNI 계정 · "+self.cloud_status,wraplength=420).pack(side="left")
        if self.cloud_sync:
            self.button(row,"동기화",self.cloud_reconnect).pack(side="right")
        else:self.button(row,"OMNI 로그인 / 가입",self.cloud_dialog,True).pack(side="right")
        if self.cloud_sync or self.cloud_pending or self.cloud.user_id:
            self.button(row,"OMNI 로그아웃",self.cloud_logout).pack(side="right",padx=4)
