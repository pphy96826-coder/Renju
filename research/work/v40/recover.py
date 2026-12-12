"""Retry exactly one known native timeout parser fault per step, never a referee failure."""
import os
import source_h8_rapfi_cert_v20 as N

def parser_fault(ms):
    return "Rapfi protocol: "+str(["ERROR Unknown command: TIMEOUT_TURN", "ERROR Unknown command: "+str(ms)])

class RecoveryNative(N.Native):
    restarts=0
    def step(self,p,ms,k,excluded=()):
        excluded=tuple(excluded)
        try:
            return super().step(p,ms,k,excluded)
        except RuntimeError as exc:
            if str(exc)!=parser_fault(ms) or self.restarts>=2:
                raise
            cap=getattr(self.e,'game_ply_cap',None)
            self.e.close()
            self.f.unlink(missing_ok=True)
            os.environ['RAPFI_PROOF_TAPE']=str(self.f)
            self.e=N.Deep(N.BINDIR/'pbrain-rapfi')
            self.e.game_ply_cap=cap
            self.restarts+=1
            N.report(dict(event='v40-native-cold-retry',at=N.seq(p),ms=ms,attempt=self.restarts))
        # New object, new reader, empty TT. Native.step resets its private tape.
        return super().step(p,ms,k,excluded)

