"""Account snapshot synchronization with compare-and-swap and exclusive write lease.

The UI must serialize calls and stop writes/generation when CloudConflict is raised.
Network calls are intentionally separate from Tk; do not use a Tk-owned SQLite connection
from a background thread.
"""
from . import cloud_state as state

class CloudConflict(RuntimeError):pass

class Sync:
    def __init__(self,client,store):
        self.client=client
        self.store=store
        self.rev=None
        self.base=None
        self.active=False
        self.generating=False
    def _remember(self,revision,data):
        self.rev=int(revision)
        self.base=state.digest(data)
        # Non-shared metadata stays on this device.
        with self.store.db:
            self.store.db.executemany("INSERT OR REPLACE INTO settings VALUES (?,?)",
                (("cloud_revision",str(self.rev)),("cloud_digest",self.base)))
    def attach(self,initial=None):
        """Get exclusive writer lease; restore only after checking for unsynced local changes.

        initial is an explicit first-account migration snapshot. Never import local history
        into a populated cloud account and never silently discard an unsynced cache.
        """
        remote=self.client.acquire()
        if not remote.get("ok"):raise CloudConflict("다른 PC에서 계정을 사용 중입니다. 해당 PC의 저장 및 종료 후 다시 시도하세요.")
        try:
            revision=int(remote["revision"]);data=remote.get("snapshot")
            local=state.snapshot(self.store);localhash=state.digest(local)
            prior=self.store.get("cloud_digest")
            prior_rev=self.store.get("cloud_revision")
            if data is None:
                # Only a fresh cloud account may adopt personal local data.
                if prior:raise CloudConflict("클라우드 기록이 사라졌습니다. 로컬 기록을 보존했습니다.")
                if initial is not None:state.restore(self.store,initial);local=state.snapshot(self.store)
                self.rev=revision;self.base=None;self.active=True
                self.flush()
            else:
                remotehash=state.digest(data)
                if localhash==remotehash:
                    self._remember(revision,data)
                elif prior and localhash!=prior:
                    # No automatic last-writer-wins. If remote is unchanged, safely retry local upload.
                    if prior_rev==str(revision) and prior==remotehash:
                        self.rev=revision;self.base=prior;self.active=True;self.flush()
                    else:raise CloudConflict("다른 PC의 변경과 저장되지 않은 로컬 기록이 충돌했습니다. 두 기록을 보존했습니다.")
                elif not prior and (any(local["tables"][k] for k in ("knowledge","notes","growth")) or any(row.get("title") for row in local["tables"]["gifts"])):
                    raise CloudConflict("기존 로컬 기록과 클라우드 기록이 모두 있습니다. 자동 덮어쓰기를 중단했습니다.")
                else:
                    state.restore(self.store,data)
                    self._remember(revision,data)
            self.active=True
        except Exception:
            self.active=False
            try:self.client.release()
            except Exception:pass
            raise
    def heartbeat(self):
        if not self.active:raise CloudConflict("클라우드 쓰기 권한이 없습니다.")
        remote=self.client.acquire()
        if not remote.get("ok") or int(remote["revision"])!=self.rev:
            self.active=False
            raise CloudConflict("다른 PC가 데이터를 변경했습니다. 현재 기록을 보존하고 재연결하세요.")
        return self.rev
    def flush(self,finish_generation=False):
        if not self.active:raise CloudConflict("클라우드에 다시 연결해야 합니다. 변경 사항은 로컬에 보존됩니다.")
        data=state.snapshot(self.store)
        if state.digest(data)==self.base and not finish_generation:return False
        result=self.client.save(self.rev,data,finish_generation)
        if not result.get("ok"):
            self.active=False;raise CloudConflict("서버 버전이 달라 저장을 중단했습니다. 현재 기록은 로컬에 보존됩니다.")
        self._remember(result["revision"],data)
        if finish_generation:self.generating=False
        return True
    def begin(self):
        if self.generating:return False
        self.heartbeat()
        self.flush()
        if not self.client.begin_generation(self.rev):return False
        self.generating=True;return True
    def finish(self,success):
        if not self.generating:return
        if success:self.flush(finish_generation=True)
        else:
            self.client.end_generation();self.generating=False
    def close(self):
        if self.generating:raise CloudConflict("AI 작업 중입니다. 작업 완료 후 종료하세요.")
        if self.active:
            self.heartbeat();self.flush();self.client.release()
        self.active=False
