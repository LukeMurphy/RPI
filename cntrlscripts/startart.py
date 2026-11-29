import time
import threading
import os
import subprocess
from subprocess import check_output

# used for Linux machines that stall auto-launched pyhon scripts ....

os.environ["DISPLAY"] = ":0"
initPath = "/home/daemon116/Documents/startart.sh"
timeToCheck = 30

def runScript(arg="startup"):
    global initPath, timeToCheck
    try:
        if arg == "cron":
            for procName in ["player.py", "cron.py", "sequencer.v2.py"]:
                subprocess.run([f"ps -ef | pgrep -f {procName} | xargs kill -9"], shell=True, check=True)
            # os.system("ps -ef | pgrep -f player.py | xargs kill -9")
            # os.system("ps -ef | pgrep -f cron.py | xargs kill -9")
            # os.system("ps -ef | pgrep -f sequencer.v2.py | xargs kill -9")
        execCmd = f"{initPath}"
        print(execCmd)
        subprocess.run(execCmd, shell=True, check=True)
        # os.system(execCmd)
    except Exception as e:
        print("There was an issue:")
        print(e)
    # end try
    time.sleep(timeToCheck)
    if arg != "cron":
        runScript("cron")


runScript("startup")
