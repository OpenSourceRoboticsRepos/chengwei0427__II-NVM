#!/usr/bin/env python3
"""Writes II-NVM /laser_odom (nav_msgs/Odometry) to a TUM file: t x y z qx qy qz qw."""
import sys
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile
from nav_msgs.msg import Odometry


class Recorder(Node):
    def __init__(self, path):
        super().__init__('traj_recorder')
        self.out = open(path, 'w')
        self.count = 0
        self.create_subscription(Odometry, '/laser_odom', self.cb, QoSProfile(depth=1000))

    def cb(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        self.out.write(f"{t:.9f} {p.x:.6f} {p.y:.6f} {p.z:.6f} {q.x:.8f} {q.y:.8f} {q.z:.8f} {q.w:.8f}\n")
        self.out.flush()
        self.count += 1


def main():
    rclpy.init()
    n = Recorder(sys.argv[1])
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, Exception):
        pass
    n.out.close()
    print(f"[traj_recorder] wrote {n.count} poses", flush=True)


if __name__ == '__main__':
    main()
