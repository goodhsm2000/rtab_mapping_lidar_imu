# # Description:
# #   In this example, we will record ALL lidar scans. An IMU or low latency odometry is required for this example.
# # 
# # Example:
# #   Launch your lidar sensor:
# #   $ ros2 launch velodyne_driver velodyne_driver_node-VLP16-launch.py
# #   $ ros2 launch velodyne_pointcloud velodyne_transform_node-VLP16-launch.py
# #   
# #   Launch your IMU sensor, make sure TF between lidar/base frame and imu is already calibrated.
# #     In this example, we assume the imu topic has 
# #     already the orientation estimated, if not, you can launch 
# #     imu_filter_madgwick_node (with use_mag:=false publish_tf:=false)
# #     and set imu_topic to output topic of the filter.
# #
# #   If a camera is used, make sure TF between lidar/base frame and camera is
# #     already calibrated. To provide image data to this example, you should use
# #     rtabmap_sync's rgbd_sync or stereo_sync node.
# #
# #   Launch the example by adjusting the lidar topic, imu topic and base frame:
# #   $ ros2 launch rtabmap_examples lidar3d.launch.py lidar_topic:=/velodyne_points imu_topic:=/imu/data frame_id:=velodyne

# from launch import LaunchDescription, LaunchContext
# from launch.actions import DeclareLaunchArgument, OpaqueFunction
# from launch.substitutions import LaunchConfiguration
# from launch_ros.actions import Node

# def launch_setup(context: LaunchContext, *args, **kwargs):
  
#   frame_id = LaunchConfiguration('frame_id')

#   external_odom_frame_id =  LaunchConfiguration('external_odom_frame_id').perform(context)

#   fixed_frame_from_imu = False
#   fixed_frame_id =  LaunchConfiguration('fixed_frame_id').perform(context)
#   if not fixed_frame_id:
#     if external_odom_frame_id:
#       fixed_frame_id = external_odom_frame_id
#     else:
#       fixed_frame_from_imu = True
#       fixed_frame_id = frame_id.perform(context) + "_stabilized"
  
#   imu_topic = LaunchConfiguration('imu_topic')
  
#   rgbd_image_topic = LaunchConfiguration('rgbd_image_topic')
#   rgbd_images_topic = LaunchConfiguration('rgbd_images_topic')
#   rgbd_image_used =  rgbd_image_topic.perform(context) != '' or rgbd_images_topic.perform(context) != ''
#   rgbd_cameras = 0 if rgbd_images_topic.perform(context) != '' else 1
  
#   lidar_topic = LaunchConfiguration('lidar_topic')
#   lidar_topic_value = lidar_topic.perform(context)
#   lidar_topic_deskewed = lidar_topic_value + "/deskewed"
  
#   voxel_size = LaunchConfiguration('voxel_size')
#   voxel_size_value = float(voxel_size.perform(context))
  
#   use_sim_time = LaunchConfiguration('use_sim_time')
  
#   localization = LaunchConfiguration('localization').perform(context)
#   localization = localization == 'true' or localization == 'True'
  
#   deskewing_slerp = LaunchConfiguration('deskewing_slerp').perform(context)
#   deskewing_slerp = deskewing_slerp == 'true' or deskewing_slerp == 'True'
  
#   # Rule of thumb:
#   max_correspondence_distance = voxel_size_value * 10.0

#   shared_parameters = {
#     'use_sim_time': use_sim_time,
#     'frame_id': frame_id,
#     'qos': LaunchConfiguration('qos'),
#     'approx_sync': rgbd_image_used,
#     'wait_for_transform': 0.2,
#     # RTAB-Map's internal parameters are strings:
#     'Icp/PointToPlane': 'true',
#     'Icp/Iterations': '10',
#     'Icp/VoxelSize': str(voxel_size_value),
#     'Icp/Epsilon': '0.001',
#     'Icp/PointToPlaneK': '20',
#     'Icp/PointToPlaneRadius': '0',
#     'Icp/MaxTranslation': '3',
#     'Icp/MaxCorrespondenceDistance': str(max_correspondence_distance),
#     'Icp/Strategy': '1',
#     'Icp/OutlierRatio': '0.7',
#   }

#   icp_odometry_parameters = {
#     'expected_update_rate': LaunchConfiguration('expected_update_rate'),
#     'wait_imu_to_init': True,
#     'odom_frame_id': 'icp_odom',
#     'guess_frame_id': fixed_frame_id,
#     # RTAB-Map's internal parameters are strings:
#     'Odom/ScanKeyFrameThr': '0.4',
#     'OdomF2M/ScanSubtractRadius': str(voxel_size_value),
#     'OdomF2M/ScanMaxSize': '15000',
#     'OdomF2M/BundleAdjustment': 'false',
#     'Icp/CorrespondenceRatio': '0.01'
#   }

#   rtabmap_parameters = {
#     'subscribe_depth': False,
#     'subscribe_rgb': False,
#     'subscribe_odom_info': not external_odom_frame_id,
#     'subscribe_scan_cloud': True,
#     'odom_frame_id': (external_odom_frame_id if external_odom_frame_id else ""),
#     'odom_sensor_sync': True, # This will adjust camera position based on difference between lidar and camera stamps.
#     # RTAB-Map's internal parameters are strings:
#     'Rtabmap/DetectionRate': '0', # indirectly set to 1 Hz by the assembling time below (1s)
#     'RGBD/ProximityMaxGraphDepth': '0',
#     'RGBD/ProximityPathMaxNeighbors': '1',
#     'RGBD/AngularUpdate': '0.05',
#     'RGBD/LinearUpdate': '0.05',
#     'RGBD/CreateOccupancyGrid': 'false',
#     'Mem/NotLinkedNodesKept': 'false',
#     'Mem/STMSize': '30',
#     'Reg/Strategy': '1',
#     'Icp/CorrespondenceRatio': str(LaunchConfiguration('min_loop_closure_overlap').perform(context))
#   }
  
#   remappings = [('imu', imu_topic),
#                 ('odom', 'icp_odom')]
#   if rgbd_image_used:
#     if rgbd_cameras == 1:
#       remappings.append(('rgbd_image', LaunchConfiguration('rgbd_image_topic')))
#     else:
#       remappings.append(('rgbd_images', LaunchConfiguration('rgbd_images_topic')))
    
#   arguments = []
#   if localization:
#     rtabmap_parameters['Mem/IncrementalMemory'] = 'False'
#     rtabmap_parameters['Mem/InitWMWithAllNodes'] = 'True'
#   else:
#     arguments.append('-d') # This will delete the previous database (~/.ros/rtabmap.db)
    
#   if external_odom_frame_id:
#     viz_topic = lidar_topic_deskewed
#   else:
#     viz_topic = 'odom_filtered_input_scan'
  
#   nodes = [
#     # Lidar deskewing
#     Node(
#       package='rtabmap_util', executable='lidar_deskewing', output='screen',
#       parameters=[{
#         'use_sim_time': use_sim_time,
#         'fixed_frame_id': fixed_frame_id,
#         'wait_for_transform': 0.2,
#         'slerp': deskewing_slerp}],
#       remappings=[
#           ('input_cloud', lidar_topic)
#       ]),
    
#     # Assemble deskewed scans based on icp odometry
#     Node(
#       package='rtabmap_util', executable='point_cloud_assembler', output='screen',
#       parameters=[{
#         'use_sim_time': use_sim_time,
#         'assembling_time': LaunchConfiguration('assembling_time'), 
#         'fixed_frame_id': (external_odom_frame_id if external_odom_frame_id else "")}], # This will make the node subscribing to icp odometry topic "icp_odom"
#       remappings=[('cloud', lidar_topic_deskewed),
#                   ('odom', 'icp_odom')]),
    
#     # Update the map
#     Node(
#       package='rtabmap_slam', executable='rtabmap', output='screen',
#       parameters=[shared_parameters, rtabmap_parameters,
#                   {'subscribe_rgbd': rgbd_image_used,
#                    'rgbd_cameras': rgbd_cameras,
#                    'topic_queue_size': 40,
#                    'sync_queue_size': 40,}],
#       remappings=remappings + [('scan_cloud', 'assembled_cloud'), ('gps/fix', LaunchConfiguration('gps_topic'))],
#       arguments=arguments), 

#     # Just for visualization
#     Node(
#       package='rtabmap_viz', executable='rtabmap_viz', output='screen',
#       parameters=[shared_parameters, rtabmap_parameters,
#                   {'odometry_node_name': "icp_odometry"}],
#       remappings=remappings + [('scan_cloud', viz_topic)])
#   ]
  
#   if not external_odom_frame_id:
#     # Lidar odometry
#     nodes.append(
#       Node(
#         package='rtabmap_odom', executable='icp_odometry', output='screen',
#         parameters=[shared_parameters, icp_odometry_parameters],
#         remappings=remappings + [('scan_cloud', lidar_topic_deskewed)]))
  
#   if fixed_frame_from_imu:
#     # Create a stabilized base frame based on imu for lidar deskewing
#     nodes.append(
#       Node(
#         package='rtabmap_util', executable='imu_to_tf', output='screen',
#         parameters=[{
#           'use_sim_time': use_sim_time,
#           'fixed_frame_id': fixed_frame_id,
#           'base_frame_id': frame_id,
#           'wait_for_transform_duration': 0.001}],
#         remappings=[('imu/data', imu_topic)]))
  
#   return nodes
  
# def generate_launch_description():
#   return LaunchDescription([

#     # Launch arguments
#     DeclareLaunchArgument(
#       'use_sim_time', default_value='false',
#       description='Use simulated clock.'),
    
#     DeclareLaunchArgument(
#       'frame_id', default_value='velodyne',
#       description='Base frame of the robot.'),
    
#     DeclareLaunchArgument(
#       'fixed_frame_id', default_value='',
#       description='Fixed frame used for lidar deskewing. If not set, we will generate one from IMU or external_odom_frame_id if not null.'),
    
#     DeclareLaunchArgument(
#       'external_odom_frame_id', default_value='',
#       description='Provide external odometry with TF, disabling icp_odometry.'),
    
#     DeclareLaunchArgument(
#       'localization', default_value='false',
#       description='Localization mode.'),

#     DeclareLaunchArgument(
#       'lidar_topic', default_value='/velodyne_points',
#       description='Name of the lidar PointCloud2 topic.'),

#     DeclareLaunchArgument(
#       'imu_topic', default_value='/imu/data',
#       description='Name of an IMU topic.'),
    
#     DeclareLaunchArgument(
#       'gps_topic', default_value='/gps/fix',
#       description='Name of a GPS topic.'),
    
#     DeclareLaunchArgument(
#       'rgbd_image_topic', default_value='',
#       description='RGBD image topic (ignored if empty). Would be the output of a rtabmap_sync\'s rgbd_sync, stereo_sync or rgb_sync node.'),
    
#     DeclareLaunchArgument(
#       'rgbd_images_topic', default_value='',
#       description='RGBD images topic (ignored if empty, override "rgbd_image_topic" if set). Would be the output of a rtabmap_sync\'s rgbdx_sync node.'),
    
#     DeclareLaunchArgument(
#       'voxel_size', default_value='0.1',
#       description='Voxel size (m) of the downsampled lidar point cloud. For indoor, set it between 0.1 and 0.3. For outdoor, set it to 0.5 or over.'),
    
#     DeclareLaunchArgument(
#       'min_loop_closure_overlap', default_value='0.2',
#       description='Minimum scan overlap pourcentage to accept a loop closure.'),
    
#     DeclareLaunchArgument(
#       'expected_update_rate', default_value='15.0',
#       description='Expected lidar frame rate. Ideally, set it slightly higher than actual frame rate, like 15 Hz for 10 Hz lidar scans.'),
    
#     DeclareLaunchArgument(
#       'assembling_time', default_value='1.0',
#       description='How much time (sec) we assemble lidar scans before sending them to mapping node.'),

#     DeclareLaunchArgument(
#       'deskewing_slerp', default_value='true',
#       description='Use fast slerp interpolation between first and last stamps of the scan for deskewing. It would less accruate than requesting TF for every points, but a lot faster. Enable this if the delay of the deskewed scan is significant larger than the original scan.'),

#     DeclareLaunchArgument(
#       'qos', default_value='1',
#       description='Quality of Service: 0=system default, 1=reliable, 2=best effort.'),

#     OpaqueFunction(function=launch_setup),
#   ])

# Description:
#   In this example, we will record ALL lidar scans. An IMU or low latency odometry is required for this example.
# 
# Example:
#   Launch your lidar sensor:
#   $ ros2 launch velodyne_driver velodyne_driver_node-VLP16-launch.py
#   $ ros2 launch velodyne_pointcloud velodyne_transform_node-VLP16-launch.py
#   
#   Launch your IMU sensor, make sure TF between lidar/base frame and imu is already calibrated.
#     In this example, we assume the imu topic has 
#     already the orientation estimated, if not, you can launch 
#     imu_filter_madgwick_node (with use_mag:=false publish_tf:=false)
#     and set imu_topic to output topic of the filter.
#
#   If a camera is used, make sure TF between lidar/base frame and camera is
#     already calibrated. To provide image data to this example, you should use
#     rtabmap_sync's rgbd_sync or stereo_sync node.
#
#   Launch the example by adjusting the lidar topic, imu topic and base frame:
#   $ ros2 launch rtabmap_examples lidar3d.launch.py lidar_topic:=/velodyne_points imu_topic:=/imu/data frame_id:=velodyne

# from launch import LaunchDescription, LaunchContext
# from launch.actions import DeclareLaunchArgument, OpaqueFunction
# from launch.substitutions import LaunchConfiguration
# from launch_ros.actions import Node

# def launch_setup(context: LaunchContext, *args, **kwargs):
  
#   frame_id = LaunchConfiguration('frame_id')

#   external_odom_frame_id =  LaunchConfiguration('external_odom_frame_id').perform(context)

#   fixed_frame_from_imu = False
#   fixed_frame_id =  LaunchConfiguration('fixed_frame_id').perform(context)
#   if not fixed_frame_id:
#     if external_odom_frame_id:
#       fixed_frame_id = external_odom_frame_id
#     else:
#       fixed_frame_from_imu = True
#       fixed_frame_id = frame_id.perform(context) + "_stabilized"
  
#   imu_topic = LaunchConfiguration('imu_topic')
  
#   rgbd_image_topic = LaunchConfiguration('rgbd_image_topic')
#   rgbd_images_topic = LaunchConfiguration('rgbd_images_topic')
#   rgbd_image_used =  rgbd_image_topic.perform(context) != '' or rgbd_images_topic.perform(context) != ''
#   rgbd_cameras = 0 if rgbd_images_topic.perform(context) != '' else 1
  
#   lidar_topic = LaunchConfiguration('lidar_topic')
#   lidar_topic_value = lidar_topic.perform(context)
#   lidar_topic_deskewed = lidar_topic_value + "/deskewed"
  
#   voxel_size = LaunchConfiguration('voxel_size')
#   voxel_size_value = float(voxel_size.perform(context))
  
#   use_sim_time = LaunchConfiguration('use_sim_time')
  
#   localization = LaunchConfiguration('localization').perform(context)
#   localization = localization == 'true' or localization == 'True'
  
#   deskewing_slerp = LaunchConfiguration('deskewing_slerp').perform(context)
#   deskewing_slerp = deskewing_slerp == 'true' or deskewing_slerp == 'True'
  
#   # Rule of thumb:
#   max_correspondence_distance = voxel_size_value * 10.0

#   shared_parameters = {
#     'use_sim_time': use_sim_time,
#     'frame_id': frame_id,
#     'qos': LaunchConfiguration('qos'),
#     'approx_sync': rgbd_image_used,
#     'wait_for_transform': 0.2,
#     # RTAB-Map's internal parameters are strings:
#     'Icp/PointToPlane': 'true',
#     'Icp/Iterations': '10',
#     'Icp/VoxelSize': str(voxel_size_value),
#     'Icp/Epsilon': '0.001',
#     'Icp/PointToPlaneK': '20',
#     'Icp/PointToPlaneRadius': '0',
#     'Icp/MaxTranslation': '3',
#     'Icp/MaxCorrespondenceDistance': str(max_correspondence_distance),
#     'Icp/Strategy': '1',
#     'Icp/OutlierRatio': '0.7',
#     # [MOD] ICP에서 0.5 m 이내 포인트 제거
#     'Icp/RangeMin': '0.5',
#   }

#   icp_odometry_parameters = {
#     'expected_update_rate': LaunchConfiguration('expected_update_rate'),
#     'wait_imu_to_init': True,
#     'odom_frame_id': 'icp_odom',
#     'guess_frame_id': fixed_frame_id,
#     # [MOD] 센서 근처(0.5 m 이내) 포인트 제거
#     'scan_range_min': 0.5,
#     # RTAB-Map's internal parameters are strings:
#     'Odom/ScanKeyFrameThr': '0.4',
#     'OdomF2M/ScanSubtractRadius': str(voxel_size_value),
#     'OdomF2M/ScanMaxSize': '15000',
#     'OdomF2M/BundleAdjustment': 'false',
#     'Icp/CorrespondenceRatio': '0.01'
#   }

#   rtabmap_parameters = {
#     'subscribe_depth': False,
#     'subscribe_rgb': False,
#     'subscribe_odom_info': not external_odom_frame_id,
#     'subscribe_scan_cloud': True,
#     'odom_frame_id': (external_odom_frame_id if external_odom_frame_id else ""),
#     'odom_sensor_sync': True, # This will adjust camera position based on difference between lidar and camera stamps.
#     # RTAB-Map's internal parameters are strings:
#     'Rtabmap/DetectionRate': '0', # indirectly set to 1 Hz by the assembling time below (1s)
#     'RGBD/ProximityMaxGraphDepth': '0',
#     'RGBD/ProximityPathMaxNeighbors': '1',
#     'RGBD/AngularUpdate': '0.05',
#     'RGBD/LinearUpdate': '0.05',
#     # 'RGBD/CreateOccupancyGrid': 'false',  # [OLD] Occupancy grid 사용 안 함
#     'RGBD/CreateOccupancyGrid': 'true',     # [MOD] LiDAR 기반 2D occupancy grid 생성
#     'Mem/NotLinkedNodesKept': 'false',
#     'Mem/STMSize': '30',
#     'Reg/Strategy': '1',
#     'Icp/CorrespondenceRatio': str(LaunchConfiguration('min_loop_closure_overlap').perform(context)),
#     # [MOD] ===== Occupancy Grid 설정 (LiDAR + 차량 크기 + 바닥 제거) =====
#     'Grid/FromDepth': 'false',          # LiDAR(scan_cloud)에서 grid 생성, depth 이미지 사용 안 함
#     'Grid/3D': 'false',                 # 2D occupancy grid만, 3D point cloud는 데이터베이스에 그대로 저장
#     'Grid/RangeMin': '0.5',             # 0.5 m 이내 포인트는 grid에서도 제외
#     'Grid/MaxObstacleHeight': '1.765',  # 차량 높이까지만 장애물로 처리 (그 위는 무시)
#     'Grid/FootprintLength': '2.38',     # 차량 세로 길이 (m)
#     'Grid/FootprintWidth': '1.2',       # 차량 가로 길이 (m)
#     'Grid/FootprintHeight': '1.765',    # 차량 높이 (m)
#     'Grid/NormalsSegmentation': 'true', # normal 기반으로 ground / obstacle 분리
#     'Grid/MaxGroundHeight': '0.05',     # 지면에서 ±5cm 이내는 ground로 간주 (occupancy에서 제거)
#     # [MOD] ===============================================
#   }
  
#   remappings = [('imu', imu_topic),
#                 ('odom', 'icp_odom')]
#   if rgbd_image_used:
#     if rgbd_cameras == 1:
#       remappings.append(('rgbd_image', LaunchConfiguration('rgbd_image_topic')))
#     else:
#       remappings.append(('rgbd_images', LaunchConfiguration('rgbd_images_topic')))
    
#   arguments = []
#   if localization:
#     rtabmap_parameters['Mem/IncrementalMemory'] = 'False'
#     rtabmap_parameters['Mem/InitWMWithAllNodes'] = 'True'
#   else:
#     arguments.append('-d') # This will delete the previous database (~/.ros/rtabmap.db)
    
#   if external_odom_frame_id:
#     viz_topic = lidar_topic_deskewed
#   else:
#     viz_topic = 'odom_filtered_input_scan'
  
#   nodes = [
#     # Lidar deskewing
#     Node(
#       package='rtabmap_util', executable='lidar_deskewing', output='screen',
#       parameters=[{
#         'use_sim_time': use_sim_time,
#         'fixed_frame_id': fixed_frame_id,
#         'wait_for_transform': 0.2,
#         'slerp': deskewing_slerp}],
#       remappings=[
#           ('input_cloud', lidar_topic)
#       ]),
    
#     # Assemble deskewed scans based on icp odometry
#     Node(
#       package='rtabmap_util', executable='point_cloud_assembler', output='screen',
#       parameters=[{
#         'use_sim_time': use_sim_time,
#         'assembling_time': LaunchConfiguration('assembling_time'), 
#         'fixed_frame_id': (external_odom_frame_id if external_odom_frame_id else "")}], # This will make the node subscribing to icp odometry topic "icp_odom"
#       remappings=[('cloud', lidar_topic_deskewed),
#                   ('odom', 'icp_odom')]),
    
#     # Update the map
#     Node(
#       package='rtabmap_slam', executable='rtabmap', output='screen',
#       parameters=[shared_parameters, rtabmap_parameters,
#                   {'subscribe_rgbd': rgbd_image_used,
#                    'rgbd_cameras': rgbd_cameras,
#                    'topic_queue_size': 40,
#                    'sync_queue_size': 40,}],
#       remappings=remappings + [('scan_cloud', 'assembled_cloud'), ('gps/fix', LaunchConfiguration('gps_topic'))],
#       arguments=arguments), 

#     # Just for visualization
#     Node(
#       package='rtabmap_viz', executable='rtabmap_viz', output='screen',
#       parameters=[shared_parameters, rtabmap_parameters,
#                   {'odometry_node_name': "icp_odometry"}],
#       remappings=remappings + [('scan_cloud', viz_topic)])
#   ]
  
#   if not external_odom_frame_id:
#     # Lidar odometry
#     nodes.append(
#       Node(
#         package='rtabmap_odom', executable='icp_odometry', output='screen',
#         parameters=[shared_parameters, icp_odometry_parameters],
#         remappings=remappings + [('scan_cloud', lidar_topic_deskewed)]))
  
#   if fixed_frame_from_imu:
#     # Create a stabilized base frame based on imu for lidar deskewing
#     nodes.append(
#       Node(
#         package='rtabmap_util', executable='imu_to_tf', output='screen',
#         parameters=[{
#           'use_sim_time': use_sim_time,
#           'fixed_frame_id': fixed_frame_id,
#           'base_frame_id': frame_id,
#           'wait_for_transform_duration': 0.001}],
#         remappings=[('imu/data', imu_topic)]))
  
#   return nodes
  
# def generate_launch_description():
#   return LaunchDescription([

#     # Launch arguments
#     DeclareLaunchArgument(
#       'use_sim_time', default_value='false',
#       description='Use simulated clock.'),
    
#     DeclareLaunchArgument(
#       'frame_id',
#       # default_value='velodyne',  # [OLD]
#       default_value='base_link',   # [MOD] 차량 중심(차체 기준) frame
#       description='Base frame of the robot.'),
    
#     DeclareLaunchArgument(
#       'fixed_frame_id', default_value='',
#       description='Fixed frame used for lidar deskewing. If not set, we will generate one from IMU or external_odom_frame_id if not null.'),
    
#     DeclareLaunchArgument(
#       'external_odom_frame_id', default_value='',
#       description='Provide external odometry with TF, disabling icp_odometry.'),
    
#     DeclareLaunchArgument(
#       'localization', default_value='false',
#       description='Localization mode.'),

#     DeclareLaunchArgument(
#       'lidar_topic',
#       # default_value='/velodyne_points',  # [OLD]
#       default_value='/ouster/points',       # [MOD] Ouster LiDAR 포인트 토픽 (필요시 변경)
#       description='Name of the lidar PointCloud2 topic.'),

#     DeclareLaunchArgument(
#       'imu_topic',
#       # default_value='/imu/data',  # [OLD]
#       # default_value='/ouster/imu', # [MOD] LiDAR 내장 IMU 토픽 (필요시 변경)
#       default_value='/imu/data',
#       description='Name of an IMU topic.'),
    
#     DeclareLaunchArgument(
#       'gps_topic', default_value='/gps/fix',
#       description='Name of a GPS topic.'),
    
#     DeclareLaunchArgument(
#       'rgbd_image_topic', default_value='',
#       description='RGBD image topic (ignored if empty). Would be the output of a rtabmap_sync\'s rgbd_sync, stereo_sync or rgb_sync node.'),
    
#     DeclareLaunchArgument(
#       'rgbd_images_topic', default_value='',
#       description='RGBD images topic (ignored if empty, override "rgbd_image_topic" if set). Would be the output of a rtabmap_sync\'s rgbdx_sync node.'),
    
#     DeclareLaunchArgument(
#       'voxel_size', default_value='0.1',
#       description='Voxel size (m) of the downsampled lidar point cloud. For indoor, set it between 0.1 and 0.3. For outdoor, set it to 0.5 or over.'),
    
#     DeclareLaunchArgument(
#       'min_loop_closure_overlap', default_value='0.2',
#       description='Minimum scan overlap pourcentage to accept a loop closure.'),
    
#     DeclareLaunchArgument(
#       'expected_update_rate', default_value='15.0',
#       description='Expected lidar frame rate. Ideally, set it slightly higher than actual frame rate, like 15 Hz for 10 Hz lidar scans.'),
    
#     DeclareLaunchArgument(
#       'assembling_time', default_value='1.0',
#       description='How much time (sec) we assemble lidar scans before sending them to mapping node.'),

#     DeclareLaunchArgument(
#       'deskewing_slerp', default_value='true',
#       description='Use fast slerp interpolation between first and last stamps of the scan for deskewing. It would less accruate than requesting TF for every points, but a lot faster. Enable this if the delay of the deskewed scan is significant larger than the original scan.'),

#     DeclareLaunchArgument(
#       'qos', default_value='1',
#       description='Quality of Service: 0=system default, 1=reliable, 2=best effort.'),

#     OpaqueFunction(function=launch_setup),
#   ])

from launch import LaunchDescription, LaunchContext
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def launch_setup(context: LaunchContext, *args, **kwargs):
  
  frame_id = LaunchConfiguration('frame_id')

  external_odom_frame_id =  LaunchConfiguration('external_odom_frame_id').perform(context)

  fixed_frame_from_imu = False
  fixed_frame_id =  LaunchConfiguration('fixed_frame_id').perform(context)
  if not fixed_frame_id:
    if external_odom_frame_id:
      fixed_frame_id = external_odom_frame_id
    else:
      fixed_frame_from_imu = True
      fixed_frame_id = frame_id.perform(context) + "_stabilized"
  
  imu_topic = LaunchConfiguration('imu_topic')
  
  rgbd_image_topic = LaunchConfiguration('rgbd_image_topic')
  rgbd_images_topic = LaunchConfiguration('rgbd_images_topic')
  rgbd_image_used =  rgbd_image_topic.perform(context) != '' or rgbd_images_topic.perform(context) != ''
  rgbd_cameras = 0 if rgbd_images_topic.perform(context) != '' else 1
  
  lidar_topic = LaunchConfiguration('lidar_topic')
  lidar_topic_value = lidar_topic.perform(context)
  lidar_topic_deskewed = lidar_topic_value + "/deskewed"
  
  voxel_size = LaunchConfiguration('voxel_size')
  voxel_size_value = float(voxel_size.perform(context))
  
  use_sim_time = LaunchConfiguration('use_sim_time')
  
  localization = LaunchConfiguration('localization').perform(context)
  localization = localization == 'true' or localization == 'True'
  
  deskewing_slerp = LaunchConfiguration('deskewing_slerp').perform(context)
  deskewing_slerp = deskewing_slerp == 'true' or deskewing_slerp == 'True'
  
  # Rule of thumb:
  max_correspondence_distance = voxel_size_value * 10.0

  shared_parameters = {
    'use_sim_time': use_sim_time,
    'frame_id': frame_id,
    'qos': LaunchConfiguration('qos'),
    'approx_sync': rgbd_image_used,
    'wait_for_transform': 0.2,
    # RTAB-Map's internal parameters are strings:
    'Icp/PointToPlane': 'true',
    'Icp/Iterations': '10',
    'Icp/VoxelSize': str(voxel_size_value),
    'Icp/Epsilon': '0.001',
    'Icp/PointToPlaneK': '20',
    'Icp/PointToPlaneRadius': '0',
    'Icp/MaxTranslation': '3',
    'Icp/MaxCorrespondenceDistance': str(max_correspondence_distance),
    'Icp/Strategy': '1',
    'Icp/OutlierRatio': '0.7',
    # [MOD_RANGE] ICP에서 0.5 m 이내 포인트 제거 (센서 너무 가까운 부분 날리기)
    # 'Icp/RangeMin': '0.0',  # [OLD]
    'Icp/RangeMin': '0.5',
  }

  icp_odometry_parameters = {
    'expected_update_rate': LaunchConfiguration('expected_update_rate'),
    'wait_imu_to_init': True,
    'odom_frame_id': 'icp_odom',
    'guess_frame_id': fixed_frame_id,
    # [MOD_RANGE] 센서 근처(0.5 m 이내) 포인트 제거
    # 'scan_range_min': 0.0,   # [OLD]
    'scan_range_min': 0.5,
    # RTAB-Map's internal parameters are strings:
    'Odom/ScanKeyFrameThr': '0.4',
    'OdomF2M/ScanSubtractRadius': str(voxel_size_value),
    'OdomF2M/ScanMaxSize': '15000',
    'OdomF2M/BundleAdjustment': 'false',
    'Icp/CorrespondenceRatio': '0.01'
  }

  rtabmap_parameters = {
    'subscribe_depth': False,
    'subscribe_rgb': False,
    'subscribe_odom_info': not external_odom_frame_id,
    'subscribe_scan_cloud': True,
    'odom_frame_id': (external_odom_frame_id if external_odom_frame_id else ""),
    'odom_sensor_sync': True, # This will adjust camera position based on difference between lidar and camera stamps.
    # RTAB-Map's internal parameters are strings:
    'Rtabmap/DetectionRate': '0', # indirectly set to 1 Hz by the assembling time below (1s)
    'RGBD/ProximityMaxGraphDepth': '0',
    'RGBD/ProximityPathMaxNeighbors': '1',
    'RGBD/AngularUpdate': '0.05',
    'RGBD/LinearUpdate': '0.05',
    # 'RGBD/CreateOccupancyGrid': 'false',  # [OLD] Occupancy grid 사용 안 함
    'RGBD/CreateOccupancyGrid': 'true',     # [MOD_GRID] LiDAR 기반 2D occupancy grid 생성
    'Mem/NotLinkedNodesKept': 'false',
    'Mem/STMSize': '30',
    'Reg/Strategy': '1',
    'Icp/CorrespondenceRatio': str(LaunchConfiguration('min_loop_closure_overlap').perform(context)),

    # ===== [MOD_GRID] Occupancy Grid 설정 (LiDAR + 차량 크기 + 바닥/자차 제거 + 잡음 필터링) =====
    # LiDAR에서 직접 grid 생성 (depth 이미지 X)
    # 'Grid/FromDepth': 'true',          # [OLD]
    'Grid/FromDepth': 'false',           # LiDAR(scan_cloud)에서 grid 생성

    # 2D occupancy grid만 사용 (3D map은 point cloud로 따로 유지)
    # 'Grid/3D': 'true',                 # [OLD]
    'Grid/3D': 'false',

    # 너무 가까운 포인트 제거 (0.5m 이내)
    # 'Grid/RangeMin': '0.0',            # [OLD]
    'Grid/RangeMin': '0.5',

    # [MOD_FOOTPRINT] 차량 자체(지붕/보닛 등) 제거용 footprint 설정
    # 차량 스펙: 세로 2.38m, 가로 1.2m, 높이 1.765m (base_link 기준)
    'Grid/FootprintLength': '2.38',
    'Grid/FootprintWidth': '1.2',
    'Grid/FootprintHeight': '1.765',

    # [MOD_OBS_HEIGHT] 장애물로 볼 최대 높이 (차량 높이까지만 확실히 사용)
    # 0이면 비활성화인데, 여기서는 차량 높이까지만 map에 반영하도록 제한
    # 'Grid/MaxObstacleHeight': '0.0',   # [OLD]
    'Grid/MaxObstacleHeight': '1.765',

    # [MOD_GROUND] 바닥 제거: normal 기반 ground/obstacle 분리
    'Grid/NormalsSegmentation': 'true',  # 기본적으로 true 이지만 명시
    # MaxGroundHeight는 fast passthrough 모드에서 주로 쓰이지만,
    # 혹시 높이 기반으로도 ground를 더 강하게 제한하고 싶으면 조금만 허용
    # 'Grid/MaxGroundHeight': '0.0',     # [OLD]
    'Grid/MaxGroundHeight': '0.05',      # 지면에서 ±5cm 안쪽은 ground

    # Ground는 장애물로 쓰지 않음 (free space로 처리)
    # (기본값이 false이긴 하지만, 확실히 명시)
    'Grid/GroundIsObstacle': 'false',

    # [MOD_NOISE] 작은 클러스터(노이즈/일부 동적 포인트) 제거
    # 너무 크게 두면 진짜 장애물도 사라질 수 있어서 적당히 타이트하게 설정
    # radius 안에 이웃이 MinNeighbors보다 적으면 제거
    'Grid/NoiseFilteringRadius': '0.5',
    'Grid/NoiseFilteringMinNeighbors': '3',
    # 필요하면 ClusterRadius/MinClusterSize도 조절 가능:
    # 'Grid/ClusterRadius': '0.3',
    # 'Grid/MinClusterSize': '20',
    # =====================================================================
  }
  
  remappings = [('imu', imu_topic),
                ('odom', 'icp_odom')]
  if rgbd_image_used:
    if rgbd_cameras == 1:
      remappings.append(('rgbd_image', LaunchConfiguration('rgbd_image_topic')))
    else:
      remappings.append(('rgbd_images', LaunchConfiguration('rgbd_images_topic')))
    
  arguments = []
  if localization:
    rtabmap_parameters['Mem/IncrementalMemory'] = 'False'
    rtabmap_parameters['Mem/InitWMWithAllNodes'] = 'True'
  else:
    arguments.append('-d') # This will delete the previous database (~/.ros/rtabmap.db)
    
  if external_odom_frame_id:
    viz_topic = lidar_topic_deskewed
  else:
    viz_topic = 'odom_filtered_input_scan'
  
  nodes = [
    # Lidar deskewing
    Node(
      package='rtabmap_util', executable='lidar_deskewing', output='screen',
      parameters=[{
        'use_sim_time': use_sim_time,
        'fixed_frame_id': fixed_frame_id,
        'wait_for_transform': 0.2,
        'slerp': deskewing_slerp}],
      remappings=[
          ('input_cloud', lidar_topic)
      ]),
    
    # Assemble deskewed scans based on icp odometry
    Node(
      package='rtabmap_util', executable='point_cloud_assembler', output='screen',
      parameters=[{
        'use_sim_time': use_sim_time,
        'assembling_time': LaunchConfiguration('assembling_time'), 
        'fixed_frame_id': (external_odom_frame_id if external_odom_frame_id else "")}], # This will make the node subscribing to icp odometry topic "icp_odom"
      remappings=[('cloud', lidar_topic_deskewed),
                  ('odom', 'icp_odom')]),
    
    # Update the map
    Node(
      package='rtabmap_slam', executable='rtabmap', output='screen',
      parameters=[shared_parameters, rtabmap_parameters,
                  {'subscribe_rgbd': rgbd_image_used,
                   'rgbd_cameras': rgbd_cameras,
                   'topic_queue_size': 40,
                   'sync_queue_size': 40,}],
      remappings=remappings + [('scan_cloud', 'assembled_cloud'), ('gps/fix', LaunchConfiguration('gps_topic'))],
      arguments=arguments), 

    # Just for visualization
    Node(
      package='rtabmap_viz', executable='rtabmap_viz', output='screen',
      parameters=[shared_parameters, rtabmap_parameters,
                  {'odometry_node_name': "icp_odometry"}],
      remappings=remappings + [('scan_cloud', viz_topic)])
  ]
  
  if not external_odom_frame_id:
    # Lidar odometry
    nodes.append(
      Node(
        package='rtabmap_odom', executable='icp_odometry', output='screen',
        parameters=[shared_parameters, icp_odometry_parameters],
        remappings=remappings + [('scan_cloud', lidar_topic_deskewed)]))
  
  if fixed_frame_from_imu:
    # Create a stabilized base frame based on imu for lidar deskewing
    nodes.append(
      Node(
        package='rtabmap_util', executable='imu_to_tf', output='screen',
        parameters=[{
          'use_sim_time': use_sim_time,
          'fixed_frame_id': fixed_frame_id,
          'base_frame_id': frame_id,
          'wait_for_transform_duration': 0.001}],
        remappings=[('imu/data', imu_topic)]))
  
  return nodes
  
def generate_launch_description():
  return LaunchDescription([

    # Launch arguments
    DeclareLaunchArgument(
      'use_sim_time', default_value='false',
      description='Use simulated clock.'),
    
    DeclareLaunchArgument(
      'frame_id',
      # default_value='velodyne',  # [OLD]
      default_value='base_link',   # [MOD_FRAME] 차량 중심(차체 기준) frame
      description='Base frame of the robot.'),
    
    DeclareLaunchArgument(
      'fixed_frame_id', default_value='',
      description='Fixed frame used for lidar deskewing. If not set, we will generate one from IMU or external_odom_frame_id if not null.'),
    
    DeclareLaunchArgument(
      'external_odom_frame_id', default_value='',
      description='Provide external odometry with TF, disabling icp_odometry.'),
    
    DeclareLaunchArgument(
      'localization', default_value='false',
      description='Localization mode.'),

    DeclareLaunchArgument(
      'lidar_topic',
      # default_value='/velodyne_points',  # [OLD]
      default_value='/ouster/points',       # [MOD_LIDAR] Ouster LiDAR 포인트 토픽
      description='Name of the lidar PointCloud2 topic.'),

    DeclareLaunchArgument(
      'imu_topic',
      # default_value='/imu/data',  # [OLD]
      # default_value='/ouster/imu', # [ALT] LiDAR 내장 IMU 토픽 (필요시 직접 변경)
      default_value='/imu/data',
      description='Name of an IMU topic.'),
    
    DeclareLaunchArgument(
      'gps_topic', default_value='/gps/fix',
      description='Name of a GPS topic.'),
    
    DeclareLaunchArgument(
      'rgbd_image_topic', default_value='',
      description='RGBD image topic (ignored if empty). Would be the output of a rtabmap_sync\'s rgbd_sync, stereo_sync or rgb_sync node.'),
    
    DeclareLaunchArgument(
      'rgbd_images_topic', default_value='',
      description='RGBD images topic (ignored if empty, override "rgbd_image_topic" if set). Would be the output of a rtabmap_sync\'s rgbdx_sync node.'),
    
    DeclareLaunchArgument(
      'voxel_size', default_value='0.1',
      description='Voxel size (m) of the downsampled lidar point cloud. For indoor, set it between 0.1 and 0.3. For outdoor, set it to 0.5 or over.'),
    
    DeclareLaunchArgument(
      'min_loop_closure_overlap', default_value='0.2',
      description='Minimum scan overlap pourcentage to accept a loop closure.'),
    
    DeclareLaunchArgument(
      'expected_update_rate', default_value='15.0',
      description='Expected lidar frame rate. Ideally, set it slightly higher than actual frame rate, like 15 Hz for 10 Hz lidar scans.'),
    
    DeclareLaunchArgument(
      'assembling_time', default_value='1.0',
      description='How much time (sec) we assemble lidar scans before sending them to mapping node.'),

    DeclareLaunchArgument(
      'deskewing_slerp', default_value='true',
      description='Use fast slerp interpolation between first and last stamps of the scan for deskewing. It would less accruate than requesting TF for every points, but a lot faster. Enable this if the delay of the deskewed scan is significant larger than the original scan.'),

    DeclareLaunchArgument(
      'qos', default_value='1',
      description='Quality of Service: 0=system default, 1=reliable, 2=best effort.'),

    OpaqueFunction(function=launch_setup),
  ])
