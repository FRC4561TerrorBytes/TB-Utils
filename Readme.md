# TB-Utils

Basic scripts and evergreen utilities that are interesting and potentially useful. RIO log downloader and countdown scripts copied from Spectrum 3847

## Copy Systemcore Logs
To run this script, do the following steps

1. Clone the repo
2. For the Python version, run `pip install -r requirements.txt`. The PowerShell version requires the Windows OpenSSH Client (`ssh.exe` and `scp.exe`); SSH key authentication is recommended to avoid a password prompt for each copied file.
3. Run `Python scripts/CopySCLogs.py` or, on Windows, `powershell -ExecutionPolicy Bypass -File scripts\CopySCLogs.ps1`
4. Access your data logs in `C:\Users\Documents\FRCLogs`

## Automatic RIO log copying on Windows

Run `scripts\WatchSCConnection.ps1` to monitor `systemcore@robot.local` for an SSH connection. The watcher runs the PowerShell log copier when port 22 becomes reachable, then waits for a disconnect before watching for the next connection.

To start it automatically at sign-in, create a shortcut in the Windows Startup folder (`shell:startup`) with this target, replacing the path with your local clone location:

`powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "C:\path\to\TB-Utils\scripts\WatchRIOConnection.ps1"`

## getMatchVideo
To get the video from a given match, do the following steps

1. Clone the repo
2. run `pip install -r requirements.txt`
3. Type `Python scripts/getMatchVideo.py $eventKey` into a terminal window, with an event key formatted like `2025nccmp_qm75` where the event and match number and type are specified. This data is available on [TheBlueAlliance](thebluealliance.com) in the URL for the page for any match. 
4. Access your videos in folder you cloned TB-Utils into

## getAllMatches
This script will pull all of the matches for a team at a given event

1. Clone the repo
2. run `pip install -r requirements.txt`
3. Type `Python scripts/getMatchVideo.py -t $teamKey -e $eventKey` into a terminal window, with an event key formatted like `2025nccmp` and team key like `frc4561` where the event and team number are specified. This data is available on [TheBlueAlliance](thebluealliance.com) in the URL for the page for any match. 
4. Access your videos in folder you cloned TB-Utils into

## getAllAutos
This script will pull all of the autonomous runs for a team at a given event. Run this on a Computer with a dedicated GPU, it will take too long to run on other PCs.

1. Clone the repo
2. run `pip install -r requirements.txt`
3. Type `Python scripts/getAllAutos.py -t $teamKey -y $yearkey` to pull and concatenate videos for every event in a year, or add `-e $eventKey` to process only one event, for example `Python scripts/getAllAutos.py -t frc4561 -e 2026nccmp`. Team keys like `frc4561` and event keys like `2026nccmp` are available on [TheBlueAlliance](thebluealliance.com).
4. Access the videos in the $teamkey-autos folder

## NTCountdown

1. Clone the repo
2. run `pip install -r requirements.txt`
3. Connect to a robot running on a real FMS or in practice mode
4. Run `Python scripts/NTCountdown.py`
5. Turn on the speakers for your laptop
6. Run through a match, you should hear a warning for 60 and 30 seconds remaining, as well as a countdown for the last 15 seconds of a match