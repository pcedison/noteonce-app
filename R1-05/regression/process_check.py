"""Check ownership of a disposable Chromium profile without sending signals."""
import os,shlex,subprocess,sys
from pathlib import Path

def checked_browser_pid(processes,profile):
 pids=[x['id'] for x in processes if x['type']=='browser']
 if len(pids)!=1 or pids[0]<=1:
  raise ValueError('Expected one non-system Chromium browser PID')
 pid=pids[0]
 if sys.platform.startswith('linux'):
  args=[os.fsdecode(a) for a in Path('/proc/'+str(pid)+'/cmdline').read_bytes().split(bytes([0])) if a]
 elif sys.platform=='darwin':
  # ps does not preserve argv boundaries. Refuse ambiguous profile paths.
  if any(ch.isspace() for ch in profile):
   raise ValueError('Ambiguous profile path')
  observed,command=subprocess.check_output(['ps','-ww','-p',str(pid),'-o','pid=','-o','command='],text=True,timeout=5).strip().split(None,1)
  if observed!=str(pid):
   raise ValueError('Observed process PID does not match Chromium')
  args=shlex.split(command)
 else:
  raise ValueError('Unsupported process inspection platform')
 if [a for a in args if a.startswith('--user-data-dir=')]!=['--user-data-dir='+profile]:
  raise ValueError('Expected exactly the disposable Chromium profile')
 return pid
