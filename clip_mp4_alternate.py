import os
import subprocess
from termcolor import colored as c

def time_to_seconds(time_str):
    """
    Convert a time string (HH:MM:SS, MM:SS, or SS) to seconds.
    
    Args:
        time_str (str): The time string to convert.
    
    Returns:
        int: The total time in seconds.
    """
    parts = time_str.split(':')
    
    if len(parts) == 3:  # HH:MM:SS
        hours, minutes, seconds = map(int, parts)
        return hours * 3600 + minutes * 60 + seconds
    elif len(parts) == 2:  # MM:SS
        minutes, seconds = map(int, parts)
        return minutes * 60 + seconds
    elif len(parts) == 1:  # SS
        return int(parts[0])
    else:
        raise ValueError(f"Invalid time format: {time_str}")

def get_duration(path):
    """
    Get the duration of a media file in seconds, using ffprobe.
    """
    result = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
        stdout=subprocess.PIPE, text=True, check=True
    )
    return float(result.stdout)

def clip_video(input_path, output_path, start, end):
    """
    Re-encode the section of a video between start and end (in seconds) to an mp4.
    Negative times count back from the end of the video.

    NOTE: You need ffmpeg installed (brew install ffmpeg)
    """
    duration = get_duration(input_path)

    if start < 0:
        start += duration
    if end < 0:
        end += duration

    if start >= duration:
        raise ValueError(f"Start time ({start}s) should be smaller than the video's duration ({duration:.2f}s).")
    if end <= start:
        raise ValueError(f"End time ({end}s) should be after the start time ({start}s).")

    subprocess.run([
        'ffmpeg', '-y', '-loglevel', 'error', '-stats',
        '-ss', str(start), '-i', input_path, '-t', str(end - start),
        '-map', '0:v:0', '-map', '0:a:0?',  # First video track, plus audio if there is any
        '-map_metadata', '-1', '-map_chapters', '-1',
        '-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-fps_mode', 'cfr',
        '-c:a', 'aac', '-ar', '44100', '-ac', '2',
        output_path
    ], stdin=subprocess.DEVNULL, check=True)

subprocess.run('clear', shell=True)

# Have ../ at the beginning and treat it like your 
# in your root directory. We'll also save the file in this path
path_to_original_file = "../a_songs_folder"
print(f"\nTHIS IS THE FILE PATH YOU'RE ON: {c(f'{path_to_original_file}/', 'green')}")

# Get all files in the path_to_original_file
try:
    files = os.listdir(path_to_original_file)
    files = [file for file in files if os.path.isfile(os.path.join(path_to_original_file, file))]
    
    if not files:
        print(c(f"No files found in {path_to_original_file}.", 'red'))
        exit()
        
except FileNotFoundError:
    print(c(f"The directory {path_to_original_file} does not exist.", 'red'))
    exit()

print(f"\nFiles in the {c(path_to_original_file, 'green')} directory:")

for idx, file in enumerate(files, start=1):
    print(f"{idx}. {file}")


while True:
    try:
        selected_number = int(input(c("\nEnter the number of the video you want to clip: ", 'cyan')))

        if 1 <= selected_number <= len(files):
            choice_index = selected_number - 1

            original_file_name = files[choice_index]
            break
        else:
            print(c("Invalid number. Please enter a number from the list.", 'red'))

    except ValueError:
        print(c("Invalid input. Please enter a valid number from the list.", 'red'))


# Full path
original_full_path = path_to_original_file + '/' + original_file_name

print(c(f"This is the file path: {original_full_path}", 'green'))




"""
Main part of script
"""
start_time = input("\nEnter the start time of the clipped video (Ex: 0:10): ")
end_time = input("Enter a end time of the clipped video (Ex: 1:30): ")

start_time_seconds = time_to_seconds(start_time)
end_time_seconds = time_to_seconds(end_time)

new_file_name = input(c("\nName the clipped file (no extension): ", 'magenta'))

output_path = path_to_original_file + '/' + new_file_name + '.mp4'


clip_video(original_full_path, output_path, start_time_seconds, end_time_seconds)

print(c('\nFile saved successfully!', 'green'))

subprocess.run(f'open {path_to_original_file}', shell=True)