#!/bin/bash
# Headless II-NVM demo on a cropped NTU-VIRAL eee_03 ROS 2 bag (see prepare_ntu_viral.py).
# Expects /data/eee_03_100s/{bag/,gt_tum.txt}. Writes /data/out/{est_tum.txt,ii_nvm.log,ate.txt}.
# Env: DATA_DIR (/data/eee_03_100s), RATE (bag play rate, 1.0), ATE_MAX (PASS threshold, 1.0 m)
source /opt/ros/humble/setup.bash
source /home/cc/ros2_ws/install/setup.bash
set -u
DATA_DIR=${DATA_DIR:-/data/eee_03_100s}
OUT=${OUT:-/data/out}
RATE=${RATE:-1.0}
ATE_MAX=${ATE_MAX:-1.0}
CFG=${CFG:-/opt/demo/mapping_ntu_viral.yaml}
mkdir -p "$OUT"
echo "[demo] ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0} RMW=${RMW_IMPLEMENTATION:-default} data=$DATA_DIR rate=$RATE"
[ -d "$DATA_DIR/bag" ] || { echo "[demo] missing $DATA_DIR/bag"; echo "[demo] RESULT: FAIL"; exit 1; }

ros2 launch /opt/demo/run_headless.launch.py config_file_path:=$CFG > "$OUT/ii_nvm.log" 2>&1 &
NODE=$!
python3 /opt/demo/traj_recorder.py "$OUT/est_tum.txt" > "$OUT/recorder.log" 2>&1 &
REC=$!
sleep 5
ros2 bag play "$DATA_DIR/bag" --rate "$RATE" > "$OUT/bag_play.log" 2>&1
echo "[demo] bag finished, waiting for the odometry to drain"
sleep 10
kill -INT $REC 2>/dev/null; kill -INT $NODE 2>/dev/null
sleep 5
kill -9 $REC $NODE 2>/dev/null; pkill -9 -f II_NVM 2>/dev/null
wait 2>/dev/null
cat "$OUT/recorder.log"
grep -v "^\s*$" "$OUT/ii_nvm.log" | grep -iv "warn.*field\|Failed to find match" | tail -15
python3 /opt/demo/eval_ate.py "$OUT/est_tum.txt" "$DATA_DIR/gt_tum.txt" | tee "$OUT/ate.txt"
N=$(wc -l < "$OUT/est_tum.txt")
ATE=$(awk '/ATE_RMSE_LEVER/{print $2}' "$OUT/ate.txt")
echo "[demo] poses=$N ATE_RMSE_LEVER=$ATE (threshold $ATE_MAX m)"
if [ "$N" -gt 100 ] && awk -v a="$ATE" -v m="$ATE_MAX" 'BEGIN{exit !(a==a+0 && a<m)}'; then
  echo "[demo] RESULT: PASS"
else
  echo "[demo] RESULT: FAIL"; exit 1
fi
