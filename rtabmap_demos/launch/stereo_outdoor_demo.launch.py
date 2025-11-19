# Requirements:
#   Download one or both rosbags:
#    * stereo_outdoorA.db3: https://drive.google.com/file/d/1O7mCXg_sw4tZY1S88a-n96O6OulmqvqI/view?usp=drive_link
#    * stereo_outdoorB.db3: https://drive.google.com/file/d/1mSu7418Fkbe-hIz2-3Mi936PrWuD2un_/view?usp=drive_link
#
# Example:
#
#   SLAM:
#     $ ros2 launch rtabmap_demos stereo_outdoor_demo.launch.py  rviz:=true rtabmap_viz:=true
#
#   Rosbag:
#     $ ros2 bag play stereo_outdoorA.db3 --clock
#     when done, you can play the secon bag:
#     $ ros2 bag play stereo_outdoorB.db3 --clock

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node, SetParameter, SetRemap
import os
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():

    pkg_stereo_image_proc = get_package_share_directory('stereo_image_proc')

    # Paths
    stereo_image_proc_launch = PathJoinSubstitution(
        [pkg_stereo_image_proc, 'launch', 'stereo_image_proc.launch.py'])

    localization = LaunchConfiguration('localization')

    parameters={
          'frame_id':'base_footprint',
          'subscribe_rgbd':True,
          'approx_sync':False,  # RTAB-Map 내부 RGBD sync 기본값
          'map_negative_poses_ignored':True,
          'subscribe_odom_info': True,
          # RTAB-Map 내부 파라미터는 문자열
          'OdomF2M/MaxSize': '1000',
          'GFTT/MinDistance': '10',
          'GFTT/QualityLevel': '0.00001',
          # 'Kp/DetectorStrategy': '6',
          # 'Vis/FeatureType': '6'
    }

    remappings=[
         ('rgbd_image', '/stereo_camera/rgbd_image'),
         ('odom',       '/vo')]

    config_rviz = os.path.join(
        get_package_share_directory('rtabmap_demos'), 'config', 'demo_robot_mapping.rviz'
    )

    return LaunchDescription([

        # Launch arguments
        DeclareLaunchArgument('rtabmap_viz',  default_value='false',  description='Launch RTAB-Map UI (optional).'),
        DeclareLaunchArgument('rviz',         default_value='true',   description='Launch RVIZ (optional).'),
        DeclareLaunchArgument('localization', default_value='false',  description='Launch in localization mode.'),
        DeclareLaunchArgument('rviz_cfg', default_value=config_rviz,  description='Configuration path of rviz2.'),

        SetParameter(name='use_sim_time', value=True),

        # ───────────────── Nodes ─────────────────

        # 1) bag가 주는 compressed 이미지를 raw로 변환
        Node(
            package='image_transport', executable='republish', name='republish_left', output='screen',
            namespace='stereo_camera',
            arguments=['compressed', 'raw'],
            remappings=[('in/compressed', 'left/image_raw_throttle/compressed'),
                        ('out',           'left/image_raw')]),
        Node(
            package='image_transport', executable='republish', name='republish_right', output='screen',
            namespace='stereo_camera',
            arguments=['compressed', 'raw'],
            remappings=[('in/compressed', 'right/image_raw_throttle/compressed'),
                        ('out',           'right/image_raw')]),

        # 2) stereo_image_proc (rectify, disparity, points 등)
        GroupAction(
            actions=[
                # camera_info → camera_info_throttle (원본 구조 유지)
                SetRemap(src='camera_info',dst='camera_info_throttle'),
                SetRemap(src='camera_info',dst='camera_info_throttle'),

                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource([stereo_image_proc_launch]),
                    launch_arguments=[
                        ('left_namespace', 'stereo_camera/left'),
                        ('right_namespace', 'stereo_camera/right'),
                        ('disparity_range', '128'),
                    ]
                ),
            ]
        ),

        # 3) 좌/우 rectified + camera_info 동기 → /stereo_camera/rgbd_image
        # Node(
        #     package='rtabmap_sync', executable='stereo_sync', output='screen',
        #     namespace='stereo_camera',
        #     # ★ bag 특성상 근소한 타임 오차가 있으니 approx_sync를 켭니다.
        #     parameters=[{'approx_sync': True,
        #                  'approx_sync_max_interval': 0.02,
        #                  'image_transport':'raw'}],
        #     remappings=[
        #         ('left/image_rect',   'left/image_rect'),
        #         ('right/image_rect',  'right/image_rect'),
        #         # bag가 내보내는 camera_info_throttle를 그대로 사용
        #         ('left/camera_info',  'left/camera_info_throttle'),
        #         ('right/camera_info', 'right/camera_info_throttle')]),

        Node(
            package='rtabmap_sync', executable='stereo_sync', output='screen',
            namespace='stereo_camera',
            parameters=[{'approx_sync': True, 'approx_sync_max_interval': 0.02, 'image_transport':'raw'}],
            remappings=[
                ('left/image_rect',   'left/image_rect_color'),
                ('right/image_rect',  'right/image_rect_color'),
                ('left/camera_info',  'left/camera_info_throttle'),
                ('right/camera_info', 'right/camera_info_throttle')]),


        # 4) Visual odometry
        Node(
            package='rtabmap_odom', executable='stereo_odometry', output='screen',
            parameters=[parameters],
            remappings=remappings),

        # 5) SLAM mode
        Node(
            condition=UnlessCondition(localization),
            package='rtabmap_slam', executable='rtabmap', output='screen',
            parameters=[parameters],
            remappings=remappings,
            arguments=['-d']),  # ~/.ros/rtabmap.db 초기화

        # 6) Localization mode
        Node(
            condition=IfCondition(localization),
            package='rtabmap_slam', executable='rtabmap', output='screen',
            parameters=[parameters,
              {'Mem/IncrementalMemory':'False',
               'Mem/InitWMWithAllNodes':'True'}],
            remappings=remappings),

        # 7) 시각화
        Node(
            package='rtabmap_viz', executable='rtabmap_viz', output='screen',
            condition=IfCondition(LaunchConfiguration("rtabmap_viz")),
            parameters=[parameters,
                        {"odometry_node_name": 'stereo_odometry'}],
            remappings=remappings),
        Node(
            package='rviz2', executable='rviz2', name="rviz2", output='screen',
            condition=IfCondition(LaunchConfiguration("rviz")),
            arguments=[["-d"], [LaunchConfiguration("rviz_cfg")]]),
    ])

