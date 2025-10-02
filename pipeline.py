#!/usr/bin/env python3
"""
TripoSR End-to-End Pipeline
Complete automation from single image to web-ready 3D mesh with scaling
"""

import os
import sys
import subprocess
import argparse
import json
from pathlib import Path
import time
from typing import Optional, Tuple

# Import our custom modules
from scaling_system import ArUcoScalingSystem
from glb_converter import convert_obj_to_glb, optimize_glb, create_web_viewer_html

def run_command(cmd, check=True, shell=True):
    """Run a command and handle errors"""
    print(f"Running: {cmd}")
    try:
        result = subprocess.run(cmd, shell=shell, check=check, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return result
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {cmd}")
        print(f"Error output: {e.stderr}")
        if check:
            raise
        return e

class TripoSRPipeline:
    def __init__(self, 
                 triposr_dir="TripoSR",
                 output_dir="pipeline_output",
                 marker_size_mm=100,
                 bake_texture=True,
                 texture_resolution=2048):
        """
        Initialize TripoSR pipeline
        
        Args:
            triposr_dir: Path to TripoSR repository
            output_dir: Output directory for all generated files
            marker_size_mm: Size of ArUco markers in millimeters
            bake_texture: Whether to bake textures
            texture_resolution: Texture resolution for baking
        """
        self.triposr_dir = Path(triposr_dir)
        self.output_dir = Path(output_dir)
        self.marker_size_mm = marker_size_mm
        self.bake_texture = bake_texture
        self.texture_resolution = texture_resolution
        
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize scaling system
        self.scaling_system = ArUcoScalingSystem(marker_size_mm=marker_size_mm)
        
        # Pipeline results
        self.results = {
            "input_image": None,
            "mesh_obj": None,
            "mesh_glb": None,
            "mesh_glb_optimized": None,
            "scale_factor": None,
            "mesh_scaled": None,
            "processing_time": {}
        }
    
    def run_triposr(self, image_path: str) -> str:
        """
        Run TripoSR inference on input image
        
        Args:
            image_path: Path to input image
            
        Returns:
            Path to generated OBJ file
        """
        print("🎯 Running TripoSR inference...")
        start_time = time.time()
        
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"Input image not found: {image_path}")
        
        # Create TripoSR output directory
        triposr_output = self.output_dir / "triposr_output"
        triposr_output.mkdir(exist_ok=True)
        
        # Build TripoSR command
        cmd = f"python {self.triposr_dir}/run.py {image_path} --output-dir {triposr_output}"
        
        if self.bake_texture:
            cmd += f" --bake-texture --texture-resolution {self.texture_resolution}"
        
        # Run TripoSR
        run_command(cmd)
        
        # Find generated OBJ file
        obj_files = list(triposr_output.glob("*.obj"))
        if not obj_files:
            raise RuntimeError("TripoSR did not generate any OBJ files")
        
        obj_file = obj_files[0]  # Take the first OBJ file
        
        processing_time = time.time() - start_time
        self.results["processing_time"]["triposr"] = processing_time
        
        print(f"✅ TripoSR completed in {processing_time:.2f}s")
        print(f"   Generated: {obj_file}")
        
        self.results["mesh_obj"] = str(obj_file)
        return str(obj_file)
    
    def detect_scale_factor(self, image_path: str) -> Optional[float]:
        """
        Detect scale factor from ArUco markers in image
        
        Args:
            image_path: Path to input image
            
        Returns:
            Scale factor or None if no markers detected
        """
        print("📏 Detecting scale factor from ArUco markers...")
        start_time = time.time()
        
        corners, ids, scale_factor = self.scaling_system.detect_markers(image_path)
        
        processing_time = time.time() - start_time
        self.results["processing_time"]["scaling_detection"] = processing_time
        
        if scale_factor is not None:
            print(f"✅ Scale factor detected: {scale_factor:.6f}")
            self.results["scale_factor"] = scale_factor
        else:
            print("⚠️  No ArUco markers detected - mesh will not be scaled")
        
        return scale_factor
    
    def convert_to_glb(self, obj_path: str) -> str:
        """
        Convert OBJ to GLB format
        
        Args:
            obj_path: Path to OBJ file
            
        Returns:
            Path to GLB file
        """
        print("🔄 Converting OBJ to GLB...")
        start_time = time.time()
        
        glb_path = self.output_dir / f"{Path(obj_path).stem}.glb"
        convert_obj_to_glb(obj_path, glb_path)
        
        processing_time = time.time() - start_time
        self.results["processing_time"]["obj_to_glb"] = processing_time
        
        print(f"✅ GLB conversion completed in {processing_time:.2f}s")
        print(f"   Generated: {glb_path}")
        
        self.results["mesh_glb"] = str(glb_path)
        return str(glb_path)
    
    def optimize_glb(self, glb_path: str) -> str:
        """
        Optimize GLB file for web delivery
        
        Args:
            glb_path: Path to GLB file
            
        Returns:
            Path to optimized GLB file
        """
        print("⚡ Optimizing GLB for web delivery...")
        start_time = time.time()
        
        optimized_path = self.output_dir / f"{Path(glb_path).stem}_optimized.glb"
        optimize_glb(glb_path, optimized_path)
        
        processing_time = time.time() - start_time
        self.results["processing_time"]["glb_optimization"] = processing_time
        
        print(f"✅ GLB optimization completed in {processing_time:.2f}s")
        print(f"   Generated: {optimized_path}")
        
        self.results["mesh_glb_optimized"] = str(optimized_path)
        return str(optimized_path)
    
    def scale_mesh(self, mesh_path: str, scale_factor: float) -> str:
        """
        Scale mesh by detected scale factor
        
        Args:
            mesh_path: Path to mesh file
            scale_factor: Scale factor to apply
            
        Returns:
            Path to scaled mesh file
        """
        print("📐 Scaling mesh to real-world dimensions...")
        start_time = time.time()
        
        mesh_path = Path(mesh_path)
        scaled_path = self.output_dir / f"{mesh_path.stem}_scaled{mesh_path.suffix}"
        
        if mesh_path.suffix.lower() == '.glb':
            self.scaling_system.scale_glb(mesh_path, scale_factor, scaled_path)
        else:
            self.scaling_system.scale_mesh(mesh_path, scale_factor, scaled_path)
        
        processing_time = time.time() - start_time
        self.results["processing_time"]["scaling"] = processing_time
        
        print(f"✅ Mesh scaling completed in {processing_time:.2f}s")
        print(f"   Generated: {scaled_path}")
        
        self.results["mesh_scaled"] = str(scaled_path)
        return str(scaled_path)
    
    def create_web_viewer(self, glb_files: list) -> str:
        """
        Create web viewer for generated GLB files
        
        Args:
            glb_files: List of GLB file paths
            
        Returns:
            Path to HTML viewer file
        """
        print("🌐 Creating web viewer...")
        
        viewer_path = self.output_dir / "viewer.html"
        create_web_viewer_html(glb_files, viewer_path)
        
        print(f"✅ Web viewer created: {viewer_path}")
        return str(viewer_path)
    
    def save_results(self) -> str:
        """
        Save pipeline results to JSON file
        
        Returns:
            Path to results JSON file
        """
        results_path = self.output_dir / "pipeline_results.json"
        
        # Convert Path objects to strings for JSON serialization
        json_results = {}
        for key, value in self.results.items():
            if isinstance(value, dict):
                json_results[key] = value
            elif isinstance(value, Path):
                json_results[key] = str(value)
            else:
                json_results[key] = value
        
        with open(results_path, 'w') as f:
            json.dump(json_results, f, indent=2)
        
        print(f"✅ Results saved: {results_path}")
        return str(results_path)
    
    def run_full_pipeline(self, image_path: str, scale_detection: bool = True) -> dict:
        """
        Run complete pipeline from image to web-ready 3D mesh
        
        Args:
            image_path: Path to input image
            scale_detection: Whether to attempt scale detection
            
        Returns:
            Dictionary with pipeline results
        """
        print("🚀 Starting TripoSR Pipeline")
        print("=" * 50)
        
        total_start_time = time.time()
        
        try:
            # Store input image path
            self.results["input_image"] = str(image_path)
            
            # Step 1: Run TripoSR
            obj_path = self.run_triposr(image_path)
            
            # Step 2: Detect scale factor (optional)
            scale_factor = None
            if scale_detection:
                scale_factor = self.detect_scale_factor(image_path)
            
            # Step 3: Convert to GLB
            glb_path = self.convert_to_glb(obj_path)
            
            # Step 4: Optimize GLB
            optimized_glb_path = self.optimize_glb(glb_path)
            
            # Step 5: Scale mesh if scale factor detected
            final_glb_path = optimized_glb_path
            if scale_factor is not None:
                scaled_glb_path = self.scale_mesh(optimized_glb_path, scale_factor)
                final_glb_path = scaled_glb_path
            
            # Step 6: Create web viewer
            glb_files = [final_glb_path]
            if scale_factor is not None:
                glb_files.append(optimized_glb_path)  # Include unscaled version for comparison
            
            viewer_path = self.create_web_viewer(glb_files)
            
            # Step 7: Save results
            results_path = self.save_results()
            
            total_time = time.time() - total_start_time
            self.results["processing_time"]["total"] = total_time
            
            print("\n🎉 Pipeline completed successfully!")
            print("=" * 50)
            print(f"Total processing time: {total_time:.2f}s")
            print(f"Output directory: {self.output_dir}")
            print(f"Web viewer: {viewer_path}")
            
            if scale_factor is not None:
                print(f"Scale factor: {scale_factor:.6f}")
                print(f"Scaled mesh: {final_glb_path}")
            else:
                print("⚠️  No scaling applied (no ArUco markers detected)")
            
            return self.results
            
        except Exception as e:
            print(f"\n❌ Pipeline failed: {e}")
            raise

def main():
    """Main pipeline entry point"""
    parser = argparse.ArgumentParser(description="TripoSR End-to-End Pipeline")
    parser.add_argument("image", help="Input image file")
    parser.add_argument("--output-dir", default="pipeline_output", help="Output directory")
    parser.add_argument("--marker-size", type=float, default=100, help="ArUco marker size in mm")
    parser.add_argument("--no-scaling", action="store_true", help="Skip scale detection")
    parser.add_argument("--no-texture", action="store_true", help="Skip texture baking")
    parser.add_argument("--texture-resolution", type=int, default=2048, help="Texture resolution")
    parser.add_argument("--create-marker", action="store_true", help="Create ArUco marker for printing")
    
    args = parser.parse_args()
    
    # Create ArUco marker if requested
    if args.create_marker:
        scaling_system = ArUcoScalingSystem(marker_size_mm=args.marker_size)
        scaling_system.create_aruco_marker()
        print("✅ ArUco marker created. Print it and place it in your photos for accurate scaling.")
        return
    
    # Initialize pipeline
    pipeline = TripoSRPipeline(
        output_dir=args.output_dir,
        marker_size_mm=args.marker_size,
        bake_texture=not args.no_texture,
        texture_resolution=args.texture_resolution
    )
    
    # Run pipeline
    try:
        results = pipeline.run_full_pipeline(
            args.image, 
            scale_detection=not args.no_scaling
        )
        
        print("\n📊 Processing Summary:")
        for step, time_taken in results["processing_time"].items():
            print(f"  {step}: {time_taken:.2f}s")
        
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

