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

def splitVideos(folder):
    if not os.path.isdir(folder):
        print("No video folder found: " + folder)
        return

    folder = os.path.normpath(folder)
    parent_folder = os.path.dirname(folder) or "."
    team_name = os.path.basename(folder)
    output_folder = os.path.join(parent_folder, team_name + "-autos")
    os.makedirs(output_folder, exist_ok=True)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    for filename in os.listdir(folder):
        if not filename.lower().endswith(".mp4"):
            continue

        input_path = os.path.join(folder, filename)
        output_path = os.path.join(output_folder, filename)
        fd, temp_path = tempfile.mkstemp(suffix=".mp4", dir=output_folder)
        os.close(fd)

        command = [
            ffmpeg,
            "-y",
            "-i", input_path,
            "-ss", "3",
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a match key.")
    parser.add_argument('--teamKey','-t', required=True)
    parser.add_argument('--year', '-y', required=False, type=int, default=2026)
    
    args = parser.parse_args()
    print(args)

    team_key = args.teamKey.lower()
    matches = getMatchKeys(team_key, args.year)
    
    for match in matches:
        if isinstance(match, str):
            downloadVideo(getVideoURL(match), output_folder=team_key)

    splitVideos(team_key)