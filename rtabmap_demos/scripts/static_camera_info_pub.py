#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
import argparse

class StaticCameraInfoPublisher(Node):
    def __init__(self, image_topic, out_topic, w, h, fx, fy, cx, cy, frame_id, baseline=None, is_right=False):
        super().__init__('static_camera_info_pub_' + out_topic.replace('/', '_'))
        self.w = int(w); self.h = int(h)
        self.fx = float(fx); self.fy = float(fy)
        self.cx = float(cx); self.cy = float(cy)
        self.frame_id = frame_id
        self.is_right = bool(is_right)
        self.baseline = None if baseline is None else float(baseline)

        # Subscribe to image just to copy the header (stamp/frame)
        self.sub = self.create_subscription(Image, image_topic, self.cb, 10)
        self.pub = self.create_publisher(CameraInfo, out_topic, 10)

        # Intrinsics
        self.K = [self.fx, 0.0, self.cx,
                  0.0, self.fy, self.cy,
                  0.0, 0.0, 1.0]
        self.R = [1.0,0.0,0.0,
                  0.0,1.0,0.0,
                  0.0,0.0,1.0]

        # Projection matrix P
        if self.is_right:
            tx = -self.fx * (self.baseline or 0.0)
        else:
            tx = 0.0
        self.P = [self.fx, 0.0, self.cx, tx,
                  0.0, self.fy, self.cy, 0.0,
                  0.0, 0.0, 1.0, 0.0]

        self.get_logger().info(
            f'Publishing CameraInfo on {out_topic} (w={self.w}, h={self.h}, fx={self.fx}, fy={self.fy}, cx={self.cx}, cy={self.cy}, baseline={self.baseline}, right={self.is_right})'
        )

    def cb(self, img: Image):
        info = CameraInfo()
        info.header = img.header
        if self.frame_id:
            info.header.frame_id = self.frame_id
        info.width  = self.w
        info.height = self.h
        info.distortion_model = 'plumb_bob'
        info.d = [0.0, 0.0, 0.0, 0.0, 0.0]
        info.k = self.K
        info.r = self.R
        info.p = self.P
        self.pub.publish(info)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image',  required=True)
    parser.add_argument('--out',    required=True)
    parser.add_argument('--width',  required=True)
    parser.add_argument('--height', required=True)
    parser.add_argument('--fx', required=True)
    parser.add_argument('--fy', required=True)
    parser.add_argument('--cx', required=True)
    parser.add_argument('--cy', required=True)
    parser.add_argument('--frame', default='')
    parser.add_argument('--baseline', default=None)
    parser.add_argument('--right', action='store_true', help='Publish right camera info (Tx = -fx*baseline)')
    args = parser.parse_args()

    rclpy.init()
    node = StaticCameraInfoPublisher(
        image_topic=args.image, out_topic=args.out,
        w=args.width, h=args.height,
        fx=args.fx, fy=args.fy, cx=args.cx, cy=args.cy,
        frame_id=args.frame, baseline=args.baseline, is_right=args.right
    )
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
