"""
CLI Tool to download TikTok slideshows (photo posts)

Saves every image + the background audio into its own folder.

Requires: pip install -U gallery-dl termcolor
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from typing import List, Optional

from termcolor import colored as c

SAVE_PATH = '../TikTokPics'
COOKIE_BROWSER = 'chrome'
IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.heic', '.avif')


class TikTokSlideshowDownloader:
    def __init__(self, save_path: str = 'tiktok_slideshows'):
        self.save_path = save_path
        os.makedirs(self.save_path, exist_ok=True)

    @staticmethod
    def validate_url(url: str) -> bool:
        """Validate if the provided URL is a TikTok URL"""
        return bool(re.match(r'https?://((?:vm|vt|www)\.)?tiktok\.com/.*', url))

    def get_folder(self, custom_name: Optional[str] = None) -> str:
        """Get the output folder, adding a timestamp if the name is empty or already used"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        name = (custom_name or '').strip().replace('/', '-')

        if not name:
            return os.path.join(self.save_path, f'tiktok_{timestamp}')

        folder = os.path.join(self.save_path, name)
        if os.path.exists(folder):
            folder = f'{folder}_{timestamp}'
        return folder

    @staticmethod
    def get_images(folder: str) -> List[str]:
        if not os.path.isdir(folder):
            return []
        return [f for f in os.listdir(folder) if f.lower().endswith(IMAGE_EXTENSIONS)]

    @staticmethod
    def run_gallery_dl(url: str, folder: str, use_cookies: bool = False) -> int:
        # Name images Pic1, Pic2, ... (gallery-dl numbers them from 1); the audio has num 0
        filename = '{"num == 0": "Audio.{extension}", "": "Pic{num}.{extension}"}'
        command = [sys.executable, '-m', 'gallery_dl', '-D', folder, '-o', 'videos=false', '-o', f'filename={filename}', '--write-info-json']
        if use_cookies:
            command += ['--cookies-from-browser', COOKIE_BROWSER]
        return subprocess.run(command + [url]).returncode

    @staticmethod
    def write_info(folder: str, image_count: int, url: str) -> None:
        """Replace gallery-dl's full info.json with a short one holding just the key details"""
        json_path = os.path.join(folder, 'info.json')
        try:
            with open(json_path, encoding='utf-8') as f:
                post = json.load(f)
        except (OSError, json.JSONDecodeError):
            print(c('Warning: No post info was found, so info.json was not written.', 'yellow'))
            return

        author = post.get('author') or {}
        images = (post.get('imagePost') or {}).get('images') or []
        try:
            posted = datetime.fromtimestamp(int(post['createTime'])).strftime('%Y-%m-%d %H:%M')
        except (KeyError, TypeError, ValueError):
            posted = None

        info = {
            'account_name': author.get('nickname'),
            'account_tag': f"@{author.get('uniqueId') or post.get('user') or 'unknown'}",
            'caption': post.get('desc') or '',
            'number_of_pics': len(images) or image_count,
            'date_posted': posted,
            'url': url,
        }
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=2, ensure_ascii=False)
            f.write('\n')

    def download_slideshow(self, url: str, custom_name: Optional[str] = None) -> Optional[str]:
        """
        Download all images + audio from a TikTok slideshow

        Returns:
            Optional[str]: Path to the slideshow folder if successful, None otherwise
        """
        if not self.validate_url(url):
            print(c('Error: Invalid TikTok URL', 'red'))
            return None

        folder = self.get_folder(custom_name)
        returncode = self.run_gallery_dl(url, folder)

        # gallery-dl can exit with 0 even when a post fails, so check for actual images
        if not self.get_images(folder):
            print(c('\nNo images were downloaded. The post may be age-restricted, private, or a regular video.', 'yellow'))
            retry = input(c(f'Retry with {COOKIE_BROWSER.title()} cookies? You must be logged into TikTok there. (y/n): ', 'magenta'))
            if retry.strip().lower() not in ('y', 'yes'):
                return None
            returncode = self.run_gallery_dl(url, folder, use_cookies=True)

        images = self.get_images(folder)
        if not images:
            print(c('\nSlideshow download failed.', 'red'))
            return None

        if returncode != 0:
            print(c('\nWarning: gallery-dl reported an error, so some files may be missing.', 'yellow'))

        self.write_info(folder, len(images), url)
        print(c(f'\nDownloaded {len(images)} image(s): {folder}', 'green'))
        return folder


if __name__ == '__main__':
    downloader = TikTokSlideshowDownloader(save_path=SAVE_PATH)

    slideshow_url = input(c('Enter TikTok slideshow link', 'magenta') + ': ').strip()
    folder_name = input('\nName the folder (leave blank for a timestamp): ')
    print()

    downloaded_folder = downloader.download_slideshow(slideshow_url, custom_name=folder_name)

    if downloaded_folder:
        subprocess.run(['open', downloaded_folder])