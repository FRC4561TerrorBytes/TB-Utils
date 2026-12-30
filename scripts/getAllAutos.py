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

    concatenateVideos(output_folder, team_name)

def concatenateVideos(output_folder, team_name):
    videos = sorted(
        os.path.join(output_folder, filename)
        for filename in os.listdir(output_folder)
        if filename.lower().endswith(".mp4")
    )
    if not videos:
        print("No trimmed videos found to concatenate")
        return

    parent_folder = os.path.dirname(output_folder) or "."
    output_path = os.path.join(parent_folder, team_name + "-autos.mp4")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    fd, concat_list_path = tempfile.mkstemp(suffix=".txt", dir=parent_folder)

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as concat_list:
            for video in videos:
                escaped_video = video.replace("\\", "/").replace("'", "'\\''")
                concat_list.write("file '" + escaped_video + "'\n")

        fd, temp_output_path = tempfile.mkstemp(suffix=".mp4", dir=parent_folder)
        os.close(fd)

        command = [
            ffmpeg,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_list_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-movflags", "+faststart",
            temp_output_path
        ]

        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.replace(temp_output_path, output_path)
        print("Concatenated videos into " + output_path)
    except subprocess.CalledProcessError as error:
        print("Could not concatenate videos: " + error.stderr.decode(errors="replace").strip())
    finally:
        if os.path.exists(concat_list_path):
            os.remove(concat_list_path)
        temp_output_path = locals().get("temp_output_path")
        if temp_output_path and os.path.exists(temp_output_path):
            os.remove(temp_output_path)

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