"""用虛擬終端機試跑簽署腳本，像真人一樣等到詢問才輸入。用法：try.py <腳本> <暫時的家目錄>"""
import os, pty, sys
env = {**os.environ, 'HOME': sys.argv[2]}
pid, fd = pty.fork()
if pid == 0:
    os.execvpe('bash', ['bash', sys.argv[1]], env)
seen, asked = b'', 0
while True:
    try:
        data = os.read(fd, 4096)
    except OSError:
        break
    if not data:
        break
    sys.stdout.buffer.write(data); sys.stdout.flush()
    seen += data.lower()
    while seen.count(b'password:') + seen.count(b'passphrase for keystore:') > asked:
        os.write(fd, b'throwaway\n'); asked += 1
sys.exit(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))
