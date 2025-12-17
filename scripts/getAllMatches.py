import requests
import argparse
from scripts.getMatchVideo import downloadVideo, getVideoURL, HEADERS

def getMatchKeys(eventKey, teamKey):
    url = "https://www.thebluealliance.com/api/v3/team/" + teamKey + "/event/" + eventKey + "/matches"
    matches = requests.get(url, headers=HEADERS).json()
    
    if len(matches) == 0:
        print("No matches available")
        return
    
    keys = []

    for match in matches:
        keys.append(match['key'])
    
    return keys


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a match key.")
    parser.add_argument('--teamKey','-t', required=True)
    parser.add_argument('--eventKey', '-e', required=True)
    
    args = parser.parse_args()
    print(args)
    matches = getMatchKeys(args.eventKey.lower(), args.teamKey.lower())

    for match in matches:
        downloadVideo(getVideoURL(match))