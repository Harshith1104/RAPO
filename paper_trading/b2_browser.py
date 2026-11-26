"""Firefox trusted-input test utility; never submits direct API mutations."""
import base64,json,subprocess,tempfile,time
from pathlib import Path
from websockets.sync.client import connect

class Browser:
    def __init__(self,out):self.out=Path(out);self.out.mkdir(parents=True,exist_ok=True);self.events=[];self.seq=0;self.navigation_windows=[]
    def __enter__(self):
        self.profile=tempfile.TemporaryDirectory(prefix='b2-firefox-');self.log=(self.out/'firefox.log').open('w')
        self.process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',self.profile.name,'--remote-debugging-port','9232','about:blank'],stdout=self.log,stderr=self.log)
        for _ in range(150):
            try:self.ws=connect('ws://127.0.0.1:9232/session',proxy=None,open_timeout=1,legacy=True);break
            except OSError:time.sleep(.1)
        self.capabilities=self.cmd('session.new',{'capabilities':{}})
        self.cmd('session.subscribe',{'events':['log.entryAdded','network.responseCompleted','network.fetchError']})
        self.context=self.cmd('browsingContext.create',{'type':'tab'})['context'];self.viewport(1500,1050)
        return self
    def cmd(self,method,params):
        self.seq+=1;self.ws.send(json.dumps(dict(id=self.seq,method=method,params=params)))
        while True:
            r=json.loads(self.ws.recv(timeout=30))
            if 'method' in r:self.events.append(r)
            if r.get('id')==self.seq:
                if r.get('type')=='error':raise RuntimeError(r)
                return r['result']
    def js(self,expr):
        r=self.cmd('script.evaluate',dict(expression=expr,target={'context':self.context},awaitPromise=True))
        if r.get('type')=='exception':raise RuntimeError(r)
        return r['result'].get('value')
    def wait(self,expr):
        for _ in range(250):
            if self.js(expr):return
            time.sleep(.1)
        raise AssertionError(expr+'\n'+self.js('document.body.innerText'))
    def text(self,text):self.wait('!!document.body && document.body.innerText.includes('+json.dumps(text)+')')
    def goto(self,path='/'):
        start=int(time.time()*1000)
        self.cmd('browsingContext.navigate',dict(context=self.context,url='http://127.0.0.1:5174'+path,wait='complete'))
        self.navigation_windows.append((start,int(time.time()*1000)))
    def viewport(self,w,h):self.cmd('browsingContext.setViewport',dict(context=self.context,viewport=dict(width=w,height=h)))
    def click(self,expr):
        p=json.loads(self.js("(()=>{const e="+expr+";if(!e||e.disabled)throw Error('Missing/disabled control');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return JSON.stringify({x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)})})()"))
        self.cmd('input.performActions',dict(context=self.context,actions=[dict(type='pointer',id='mouse',parameters={'pointerType':'mouse'},actions=[dict(type='pointerMove',**p,duration=0),dict(type='pointerDown',button=0),dict(type='pointerUp',button=0)])]))
    def button(self,label):return "[...document.querySelectorAll('button')].find(x=>x.textContent.trim().startsWith("+json.dumps(label)+"))"
    def press(self,values):self.cmd('input.performActions',dict(context=self.context,actions=[dict(type='key',id='keyboard',actions=[a for v in values for a in (dict(type='keyDown',value=v),dict(type='keyUp',value=v))])]))
    def fill(self,selector,value):
        self.click('document.querySelector('+json.dumps(selector)+')')
        self.cmd('input.performActions',dict(context=self.context,actions=[dict(type='key',id='keyboard',actions=[dict(type='keyDown',value='\ue009'),dict(type='keyDown',value='a'),dict(type='keyUp',value='a'),dict(type='keyUp',value='\ue009')])]))
        self.press(list(str(value)));self.press(['\ue004'])
    def screenshot(self,name):
        (self.out/name).write_bytes(base64.b64decode(self.cmd('browsingContext.captureScreenshot',dict(context=self.context,origin='document'))['data']))
    def __exit__(self,*args):
        (self.out/'events.json').write_text(json.dumps(self.events,indent=2))
        try:self.cmd('session.end',{})
        finally:
            self.ws.close()
            if self.process.poll() is None:self.process.terminate();self.process.wait(timeout=15)
            self.log.close();self.profile.cleanup()
