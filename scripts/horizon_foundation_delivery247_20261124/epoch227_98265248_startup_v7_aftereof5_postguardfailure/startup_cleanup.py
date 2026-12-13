"""Pure PID1 command identity check used before any fixture stop."""
import re,shlex

def command(owner,inv,unit,bootstrap,plan):
 assert owner['InvocationID']==inv['producer_invocation_id'] and inv['unit']==unit
 assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['InvocationID'],16)
 text=owner['ExecStart'];paths=re.findall(r'(?:\{|;)\s*path=([^;]+);',text)
 args=re.findall(r'argv\[\]=([^;]+);',text)
 assert len(paths)==len(args)==1 and paths[0].strip()=='/usr/bin/python3'
 assert shlex.split(args[0])==['/usr/bin/python3','-IB',bootstrap['path'],'mount',plan['path'],plan['sha256']]
 assert text.count('ignore_errors=no')==1 and 'ignore_errors=yes' not in text
 return True
