#!/usr/bin/env python3
import math
import numpy as np

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration  # Duration import

from sensor_msgs.msg import PointCloud2, PointField
try:
    # ROS2 Humble 기준
    from sensor_msgs_py import point_cloud2 as pc2
except ImportError:
    from sensor_msgs import point_cloud2 as pc2

import tf2_ros
from geometry_msgs.msg import TransformStamped


def quat_to_rotation_matrix(x, y, z, w):
    """쿼터니언 → 3x3 회전행렬"""
    norm = math.sqrt(x*x + y*y + z*z + w*w)
    if norm == 0.0:
        return np.eye(3, dtype=np.float32)
    x /= norm
    y /= norm
    z /= norm
    w /= norm

    xx = x * x
    yy = y * y
    zz = z * z
    xy = x * y
    xz = x * z
    yz = y * z
    wx = w * x
    wy = w * y
    wz = w * z

    R = np.array([
        [1.0 - 2.0 * (yy + zz),     2.0 * (xy - wz),         2.0 * (xz + wy)],
        [2.0 * (xy + wz),           1.0 - 2.0 * (xx + zz),   2.0 * (yz - wx)],
        [2.0 * (xz - wy),           2.0 * (yz + wx),         1.0 - 2.0 * (xx + yy)]
    ], dtype=np.float32)
    return R


class CloudFilterNode(Node):
    def __init__(self):
        super().__init__('ouster_cloud_filter')

        # ===== 파라미터 선언 =====
        self.declare_parameter('input_topic', '/ouster/points')
        self.declare_parameter('output_topic', '/ouster/points_filtered')
        self.declare_parameter('base_frame', 'base_link')

        # 최소 거리 (m)
        self.declare_parameter('min_range', 0.5)

        # 차량 크기 (m) – base_link 기준 박스
        self.declare_parameter('ego_length', 2.38)
        self.declare_parameter('ego_width', 1.2)
        self.declare_parameter('ego_height', 1.9)

        # === ground 제거용 파라미터 (grid 기반) ===
        # xy 그리드 크기 (m) – 셀 하나의 가로/세로 크기
        self.declare_parameter('ground_cell_size', 0.5)
        # 각 셀 최저 z + threshold 까지를 ground로 간주
        self.declare_parameter('ground_height_thresh', 0.1)

        # ===== 파라미터 읽기 =====
        self.input_topic = self.get_parameter('input_topic').get_parameter_value().string_value
        self.output_topic = self.get_parameter('output_topic').get_parameter_value().string_value
        self.base_frame = self.get_parameter('base_frame').get_parameter_value().string_value

        self.min_range = self.get_parameter('min_range').get_parameter_value().double_value
        self.ego_length = self.get_parameter('ego_length').get_parameter_value().double_value
        self.ego_width = self.get_parameter('ego_width').get_parameter_value().double_value
        self.ego_height = self.get_parameter('ego_height').get_parameter_value().double_value

        self.ground_cell_size = self.get_parameter(
            'ground_cell_size').get_parameter_value().double_value
        self.ground_height_thresh = self.get_parameter(
            'ground_height_thresh').get_parameter_value().double_value

        self.get_logger().info(f'Input topic : {self.input_topic}')
        self.get_logger().info(f'Output topic: {self.output_topic}')
        self.get_logger().info(f'Base frame  : {self.base_frame}')
        self.get_logger().info(f'min_range   : {self.min_range}')
        self.get_logger().info(
            f'ego box(LxWxH): {self.ego_length} x {self.ego_width} x {self.ego_height}'
        )
        self.get_logger().info(
            f'ground_cell_size: {self.ground_cell_size}, '
            f'ground_height_thresh: {self.ground_height_thresh}'
        )

        # TF 버퍼/리스너
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)

        # 서브/퍼블리셔
        self.sub = self.create_subscription(
            PointCloud2, self.input_topic, self.cloud_callback, 10
        )
        self.pub = self.create_publisher(PointCloud2, self.output_topic, 10)

    def cloud_callback(self, msg: PointCloud2):
        # msg.header.frame_id (예: "os_lidar") → base_link 변환 찾기
        try:
            transform: TransformStamped = self.tf_buffer.lookup_transform(
                self.base_frame,
                msg.header.frame_id,
                rclpy.time.Time(),                # 최신 TF
                timeout=Duration(seconds=0.2)
            )
        except Exception as e:
            self.get_logger().warn(
                f'Failed to lookup TF {self.base_frame} <- {msg.header.frame_id}: {e}'
            )
            return

        # 변환 → 회전행렬/병진 벡터
        t = transform.transform.translation
        q = transform.transform.rotation
        R = quat_to_rotation_matrix(q.x, q.y, q.z, q.w)   # 3x3
        T = np.array([t.x, t.y, t.z], dtype=np.float32)   # (3,)

        # PointCloud2 → numpy (x, y, z, intensity)
        points = list(pc2.read_points(
            msg, field_names=('x', 'y', 'z', 'intensity'), skip_nans=True
        ))
        if len(points) == 0:
            return

        points_arr = np.asarray(points)
        if points_arr.dtype.fields is not None:
            x = points_arr['x'].astype(np.float32)
            y = points_arr['y'].astype(np.float32)
            z = points_arr['z'].astype(np.float32)
            inten = points_arr['intensity'].astype(np.float32)
            pts = np.stack([x, y, z, inten], axis=1)   # (N,4)
        else:
            pts = points_arr.astype(np.float32)

        pts_xyz_sensor = pts[:, 0:3]              # (N,3)
        intensities = pts[:, 3]                   # (N,)

        # 센서좌표 → base_link 좌표
        pts_xyz_base = (R @ pts_xyz_sensor.T + T.reshape(3, 1)).T  # (N,3)

        # ====== 필터 조건들 ======

        # 1) 최소 거리
        ranges = np.linalg.norm(pts_xyz_base, axis=1)
        mask_range = ranges >= self.min_range

        # 2) 차체 박스 제거 (base_link 기준)
        half_L = self.ego_length / 2.0
        half_W = self.ego_width / 2.0

        inside_x = np.abs(pts_xyz_base[:, 0]) < half_L
        inside_y = np.abs(pts_xyz_base[:, 1]) < half_W
        inside_z = (pts_xyz_base[:, 2] > 0.0) & (pts_xyz_base[:, 2] < self.ego_height)

        mask_body = ~(inside_x & inside_y & inside_z)  # 박스 안이면 제거 → NOT

        # 3) ground 제거: grid 기반 local min-z 사용
        cell_size = self.ground_cell_size
        gx = np.floor(pts_xyz_base[:, 0] / cell_size).astype(np.int32)
        gy = np.floor(pts_xyz_base[:, 1] / cell_size).astype(np.int32)

        cells = np.stack([gx, gy], axis=1)  # (N,2)
        unique_cells, inverse_idx = np.unique(cells, axis=0, return_inverse=True)

        # 각 cell별 최소 z
        min_z = np.full(unique_cells.shape[0], np.inf, dtype=np.float32)
        np.minimum.at(min_z, inverse_idx, pts_xyz_base[:, 2])

        # 각 포인트가 속한 cell의 최소 z
        cell_min_z = min_z[inverse_idx]

        # 해당 셀의 최소 z + threshold 까지를 ground로 간주
        ground_thresh = self.ground_height_thresh
        is_ground = pts_xyz_base[:, 2] <= (cell_min_z + ground_thresh)

        # ground 제거 mask
        mask_ground = ~is_ground

        # 최종 마스크
        final_mask = mask_range & mask_body & mask_ground

        filtered_pts_sensor = pts_xyz_sensor[final_mask]
        filtered_intensities = intensities[final_mask]

        if filtered_pts_sensor.shape[0] == 0:
            self.get_logger().warn('All points filtered out, skip publish.')
            return

        # 다시 (x, y, z, intensity) 튜플로 묶기 (센서 좌표계 그대로 사용)
        filtered_points = [
            (float(p[0]), float(p[1]), float(p[2]), float(i))
            for p, i in zip(filtered_pts_sensor, filtered_intensities)
        ]

        # 새 PointCloud2 생성
        header = msg.header  # frame_id / stamp 그대로 사용
        fields = [
            PointField(name='x', offset=0,  datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4,  datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8,  datatype=PointField.FLOAT32, count=1),
            PointField(name='intensity', offset=12, datatype=PointField.FLOAT32, count=1),
        ]

        cloud_filtered = pc2.create_cloud(header, fields, filtered_points)
        self.pub.publish(cloud_filtered)


def main(args=None):
    rclpy.init(args=args)
    node = CloudFilterNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
