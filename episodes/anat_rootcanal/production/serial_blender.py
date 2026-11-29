"""Run one Blender job under nice on the workstation's shared anatomy render slot."""
import fcntl
import os
import re
import subprocess
import sys
import time

binary='/Applications/Blender.app/Contents/MacOS/Blender'
background=re.compile(r'^\s*\d+\s+/Applications/Blender[.]app/Contents/MacOS/[Bb]lender (?:.* )?(?:-b|--background)(?: |$)',re.MULTILINE)
with open(f'/tmp/verdict-anat-blender-{os.getuid()}.lock','a') as slot:
    fcntl.flock(slot,fcntl.LOCK_EX)
    while background.search(subprocess.check_output(['ps','-axo','pid=,args='],text=True)):
        time.sleep(3)
    os.set_inheritable(slot.fileno(),True)
    os.execv('/usr/bin/nice',['nice','-n','10',binary,'-b','--factory-startup','-t','8',*sys.argv[1:]])
