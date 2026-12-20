"""Enter one key in this console. Do not persist it or pass it on the command line."""
import getpass, os, runpy, sys, warnings
from pathlib import Path

def main():
    if not sys.stdin.isatty():
        raise SystemExit("Use a Windows terminal for hidden input.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        secret=getpass.getpass("Groq API key (hidden, Enter to cancel): ").strip()
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        raise SystemExit("Cancelled.")
    if not secret:
        return
    if not secret.isascii() or not secret.isprintable() or " " in secret:
        raise SystemExit("Invalid key format.")
    path=Path(__file__).with_name("JarvisHUD.py")
    sys.argv=[str(path),"--profile=auto"]
    os.environ["JARVIS_SESSION_GROQ"]=secret
    try:
        runpy.run_path(str(path),run_name="__main__")
    finally:
        os.environ.pop("JARVIS_SESSION_GROQ",None)

if __name__=="__main__":
    main()
