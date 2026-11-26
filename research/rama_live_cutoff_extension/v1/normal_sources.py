"""Reuse the normal Firefox workstation in a new isolated output namespace.

Only trusted pointer/keyboard operations and observations are exposed. The old
implementation and all its receipts remain byte-identical. No credential, cookie,
header, proxy or browser-identity manipulation is performed.
"""
import base64
from pathlib import Path
from paper_trading.b3_config import ROOT
from paper_trading.b2_browser import Browser
import research.qualification_b48.closure_v3 as workstation

OUT=ROOT/'outputs/rama_live_cutoff_extension/v1'
def viewport_shot(self,name):
    data=self.cmd('browsingContext.captureScreenshot',dict(context=self.context,origin='viewport'))['data']
    (self.out/name).write_bytes(base64.b64decode(data))
if __name__=='__main__':
    workstation.OUT=OUT/'official_browser'
    workstation.OUT.mkdir(parents=True,exist_ok=False)
    Browser.screenshot=viewport_shot
    workstation.interactive_browser()
