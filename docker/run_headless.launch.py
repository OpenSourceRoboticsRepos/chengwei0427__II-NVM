# Headless II-NVM launch (upstream launch/run.launch.py without rviz2), config path as argument.
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    cfg = LaunchConfiguration('config_file_path')
    return LaunchDescription([
        DeclareLaunchArgument('config_file_path', default_value='/opt/demo/mapping_ntu_viral.yaml'),
        Node(package='II_NVM', executable='II_NVM', name='II_NVM', output='screen',
             parameters=[{'config_file_path': cfg}]),
    ])
