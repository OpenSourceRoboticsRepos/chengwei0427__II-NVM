#!/bin/bash
# Download NTU-VIRAL eee_03 (Hugging Face mirror, ~2 GB zip) and convert its first DURATION s
# (Ouster horizontal cloud, VN100 IMU, Leica GT) into a ROS 2 bag for the II-NVM demo.
# usage: docker/fetch_ntu_viral.sh <out_dir> [duration_s=100]
set -e
OUT=$(realpath -m "${1:-./ntu}"); DUR=${2:-100}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/raw"
cd "$OUT/raw"
if [ ! -f eee_03/eee_03.bag ]; then
  curl -fL --retry 5 -C - -o eee_03.zip \
    "https://huggingface.co/datasets/Yuan-Shenghai/NTU-VIRAL-DATASET/resolve/main/sequences/eee_03.zip?download=true"
  unzip -o eee_03.zip && rm eee_03.zip
fi
docker run --rm --name osrr_iinvm_prep -v "$OUT/raw/eee_03":/in:ro -v "$OUT":/out -v "$HERE":/scripts:ro \
  python:3.11-slim bash -c "pip install -q --root-user-action=ignore rosbags==0.11.11 && \
  python -I /scripts/prepare_ntu_viral.py /in/eee_03.bag /out/eee_03_100s $DUR; chown -R $(id -u):$(id -g) /out"
