import requests
import argparse
from getMatchVideo import downloadVideo, getVideoURL, HEADERS

def getMatchKeys(eventKey, teamKey):
    url = "https://www.thebluealliance.com/api/v3/team/" + teamKey + "/event/" + eventKey + "/matches"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    matches = response.json()

    if not isinstance(matches, list):
        raise RuntimeError("Unexpected response from The Blue Alliance: " + str(matches))

    if not matches:
        print("No matches available")
        return []

    keys = []

    for match in matches:
        if not isinstance(match, dict) or 'key' not in match:
            raise RuntimeError("Unexpected match data from The Blue Alliance")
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
        downloadVideo(getVideoURL(match), output_folder=args.teamKey.lower())