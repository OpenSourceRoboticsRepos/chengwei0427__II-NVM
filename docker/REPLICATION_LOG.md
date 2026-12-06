---
venue: RAL
year: 2025
repo: chengwei0427__II-NVM
url: https://github.com/chengwei0427/II-NVM
commit: 2707f29
paper: "II-NVM: Enhancing Map Accuracy and Consistency With Normal Vector-Assisted Mapping"
languages: C++, Python (plot script)
ros: ROS 2 Humble (default branch ROS2; upstream also ships a ROS 1 Noetic Dockerfile for the main branch)
upstream_docker: "Dockerfile broken (Docker/Dockerfile.ros2 builds deps fine but II_NVM fails to compile: private destructor used via std::make_shared)"
replication_files: CLAUDE.md, docker/Dockerfile.demo, docker/run_demo.sh, docker/run_headless.launch.py, docker/mapping_ntu_viral.yaml, docker/traj_recorder.py, docker/eval_ate.py, docker/fetch_ntu_viral.sh, docker/prepare_ntu_viral.py
base_image: osrf/ros:humble-desktop-full
gpu_required: "no"
data: downloaded NTU-VIRAL eee_03 (2.0 GB zip, Hugging Face mirror; local copy reused), first 100 s converted to a 766 MB ROS 2 bag with Leica GT
demo: II_NVM node headless (no rviz2) on NTU-VIRAL eee_03 first 100 s (Ouster OS1-16 + VN100 IMU) played at 1x, /laser_odom recorded and compared with Leica ground truth (ATE after SE(3) alignment)
run_command: docker/fetch_ntu_viral.sh ./ntu && docker build --progress=plain -f docker/Dockerfile.demo -t osrr/chengwei0427__ii-nvm:demo . && docker run --rm --name osrr_iinvm -e ROS_DOMAIN_ID=128 -v $PWD/ntu:/data osrr/chengwei0427__ii-nvm:demo
result: partial
result_detail: "NTU-VIRAL eee_03 first 100 s: 988 frames processed at 1x real time, 711 poses matched to Leica GT over 55.9 m; ATE RMSE 0.113 m (prism lever arm estimated), 0.249 m (plain SE3); no map-consistency metric in code; RESULT: PASS (reviewer: partial because the paper's datasets are no longer available and the map-consistency claim could not be checked; the method ran on a different public dataset)"
fixes: II_NVM_Node destructor made public in the image copy of main.cpp (compile error with std::make_shared, GCC 11); local checkout copied in instead of git clone; paper datasets unavailable (OneDrive link 404, Baidu Pan) so NTU-VIRAL used with own Ouster config; ROS1->ROS2 bag conversion with rosbags (rebuild messages to drop Header.seq); headless launch without rviz2; trajectory recorder + ATE script added (the code saves no trajectory)
image_size: 4.2 GB
build_minutes: 8
work_minutes: 45
date: "2026-12-05"
---

## Summary

II-NVM is a CT-ICP/CT-LIO-style LiDAR-inertial odometry system. It stores normal vectors in an LRU voxel map
and rejects neighbours whose normal is inconsistent (the "double-sided mapping issue"). The upstream ROS 2
Dockerfile builds all dependencies but fails when it compiles II_NVM itself. The fix is a one-line access
change, applied only in the image copy of the code. The paper's own Gazebo and real datasets cannot be
downloaded: the OneDrive link returns 404 and the other copy is on Baidu Pan. The demo therefore runs on the
public NTU-VIRAL eee_03 sequence, using the code's Ouster input path. It processes 988 scans in real time and
reaches an ATE of 0.11 m (lever-arm corrected) over 56 m against Leica ground truth.

## Repository

- Checked-out branch: `ROS2` at 2707f29, which is the GitHub default branch. A `main` branch on GitHub holds
  the ROS 1 version.
- C++17 with ament_cmake. Dependencies: ROS 2 Humble, Ceres 2.1, TBB, glog, SuiteSparse, PCL, yaml-cpp, and
  livox_ros_driver2, which is needed even for other lidars. Sophus and robin_map are vendored.
- The single node `II_NVM` subscribes to a lidar topic and an IMU topic (`config/mapping.yaml`; the default
  is Livox Avia CustomMsg). It publishes `/laser_odom`, `/odometry_path` and `/scan`.
- The code writes no trajectory file and computes no map-quality metric. The paper's "wall thickness" metric
  was measured offline, and the paper's ATE evaluation uses its own Gazebo dataset.
- Upstream `Docker/` contains Dockerfile.ros1, Dockerfile.ros2, docker-compose.yml and run_docker.sh, all left
  untouched.

## Steps

1. Read the README, CMake files, main.cpp, cloud_convert and the paper (arXiv 2504.08204). The evaluation data
   is the authors' simulated and real "double-sided" dataset. `curl` on the README's OneDrive share link
   returns `HTTP 404 FILE NOT FOUND`. The only other copy is on Baidu Pan, which needs a client and an account.
2. Built the upstream `Docker/Dockerfile.ros2` (`osrr/chengwei0427__ii-nvm:upstream-ros2`, 7 min). Ceres
   2.1, Livox-SDK2 and livox_ros_driver2 built. The II_NVM step failed:
   `main.cpp ... error: 'virtual II_NVM_Node::~II_NVM_Node()' is private within this context`
   (from `std::make_shared<II_NVM_Node>()`). No image was produced.
3. `docker/Dockerfile.demo` repeats the upstream steps word for word, so it reuses their build cache. It then
   copies the local checkout (same commit as GitHub HEAD) and uses `sed` on the image copy to change line 73
   of `src/apps/main.cpp` from `private:` to `public:`. With that change, colcon builds II_NVM in 40 s.
4. Data: reused the NTU-VIRAL eee_03 bag already downloaded for the FAST-LIVO replication (same Hugging Face
   source; `docker/fetch_ntu_viral.sh` downloads it). `docker/prepare_ntu_viral.py` uses `rosbags` 0.11.11
   in python:3.11-slim to crop the first 100 s and keep three topics: `/os1_cloud_node1/points`, `/imu/imu`
   and `/leica/pose/relative`. It writes a ROS 2 sqlite3 bag (766 MB) and `gt_tum.txt`. On the first try,
   `ros1_to_cdr` failed (`SerdeError: Invalid string length ... at offset 16`). The script now deserializes
   ROS 1 and rebuilds each message as the ROS 2 type, which drops `Header.seq`.
5. Config `docker/mapping_ntu_viral.yaml`: a copy of `config/mapping.yaml` with these changes: lidar_type 3
   (Ouster, `t` field in ns), NTU-VIRAL topics, blind 0.5 m, and lidar-in-IMU extrinsic [-0.05, 0, 0.055].
   All algorithm parameters keep their upstream values.
6. `docker/run_demo.sh`: starts the node with a headless launch file (no rviz2), runs an rclpy recorder of
   `/laser_odom` to TUM format, plays the bag at 1x, then stops everything. It runs `eval_ate.py`, adapted
   from the FAST-LIVO replication: GT interpolation, Umeyama SE(3) alignment, and a second variant that also
   estimates the Leica prism lever arm. PASS requires more than 100 poses and an ATE below 1 m. First run:
   `AMENT_TRACE_SETUP_FILES: unbound variable`, fixed by moving `set -u` after the ROS sourcing. Second run:
   PASS.

## Result

```
[II_NVM-1] I... static_imu_init.cc:86] IMU 初始化成功 (IMU initialised), bg = 0.0074 0.0034 0.0016 ...
[II_NVM-1] ============== process frame: 988
[traj_recorder] wrote 988 poses
poses: estimated 988, ground truth 1413, associated 711 (GT interpolated, gaps < 0.25s)
trajectory length (GT, associated part): 55.9 m, duration 71.0 s
estimated prism lever arm in body frame: [-0.245, -0.054, -0.049] m
ATE_RMSE_SE3 0.2489
ATE_RMSE_LEVER 0.1132
ATE max (lever-corrected) 0.2967
[demo] poses=988 ATE_RMSE_LEVER=0.1132 (threshold 1.0 m)
[demo] RESULT: PASS
```

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/chengwei0427__II-NVM.git
cd chengwei0427__II-NVM
docker/fetch_ntu_viral.sh ./ntu            # ~2 GB download, then crop and convert -> ./ntu/eee_03_100s
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/chengwei0427__ii-nvm:demo .
docker run --rm --name osrr_iinvm -e ROS_DOMAIN_ID=128 -v $PWD/ntu:/data osrr/chengwei0427__ii-nvm:demo
```

Outputs go to `/data/out/` in the container: `est_tum.txt`, `ii_nvm.log` and `ate.txt`. Environment
variables: `RATE`, `ATE_MAX`, `DATA_DIR`, `CFG`. Build logs are in
`/data/ecervera/replication_scratch/chengwei0427__II-NVM/` (`build_upstream_ros2.log`, `build_demo.log`).

## Limitations / notes

- **Reviewer note (result changed from success to partial):** the odometry/mapping runs correctly on NTU-VIRAL (ATE 0.11 m), but the paper's own datasets are gone (OneDrive 404) and the code has no map-consistency metric, so the paper's main claim (improved map accuracy and consistency through normal vectors) was not reproduced.

- The paper's datasets and its wall-thickness map-consistency metric could not be reproduced. The data link
  is dead, and the metric is not implemented in the code. The ATE reported here is on NTU-VIRAL, a
  general-purpose outdoor/semi-indoor drone sequence, not on the double-sided indoor scenes.
- The Ouster config is ours. Upstream only ships a Livox Avia config. Algorithm parameters are the upstream
  defaults, which are tuned for indoor use (voxel 0.3 m, max_distance 15 m).
- The ROS 1 `Dockerfile.ros1` (Noetic, GitHub `main` branch) was not built or tested. The local checkout and
  the paper code path used here are the ROS 2 version.
- The node never exits cleanly: its destructor joins a run thread that loops forever. The demo script kills
  it after the bag ends.
- CPU only, no GPU path is needed. `/data/out` is written as root.
