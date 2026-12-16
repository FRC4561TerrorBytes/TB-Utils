import argparse
import os
import posixpath
import stat
import time

import paramiko
from scp import SCPClient

parser = argparse.ArgumentParser()
parser.add_argument(
    "--no-pause",
    action="store_true",
    help="Exit immediately after a successful copy instead of waiting for input",
)
args = parser.parse_args()

# pip install paramiko scp

# Define the IP addresses of the remote machines
remote_ips = ["10.45.61.2"] #robot.local on systemcore

# Define the directory to copy from the remote machine
remote_directory = "/u"

# Define the local directory where all files will be copied
local_directory = r"C:\Users\Documents\FRCLogs"
os.makedirs(local_directory, exist_ok=True)

# SSH username and password (you can also use key-based authentication)
ssh_username = "admin" #systemcore
ssh_password = ""

retry_delay = 1  # 1 seconds

def progress(filename, size, sent):
    if sent == size:
        print(f"Copied: {filename}")


def remote_files(sftp_client, directory):
    for entry in sftp_client.listdir_attr(directory):
        remote_path = posixpath.join(directory, entry.filename)
        if stat.S_ISDIR(entry.st_mode):
            yield from remote_files(sftp_client, remote_path)
        else:
            yield remote_path


def copy_missing_files(sftp_client, scp, directory, destination):
    copied_count = 0
    skipped_count = 0

    for remote_file in remote_files(sftp_client, directory):
        relative_path = posixpath.relpath(remote_file, directory)
        local_file = os.path.join(destination, *relative_path.split("/"))
        if os.path.isfile(local_file):
            print(f"Skipping existing file: {local_file}")
            skipped_count += 1
            continue

        os.makedirs(os.path.dirname(local_file), exist_ok=True)
        scp.get(remote_file, local_file)
        copied_count += 1

    return copied_count, skipped_count


while True:
    any_connection_successful = False  # Flag to track if any connection was successful
    
    for ip in remote_ips:
        ssh_client = paramiko.SSHClient()
        try:
            print(f"Connecting to RoboRIO at {ip}...")
            # Create an SSH client
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Connect to the remote machine
            ssh_client.connect(ip, username=ssh_username, password=ssh_password)
            
            sftp_client = ssh_client.open_sftp()
            try:
                with SCPClient(ssh_client.get_transport(), progress=progress) as scp:
                    copied_count, skipped_count = copy_missing_files(
                        sftp_client, scp, remote_directory, local_directory
                    )
            finally:
                sftp_client.close()
            
            print(
                f"Copied {copied_count} new files and skipped {skipped_count} "
                f"existing files in {local_directory}"
            )
            
            any_connection_successful = True  # At least one connection succeeded
            break  # No need to continue trying other IPs
        except Exception as e:
            print(f"Failed to copy directory from {ip}: {str(e)}")
        finally:
            ssh_client.close()

    if any_connection_successful:
        break  # At least one successful connection, exit the loop
    
    print(f"Retrying in {retry_delay} seconds...")
    time.sleep(retry_delay)

if not args.no_pause:
    input("Press Enter to exit...")