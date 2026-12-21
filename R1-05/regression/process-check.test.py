"""Ownership checks use OS substitutes; this test never sends a signal."""
import unittest
from pathlib import Path
from unittest.mock import patch
import process_check as target

profile='/tmp/noteonce-unique-test-profile'
cases=[
 ('darwin exact PID/profile','darwin',[701],701,[profile],True),
 ('darwin wrong PID','darwin',[701],702,[profile],False),
 ('darwin wrong profile','darwin',[701],701,[profile+'-other'],False),
 ('darwin duplicate flags','darwin',[701],701,[profile,profile],False),
 ('darwin conflicting flags','darwin',[701],701,[profile,'/tmp/other'],False),
 ('darwin absent flag','darwin',[701],701,[],False),
 ('darwin ambiguous PIDs','darwin',[701,702],701,[profile],False),
 ('darwin PID one','darwin',[1],1,[profile],False),
 ('linux exact PID/profile','linux',[701],701,[profile],True),
 ('linux wrong profile','linux',[701],701,[profile+'-other'],False),
 ('linux duplicate flags','linux',[701],701,[profile,profile],False),
 ('linux conflicting flags','linux',[701],701,[profile,'/tmp/other'],False),
 ('unsupported OS','freebsd',[701],701,[profile],False),
]
class ProcessOwnershipTests(unittest.TestCase):
 def test_profile_ownership(self):
  for label,system,pids,observed,profiles,allowed in cases:
   with self.subTest(case=label):
    args=['/test/Chromium']+['--user-data-dir='+p for p in profiles]+['--remote-debugging-pipe']
    def read_bytes(path):
     self.assertEqual(system,'linux')
     self.assertEqual(path,Path('/proc/'+str(pids[0])+'/cmdline'))
     return bytes([0]).join(x.encode() for x in args)+bytes([0])
    def inspect_command(argv,**kwargs):
     self.assertEqual(argv,['ps','-ww','-p',str(pids[0]),'-o','pid=','-o','command='])
     self.assertEqual(kwargs,dict(text=True,timeout=5))
     return str(observed)+' '+' '.join(args)+'\n'
    with patch.object(target.sys,'platform',system),patch.object(Path,'read_bytes',read_bytes),patch.object(target.subprocess,'check_output',inspect_command):
     processes=[dict(type='browser',id=p) for p in pids]
     if allowed:
      self.assertEqual(target.checked_browser_pid(processes,profile),pids[0])
     else:
      with self.assertRaises(ValueError):
       target.checked_browser_pid(processes,profile)

 def test_ambiguous_whitespace_profile(self):
  # Even quoted ps output cannot prove a whitespace-containing argv boundary.
  with patch.object(target.sys,'platform','darwin'),patch.object(target.subprocess,'check_output',return_value='701 /test/Chromium --user-data-dir="/tmp/noteonce space"') as inspect:
   with self.assertRaises(ValueError):
    target.checked_browser_pid([dict(type='browser',id=701)],'/tmp/noteonce space')
   inspect.assert_not_called()

if __name__=='__main__':
 unittest.main(verbosity=2)
