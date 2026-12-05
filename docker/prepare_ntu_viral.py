#!/usr/bin/env python3
"""Crop an NTU-VIRAL ROS 1 bag and convert it to a ROS 2 (sqlite3) bag for II-NVM.

Keeps the horizontal Ouster OS1-16 cloud, the VN100 IMU and the Leica ground truth,
for the first DURATION seconds. Also writes the ground truth as a TUM file
(position only (Leica prism), identity orientation).

usage: prepare_ntu_viral.py <in.bag> <out_dir> [duration_s]
needs: pip install rosbags
"""
import sys
from pathlib import Path
from rosbags.rosbag1 import Reader
from rosbags.rosbag2 import Writer
from rosbags.typesys import Stores, get_typestore

TOPICS = ['/os1_cloud_node1/points', '/imu/imu', '/leica/pose/relative']

src, out = Path(sys.argv[1]), Path(sys.argv[2])
dur = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0
out.mkdir(parents=True, exist_ok=True)
bag2 = out / 'bag'
ts = get_typestore(Stores.ROS1_NOETIC)
ts2 = get_typestore(Stores.ROS2_HUMBLE)
counts = {}


def to_ros2(obj):
    """Rebuild a ROS 1 message object as the ROS 2 type (drops Header.seq)."""
    name = getattr(obj, '__msgtype__', None)
    if name is None:
        if isinstance(obj, list):
            return [to_ros2(o) for o in obj]
        return obj
    cls = ts2.types[name]
    fields = cls.__dataclass_fields__
    return cls(**{k: to_ros2(getattr(obj, k)) for k in fields if k != '__msgtype__'})

with Reader(src) as r, Writer(bag2, version=8) as w, open(out / 'gt_tum.txt', 'w') as gt:
    conns = [c for c in r.connections if c.topic in TOPICS]
    t0 = r.start_time
    tend = t0 + int(dur * 1e9)
    wconn = {}
    for c in conns:
        if c.topic not in wconn:
            wconn[c.topic] = w.add_connection(c.topic, c.msgtype, typestore=ts2)
    for c, t, raw in r.messages(connections=conns, stop=tend):
        m = ts.deserialize_ros1(raw, c.msgtype)
        w.write(wconn[c.topic], t, ts2.serialize_cdr(to_ros2(m), c.msgtype))
        counts[c.topic] = counts.get(c.topic, 0) + 1
        if c.topic == '/leica/pose/relative':
            st = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
            p = m.pose.position
            gt.write(f'{st:.9f} {p.x:.6f} {p.y:.6f} {p.z:.6f} 0 0 0 1\n')
print('[prepare] wrote', bag2, 'duration', dur, 's, messages:', counts)
