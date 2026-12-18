#!/bin/sh
# tools/encode.sh — out/frames + out/clay_night.wav -> 1080p24 MP4
set -e
cd "$(dirname "$0")/.."
ffmpeg -v error -y -framerate 24 -start_number 0 -i out/frames/frame_%04d.png -i out/clay_night.wav \
  -c:v libx264 -preset medium -tune animation -crf 16 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart out/clay_night_v3_12s_1080p.mp4
ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate,nb_frames,channels -of default=nw=1 out/clay_night_v3_12s_1080p.mp4
