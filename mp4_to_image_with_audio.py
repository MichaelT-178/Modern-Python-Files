import subprocess
# Need to have ffmpeg installed (brew install ffmpeg)

video_path = 'path/to/video/file.mp4'

image_path = 'path/to/image/to/use'

# The filename of the output video
output_path = 'output_video.mp4'

# Set the fps (frames per second) for the video if necessary, this could be set to the original video's fps
fps = 24


def probe(path, *args):
    """
    Read information about a media file using ffprobe.
    """
    result = subprocess.run(
        ['ffprobe', '-v', 'error', *args, '-of', 'csv=p=0', path],
        stdout=subprocess.PIPE, text=True, check=True
    )
    return result.stdout.strip()


# The new video will be as long as the original one
duration = probe(video_path, '-show_entries', 'format=duration')

# yuv420p plays everywhere, but it only supports even dimensions
size = probe(image_path, '-select_streams', 'v:0', '-show_entries', 'stream=width,height')
width, height = map(int, size.split(',')[:2])
pixel_format = 'yuv420p' if width % 2 == 0 and height % 2 == 0 else 'yuv444p'

image_filters = ','.join([
    'sidedata=mode=delete',  # Ignore rotation tags (phone photos), use the image as it's stored
    'format=rgb24',
    f'scale=out_range=tv,format={pixel_format}',  # Standard video colors (jpgs use a different range)
    f'loop=loop=-1:size=1,settb=1/{fps},setpts=N'  # Repeat the image for every frame
])

# Write the video: the image repeated for every frame, with the audio from the mp4
subprocess.run([
    'ffmpeg', '-y', '-loglevel', 'error', '-stats',
    '-noautorotate', '-i', image_path, '-i', video_path,
    '-filter_complex', f'[0:v:0]{image_filters}[v]',
    '-map', '[v]', '-map', '1:a:0',
    '-map_metadata', '-1', '-map_chapters', '-1',
    '-t', duration, '-r', str(fps),
    '-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', pixel_format,
    '-c:a', 'aac', '-ar', '44100', '-ac', '2',
    output_path
], stdin=subprocess.DEVNULL, check=True)
