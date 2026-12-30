import requests
import argparse
import os
from pytubefix import YouTube
from pytubefix.exceptions import PytubeFixError

def getTBAHeaders():
    apiKey = os.environ.get('TBA_API_KEY')
    return {'X-TBA-Auth-Key': apiKey} if apiKey else {}

HEADERS = getTBAHeaders()

def getVideoURL(matchKey):
    url = "https://www.thebluealliance.com/api/v3/match/" + matchKey
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    match = response.json()

    if not isinstance(match, dict) or 'videos' not in match:
        raise RuntimeError("Unexpected response from The Blue Alliance for match " + matchKey)

    videos = match['videos']

    if len(videos) == 0:
        print("No video available")
        return None

    youtubeVideos = filterYoutube(videos)
    if not youtubeVideos:
        return None

    # Just grab the first video for now; PNW have multiple angles.
    ytKeys = youtubeVideos[0]['key']
    return 'http://youtube.com/watch?v='+ytKeys

def downloadVideo(url, output_folder=None):
    if not url:
        return False

    try:
        if output_folder:
            os.makedirs(output_folder, exist_ok=True)

        yt = YouTube(url)
        mp4_stream = yt.streams.filter(
            file_extension='mp4',
            only_audio=False
        ).order_by('resolution').last()

        print(mp4_stream)
        if mp4_stream is None:
            print("No eligible progressive MP4 stream available")
            return False

        downloaded_path = mp4_stream.download(
            output_path=output_folder,
            filename=yt.title + ".mp4",
            skip_existing=False,
            max_retries=3
        )
        if downloaded_path is None:
            print("No file was downloaded")
            return False
        print('Video downloaded successfully!')
        return True
    except PytubeFixError as error:
        print("YouTube download failed: " + str(error))
        return False
    except requests.RequestException as error:
        print("Connection error: " + str(error))
        return False
    except ValueError as error:
        print("YouTube stream refresh failed: " + str(error))
        return False
    except OSError as error:
        print("Download file error: " + str(error))
        return False

#Filter non-youtube streams out from TBA data
def filterYoutube(videos):
    filtered = []

    for video in videos:
        if video['type'] == 'youtube':
            filtered.append(video)

    if len(filtered) == 0:
        print('No youtube videos available')
    
    return filtered

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a match key.")
    parser.add_argument('matchKey')
    parser.add_argument('--teamKey', '-t', required=False)
    
    args = parser.parse_args()

    output_folder = args.teamKey.lower() if args.teamKey else None
    downloadVideo(getVideoURL(args.matchKey.lower()), output_folder=output_folder)