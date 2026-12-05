# CLAUDE.md

## What this is

II-NVM (RA-L 2025, "Enhancing Map Accuracy and Consistency With Normal Vector-Assisted Mapping").
It is a LiDAR-inertial odometry/mapping system in the CT-ICP / CT-LIO family that addresses the "double-sided
mapping issue" (thin walls, doors). Each map voxel stores points and their normal vectors. Normals are estimated
with an adaptive-radius KD-tree search. When the system inserts points or searches for neighbours, it checks
that the normals are consistent, so points from the back side of a surface are not used for point-to-plane
constraints. Voxels are updated incrementally with an LRU cache. State estimation is an ESKF with IMU
propagation plus point-to-plane ICP solved with Ceres.

The checked-out branch is `ROS2` (ROS 2 Humble, `ament_cmake`). The upstream `Docker/` folder also has a ROS 1
Dockerfile, which clones a `main` branch.

## Build

- Dependencies: ROS 2 Humble, `pcl_ros`, `livox_ros_driver2` (needed even for non-Livox lidars, because the
  node includes its `CustomMsg`), Ceres 2.1, TBB, glog/gflags, SuiteSparse (CSparse/Cholmod), yaml-cpp, Eigen.
  Sophus and tsl::robin_map are vendored in `thirdparty/`.
- `colcon build --packages-select II_NVM --cmake-args -DCMAKE_BUILD_TYPE=Release`
- `cmake/packages.cmake` looks for Ceres with a hint path from the author's machine
  (`/home/cc/workspace/3rdparty/ceres_210`). If Ceres is installed in `/usr/local`, the normal search finds it.

## Run

- `ros2 launch II_NVM run.launch.py` starts the node and rviz2. Config: `config/mapping.yaml`, passed as the
  `config_file_path` parameter.
- Inputs: `common.lid_topic` and `common.imu_topic`. Set `preprocess.lidar_type` to 1 (Livox CustomMsg),
  2 (Velodyne, `time` field), 3 (Ouster, `t` field in ns), 4 (RoboSense) or 5 (Livox PointCloud2).
  `mapping.extrinsic_T/R` is the lidar pose in the IMU frame.
- Outputs: `/laser_odom` (nav_msgs/Odometry, frame `map`), `/odometry_path`, `/scan`, and the TF map->base_link.
  The code does not write a trajectory file or compute a map metric. The paper's "wall thickness" metric was
  measured offline. On exit the node writes per-stage timings to `config/log_time.txt` in the source tree
  (`scripts/all_time.py` plots them).

## Architecture

- `src/apps/main.cpp`: ROS 2 node with subscribers and publishers. It downsamples each scan and pushes it to `lidarodom`.
- `src/lio/lidarodom.{h,cpp}`: main loop (`run()`). It handles IMU static initialization, ESKF prediction,
  ICP with normal-consistency checks, and the voxel map update (LRU).
- `src/lio/lidarFactor.hpp`: Ceres point-to-plane factors.
- `src/common/cloud_convert/`: per-lidar converters. The Ouster and Velodyne handlers also compute per-point
  normals with an adaptive-radius nanoflann KD-tree.
- `src/common/algo/`: ESKF and static IMU initialization.

## Docker (replication)

- The upstream `Docker/Dockerfile.ros2` is kept untouched. It builds as is:
  `docker build -f Docker/Dockerfile.ros2 -t osrr/chengwei0427__ii-nvm:upstream-ros2 Docker`.
  It clones the `ROS2` branch from GitHub instead of using the local checkout.
- `docker/Dockerfile.demo` adds a headless demo on top of that image. The usage is in its header comment.
- `docker/fetch_ntu_viral.sh` with `docker/prepare_ntu_viral.py` downloads NTU-VIRAL eee_03, crops it to the
  first 100 s, converts it to a ROS 2 bag with Leica ground truth in TUM format, and uses the `rosbags` library.
  The paper's own datasets are not available: the OneDrive link returns 404 and the Baidu Pan copy needs a client.
- `docker/run_demo.sh` runs the node through `docker/run_headless.launch.py` (no rviz) with
  `docker/mapping_ntu_viral.yaml` (Ouster type 3, VN100 IMU, NTU-VIRAL extrinsic), plays the bag, records
  `/laser_odom` with `docker/traj_recorder.py`, computes the ATE with `docker/eval_ate.py` (SE(3) alignment, plus
  a variant that estimates the prism lever arm), and prints `[demo] RESULT: PASS|FAIL`.
- Use `-e ROS_DOMAIN_ID=<N>` to isolate parallel runs.
