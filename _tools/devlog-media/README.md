# Devlog media recovery

Run this from the website checkout with Python 3.11 or newer.

```powershell
python _tools/devlog-media/review.py
```

Open [the local reviewer](http://127.0.0.1:8765/). It prioritizes **Needs a match** when there are unresolved entries. Switch to **All slots** to inspect any devlog, including clips with a saved original. Use the slider, previous and next buttons, or filename and date search to look through the whole inventory. The **Original** tab compares against a recovered copy when one exists.

**Confirm match** saves the selection on disk immediately. Confirmations apply to every use of that Imgur clip. The selections file, downloads, visual index and optional FFmpeg tools live in the ignored `.local/` directory. Jekyll excludes the entire `_tools/` directory from the published site.

The inventory includes the specified captures folder and its Gifs subfolder on C: plus the two D: folders. Expand **File details** to see the filesystem dates. Ranking uses a date in the filename when available. It uses the earlier modified date when the creation date appears to reflect a later copy. Candidates are ranked by date, nearby devlog text and filename overlap, available frame comparisons, and manual suggestions from the recovery audit.

To add another backup folder, create `.local/media-roots.json` under this directory with an array of absolute paths, such as `["D:/Backups/Automation Station"]`, and restart the reviewer.

## Apply matches

The preview server records choices. Run the migration when you want those choices applied to the Jekyll posts.

```powershell
python _tools/devlog-media/migrate.py
python _tools/devlog-media/migrate.py --apply
```

The first command lists what can be migrated. The second prepares H.264 MP4s with FFmpeg and rewrites the remaining source URLs that have a recoverable original or a confirmed local match. Repeat it after more confirmations. Keep the captures connected while running it. Already-migrated embeds keep their current asset.

For a fresh archive audit or a visual-index rebuild, run these from the same checkout. FFmpeg and FFprobe can be installed on PATH or placed under this directory as `.local/bin/<distribution>/bin/ffmpeg.exe` and `ffprobe.exe`. Browsers play local GIFs and supported video formats directly. FFmpeg also creates previews for files the browser cannot decode.

```powershell
python _tools/devlog-media/audit.py --archive --refresh
python _tools/devlog-media/media.py --index
```

## Audit results

The November 30, 2026 audit found 162 published slots across 29 devlogs and 133 unique Imgur IDs. Sixteen URLs redirected to the Imgur homepage. Seven clips were recovered from the Wayback Machine and one from an earlier upload preserved in Git history. The author confirmed the local captures for the remaining eight slots. All 162 slots now use the site's own MP4s.

## Hosting

Use **same-origin MP4s on the existing GitHub Pages site** for this archive. The site's domain already serves from GitHub Pages. The 133 clips add about 373 MiB and bring the site to about 507 MiB, below the published site's 1 GB hard limit. GitHub Pages has a 100 GB/month soft bandwidth limit. The year-in-review post references 96 MiB of clips, so about 1,000 visits that download every clip would use that much bandwidth on their own. [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) · [GitHub file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

Use **Cloudflare R2 Standard with a domain you control** if new devlogs start adding substantial video or the traffic warrants a CDN. The free tier includes 10 GB-month of storage and 10 million monthly reads, and direct internet egress is free. R2 can serve production files over a custom hostname such as `media.automationstationgame.com`. The domain must be in the same Cloudflare account as the bucket. The current domain uses Google Domains nameservers, so this option needs DNS setup. Keeping the same filenames under a controlled hostname makes a future host change straightforward. [R2 pricing](https://developers.cloudflare.com/r2/pricing/) · [R2 custom domains](https://developers.cloudflare.com/r2/buckets/public-buckets/)

Git LFS is unavailable for GitHub Pages sites. Track only the prepared web renditions in Git and keep the raw source archive separately. [Git LFS documentation](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)
