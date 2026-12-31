import requests
import argparse
import os
import subprocess
import tempfile
import imageio_ffmpeg
from getMatchVideo import downloadVideo, getVideoURL, HEADERS

def getMatchKeys(teamKey, year):
    url = "https://www.thebluealliance.com/api/v3/team/" + teamKey + "/matches/" + str(year) + "/keys"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    matches = response.json()

    if not isinstance(matches, list):
        raise RuntimeError("Unexpected response from The Blue Alliance: " + str(matches))

    return matches

def getEventMatchKeys(teamKey, eventKey):
    url = "https://www.thebluealliance.com/api/v3/team/" + teamKey + "/event/" + eventKey + "/matches"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    matches = response.json()

    if not isinstance(matches, list):
        raise RuntimeError("Unexpected response from The Blue Alliance: " + str(matches))

    keys = []
    for match in matches:
        if not isinstance(match, dict) or "key" not in match:
            raise RuntimeError("Unexpected match data from The Blue Alliance")
        keys.append(match["key"])

    return keys

def getEventKey(matchKey):
    if not isinstance(matchKey, str):
        return None
    return matchKey.split("_", 1)[0]

def splitVideos(folder, event_key=None):
    if not os.path.isdir(folder):
        print("No video folder found: " + folder)
        return

    folder = os.path.normpath(folder)
    parent_folder = os.path.dirname(folder) or "."
    team_name = os.path.basename(folder)
    output_folder = os.path.join(parent_folder, team_name + "-autos")
    os.makedirs(output_folder, exist_ok=True)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    if event_key:
        event_folder = os.path.join(folder, event_key)
        event_folders = [event_folder] if os.path.isdir(event_folder) else []
    else:
        event_folders = sorted(
            os.path.join(folder, name)
            for name in os.listdir(folder)
            if os.path.isdir(os.path.join(folder, name))
        )
        if not event_folders:
            event_folders = [folder]

    for event_folder in event_folders:
        event_name = os.path.basename(event_folder)
        event_output_folder = event_folder if event_folder == folder else os.path.join(output_folder, event_name)
        if event_folder != folder:
            os.makedirs(event_output_folder, exist_ok=True)

        for filename in os.listdir(event_folder):
            if not filename.lower().endswith(".mp4"):
                continue

            input_path = os.path.join(event_folder, filename)
            output_path = os.path.join(event_output_folder, filename)
            fd, temp_path = tempfile.mkstemp(suffix=".mp4", dir=event_output_folder)
            os.close(fd)

            command = [
                ffmpeg,
                "-y",
                "-i", input_path,
                "-ss", "5",
                "-to", "30",
                "-c:v", "libx264",
                "-c:a", "aac",
                "-movflags", "+faststart",
                temp_path
            ]

            try:
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                os.replace(temp_path, output_path)
                print("Trimmed " + filename + " to " + output_path)
            except subprocess.CalledProcessError as error:
                print("Could not trim " + filename + ": " + error.stderr.decode(errors="replace").strip())
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

    concatenateVideos(output_folder, team_name, event_key)

def concatenateVideoFiles(videos, output_path):
    if not videos:
        return False

    parent_folder = os.path.dirname(output_path) or "."
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    temp_output_path = None

    try:
        fd, temp_output_path = tempfile.mkstemp(suffix=".mp4", dir=parent_folder)
        os.close(fd)

        command = [
            ffmpeg,
            "-y",
        ]
        for video in videos:
            command.extend(["-i", video])

        filters = []
        for index in range(len(videos)):
            filters.append(
                "[{0}:v:0]scale=1280:720:force_original_aspect_ratio=decrease,"
                "pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                "fps=30,setsar=1,setpts=PTS-STARTPTS,format=yuv420p[v{0}]".format(index)
            )
        concat_inputs = "".join("[v{0}]".format(index) for index in range(len(videos)))
        filters.append(concat_inputs + "concat=n={0}:v=1:a=0[outv]".format(len(videos)))

        command.extend([
            "-filter_complex", ";".join(filters),
            "-map", "[outv]",
            "-an",
            "-r", "30",
            "-c:v", "libx264",
            "-preset", "medium",
            "-movflags", "+faststart",
            temp_output_path
        ])

        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.replace(temp_output_path, output_path)
        print("Concatenated videos into " + output_path)
        return True
    except subprocess.CalledProcessError as error:
        print("Could not concatenate videos: " + error.stderr.decode(errors="replace").strip())
        return False
    finally:
        if temp_output_path and os.path.exists(temp_output_path):
            os.remove(temp_output_path)

def concatenateVideos(output_folder, team_name, event_key=None):
    event_outputs = []

    event_names = [event_key] if event_key else sorted(os.listdir(output_folder))
    for event_name in event_names:
        event_folder = os.path.join(output_folder, event_name)
        if not os.path.isdir(event_folder):
            continue

        event_videos = sorted(
            os.path.join(event_folder, filename)
            for filename in os.listdir(event_folder)
            if filename.lower().endswith(".mp4")
        )
        if not event_videos:
            continue

        event_output = os.path.join(output_folder, team_name + "-" + event_name + "-autos.mp4")
        if concatenateVideoFiles(event_videos, event_output):
            event_outputs.append(event_output)

    if not event_outputs:
        print("No trimmed videos found to concatenate")
        return

    if event_key:
        return

    parent_folder = os.path.dirname(output_folder) or "."
    team_output = os.path.join(parent_folder, team_name + "-autos.mp4")
    concatenateVideoFiles(event_outputs, team_output)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a match key.")
    parser.add_argument('--teamKey','-t', required=True)
    parser.add_argument('--year', '-y', required=False, type=int, default=2026)
    parser.add_argument('--eventKey', '-e', required=False,
                        help="Only process matches from this event key.")
    
    args = parser.parse_args()
    print(args)

    team_key = args.teamKey.lower()
    event_key = args.eventKey.lower() if args.eventKey else None
    matches = getEventMatchKeys(team_key, event_key) if event_key else getMatchKeys(team_key, args.year)

    for match in matches:
        if isinstance(match, str):
            match_event_key = event_key or getEventKey(match)
            if match_event_key:
                event_folder = os.path.join(team_key, match_event_key)
                downloadVideo(getVideoURL(match), output_folder=event_folder)

    splitVideos(team_key, event_key)