"""Select a Jarvis model at startup without storing API keys in this file."""
from pathlib import Path
import subprocess
import sys
import json
import urllib.request

ROOT=Path(__file__).resolve().parent
HUD=ROOT/'JarvisHUD.py'
def local_ready(name):
    try:
        class LocalOnly(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*a):return None
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalOnly())
        with opener.open('http://127.0.0.1:11434/api/tags',timeout=2) as res:
            return any(m.get('name')==name for m in json.load(res)['models'])
    except (OSError,KeyError,ValueError,TypeError,AttributeError):return False

async def probe(h,mode):
    """Read model metadata only, without submitting a conversation."""
    if mode=='gemini':
        url="https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000"
        headers={"x-goog-api-key":h.GEMINI_KEY}
    elif mode in ('auto','groq','fast','qwen'):
        url="https://api.groq.com/openai/v1/models"
        headers={"Authorization":"Bearer "+h.setting("GROQ_API_KEY")}
    else:
        return False,"Unknown cloud provider."
    try:
        async with h.ClientSession(timeout=h.ClientTimeout(total=6)) as session:
            async with session.get(url,headers=headers,allow_redirects=False) as response:
                if response.status in (401,403):return False,"Access denied. Check the saved key and provider permissions."
                if response.status==429:return False,"Provider rate limit reached. Try later."
                if response.status!=200:return False,"Catalog unavailable (HTTP "+str(response.status)+")."
                data=await response.json(content_type=None)
        if mode=="gemini":
            found=any(m.get("name","").startswith("models/gemini-") and "flash" in m["name"] and "generateContent" in m.get("supportedGenerationMethods",[]) for m in data["models"])
            if found:return True,"Gemini Flash listed."
        else:
            models={m["id"] for m in data["data"] if m.get("active",True)}
            options=("groq","fast") if mode=="auto" else (mode,)
            available=[h.PROFILES[m][1] for m in options if h.PROFILES[m][1] in models]
            if available:return True,"Available on Groq: "+", ".join(available)
        return False,"Selected model missing from the catalog."
    except (h.ClientError,OSError,TimeoutError,ValueError,KeyError,AttributeError,TypeError):
        return False,"Model list could not be verified. Check network access for Jarvis Python."

def select_profile(h):
    free="--free-menu" in sys.argv
    choices=[
        ('auto','Groq Auto    Adaptive GPT-OSS 120B / 20B'),
        ('groq','Groq         GPT-OSS 120B'),
        ('fast','Groq         GPT-OSS 20B'),
        ('qwen','Groq         Qwen 3.8 27B'),
        ('gemini','Google       Gemini Flash'),
        ('openai','OpenAI       GPT-5.4 mini (API billing)'),
        ('claude','Claude       Haiku 4.5 (API billing)'),
        ('ollama','Ollama       '+(h.setting("JARVIS_OLLAMA_MODEL") or h.PROFILES["ollama"][1])+' (local chat)')]
    print('\n  JARVIS  /  80     Choose a conversation model\n')
    if free:
        print("  Provider plans, quotas and billing settings apply. Check before use.")
        print("  The startup check reads the model list without sending your chat.")
    ready={}
    for i,(mode,name) in enumerate(choices,1):
        if free and mode in ('openai','claude'):continue
        if mode=='gemini':msg='' if h.GEMINI_KEY else 'Needs Gemini key'
        elif mode=='ollama':msg='' if local_ready((h.setting("JARVIS_OLLAMA_MODEL") or h.PROFILES["ollama"][1])) else 'Needs running server and model'
        else:
            key=h.PROFILES['groq' if mode=='auto' else mode][3]
            msg='' if h.setting(key) else 'Needs '+key
        ready[str(i)]=not msg
        print(f'  {i}   {name:<45} {msg or "Configured"}')
    print('\n  Chat and relevant context go to the selected provider.')
    print('  Memory is separate for each provider. Screen analysis uses Gemini.')
    print('  Search and Google tools can still use the internet in local chat mode.')
    print('  Stop an existing Jarvis window with Ctrl+C before starting another.')
    print('  Enter starts Groq Auto. B runs offline checks. T1 tests option 1 with API quota. Q exits.')
    if '--list' in sys.argv:raise SystemExit(0)
    while True:
        reply=input('\n  Model number or test > ').strip().lower() or '1'
        if reply=='b':
            result=subprocess.run([sys.executable,'-I','-B',str(HUD),'--offline-check'],cwd=ROOT)
            if result.returncode:print('  Offline checks did not all pass.')
            continue
        if reply=='q':raise SystemExit(0)
        test=reply.startswith('t')
        index=reply[1:] if test else reply
        if not ready.get(index):
            print('  Select a configured number. Restart this menu after setup.')
            continue
        mode=choices[int(index)-1][0]
        args=[sys.executable,'-I','-B','-u',str(HUD),'--profile='+mode]
        if test:
            print('  Testing four sample questions. Uses API quota. No private records.')
            subprocess.run(args+['--quality-test'],cwd=ROOT)
            continue
        if free and mode!='ollama':
            ok,info=h.asyncio.run(probe(h,mode))
            print("  "+info)
            if not ok and input("  Start anyway for local shortcuts? [y/N] ").strip().lower()!='y':
                continue
        return mode
