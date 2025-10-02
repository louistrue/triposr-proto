#!/usr/bin/env python3
"""
ArUco Marker-Based Scaling System
Detects ArUco markers in images to provide real-world scale for 3D meshes
"""

import cv2
import numpy as np
import json
from pathlib import Path
import trimesh
import pygltflib
from PIL import Image
import argparse

class ArUcoScalingSystem:
    def __init__(self, marker_size_mm=100, dictionary=cv2.aruco.DICT_6X6_250):
        """
        Initialize ArUco scaling system
        
        Args:
            marker_size_mm: Size of ArUco marker in millimeters
            dictionary: ArUco dictionary to use
        """
        self.marker_size_mm = marker_size_mm
        self.marker_size_m = marker_size_mm / 1000.0  # Convert to meters
        self.dictionary = cv2.aruco.getPredefinedDictionary(dictionary)
        self.detector = cv2.aruco.ArucoDetector(self.dictionary)
        
        # Camera calibration parameters (you may need to calibrate your camera)
        # These are example values - replace with your actual camera calibration
        self.camera_matrix = np.array([
            [800, 0, 320],
            [0, 800, 240],
            [0, 0, 1]
        ], dtype=np.float32)
        
        self.dist_coeffs = np.zeros((4, 1))  # Assuming no distortion
    
    def detect_markers(self, image_path):
        """
        Detect ArUco markers in image
        
        Args:
            image_path: Path to input image
            
        Returns:
            tuple: (corners, ids, scale_factor)
        """
        # Load image
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect markers
        corners, ids, rejected = self.detector.detectMarkers(gray)
        
        if ids is None or len(ids) == 0:
            print("❌ No ArUco markers detected in image")
            return None, None, None
        
        print(f"✅ Detected {len(ids)} ArUco marker(s)")
        
        # Estimate pose for each marker
        rvecs, tvecs, _ = cv2.aruco.estimatePoseSingleMarkers(
            corners, self.marker_size_m, self.camera_matrix, self.dist_coeffs
        )
        
        # Calculate scale factor from first marker
        if len(tvecs) > 0:
            # The marker size in the image (pixels) vs real world size
            marker_corners = corners[0][0]
            marker_width_pixels = np.linalg.norm(marker_corners[0] - marker_corners[1])
            marker_height_pixels = np.linalg.norm(marker_corners[0] - marker_corners[3])
            marker_size_pixels = (marker_width_pixels + marker_height_pixels) / 2
            
            # Scale factor: real_size / pixel_size
            scale_factor = self.marker_size_m / (marker_size_pixels / 1000.0)  # Assuming 1000 pixels per meter
            
            print(f"Marker size in pixels: {marker_size_pixels:.1f}")
            print(f"Scale factor: {scale_factor:.6f}")
            
            return corners, ids, scale_factor
        
        return corners, ids, None
    
    def create_aruco_marker(self, marker_id=0, size_pixels=200, output_path="aruco_marker.png"):
        """
        Create an ArUco marker for printing
        
        Args:
            marker_id: ID of the marker to create
            size_pixels: Size of the marker in pixels
            output_path: Path to save the marker image
        """
        marker = cv2.aruco.generateImageMarker(self.dictionary, marker_id, size_pixels)
        cv2.imwrite(output_path, marker)
        print(f"✅ ArUco marker created: {output_path}")
        print(f"   Marker ID: {marker_id}")
        print(f"   Size: {size_pixels}x{size_pixels} pixels")
        print(f"   Print at {self.marker_size_mm}mm x {self.marker_size_mm}mm for accurate scaling")
    
    def scale_mesh(self, mesh_path, scale_factor, output_path=None):
        """
        Scale a 3D mesh by the given factor
        
        Args:
            mesh_path: Path to input mesh (OBJ, PLY, etc.)
            scale_factor: Scale factor to apply
            output_path: Path for scaled mesh (optional)
        """
        if output_path is None:
            mesh_path = Path(mesh_path)
            output_path = mesh_path.parent / f"{mesh_path.stem}_scaled{mesh_path.suffix}"
        
        # Load mesh
        mesh = trimesh.load(str(mesh_path))
        
        # Apply scaling
        mesh.apply_scale(scale_factor)
        
        # Save scaled mesh
        mesh.export(str(output_path))
        
        print(f"✅ Scaled mesh saved: {output_path}")
        print(f"   Scale factor applied: {scale_factor}")
        
        return output_path
    
    def scale_glb(self, glb_path, scale_factor, output_path=None):
        """
        Scale a GLB file by the given factor
        
        Args:
            glb_path: Path to input GLB file
            scale_factor: Scale factor to apply
            output_path: Path for scaled GLB (optional)
        """
        if output_path is None:
            glb_path = Path(glb_path)
            output_path = glb_path.parent / f"{glb_path.stem}_scaled.glb"
        
        # Load GLB
        gltf = pygltflib.GLTF2().load(str(glb_path))
        
        # Apply scaling to all meshes
        for mesh in gltf.meshes:
            for primitive in mesh.primitives:
                if primitive.attributes.POSITION is not None:
                    # Get accessor for positions
                    pos_accessor = gltf.accessors[primitive.attributes.POSITION]
                    buffer_view = gltf.bufferViews[pos_accessor.bufferView]
                    buffer = gltf.buffers[buffer_view.buffer]
                    
                    # Extract position data
                    start = buffer_view.byteOffset + pos_accessor.byteOffset
                    end = start + buffer_view.byteLength
                    pos_data = buffer.data[start:end]
                    
                    # Convert to numpy array and scale
                    pos_array = np.frombuffer(pos_data, dtype=np.float32).reshape(-1, 3)
                    pos_array *= scale_factor
                    
                    # Update buffer
                    buffer.data[start:end] = pos_array.tobytes()
        
        # Save scaled GLB
        gltf.save(str(output_path))
        
        print(f"✅ Scaled GLB saved: {output_path}")
        print(f"   Scale factor applied: {scale_factor}")
        
        return output_path
    
    def manual_scale_from_measurement(self, measurement_mm, reference_length_pixels):
        """
        Calculate scale factor from manual measurement
        
        Args:
            measurement_mm: Known measurement in millimeters
            reference_length_pixels: Length of the same feature in pixels
            
        Returns:
            float: Scale factor
        """
        measurement_m = measurement_mm / 1000.0
        scale_factor = measurement_m / (reference_length_pixels / 1000.0)  # Assuming 1000 pixels per meter
        
        print(f"Manual scaling:")
        print(f"  Known measurement: {measurement_mm}mm")
        print(f"  Pixel length: {reference_length_pixels}px")
        print(f"  Scale factor: {scale_factor:.6f}")
        
        return scale_factor

def create_aruco_board():
    """Create an ArUco board for better detection"""
    # Create a 2x2 board of ArUco markers
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
    
    # Board parameters
    markers_x = 2
    markers_y = 2
    marker_length = 0.04  # 40mm
    marker_separation = 0.01  # 10mm
    
    board = cv2.aruco.GridBoard(
        (markers_x, markers_y),
        marker_length,
        marker_separation,
        dictionary
    )
    
    # Generate board image
    board_image = board.generateImage((800, 800))
    cv2.imwrite("aruco_board.png", board_image)
    
    print("✅ ArUco board created: aruco_board.png")
    print("   Print at 100mm x 100mm for accurate scaling")
    
    return board

def main():
    """Main scaling system demo"""
    parser = argparse.ArgumentParser(description="ArUco-based 3D mesh scaling")
    parser.add_argument("--image", help="Input image with ArUco markers")
    parser.add_argument("--mesh", help="3D mesh file to scale")
    parser.add_argument("--marker-size", type=float, default=100, help="ArUco marker size in mm")
    parser.add_argument("--create-marker", action="store_true", help="Create ArUco marker for printing")
    parser.add_argument("--create-board", action="store_true", help="Create ArUco board for printing")
    
    args = parser.parse_args()
    
    # Initialize scaling system
    scaling_system = ArUcoScalingSystem(marker_size_mm=args.marker_size)
    
    if args.create_marker:
        # Create ArUco marker
        scaling_system.create_aruco_marker()
    
    if args.create_board:
        # Create ArUco board
        create_aruco_board()
    
    if args.image and args.mesh:
        # Process image and scale mesh
        print("🔍 Detecting ArUco markers...")
        corners, ids, scale_factor = scaling_system.detect_markers(args.image)
        
        if scale_factor is not None:
            print("📏 Scaling mesh...")
            mesh_path = Path(args.mesh)
            
            if mesh_path.suffix.lower() == '.glb':
                scaling_system.scale_glb(args.mesh, scale_factor)
            else:
                scaling_system.scale_mesh(args.mesh, scale_factor)
        else:
            print("❌ Could not determine scale factor")
    
    elif args.image:
        # Just detect markers
        corners, ids, scale_factor = scaling_system.detect_markers(args.image)
    
    elif args.mesh:
        print("❌ Please provide both --image and --mesh for scaling")

if __name__ == "__main__":
    main()

