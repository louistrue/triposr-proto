#!/usr/bin/env python3
"""
Batch Processing Script for TripoSR Pipeline
Process multiple images in sequence with progress tracking
"""

import argparse
import json
import time
from pathlib import Path
from pipeline import TripoSRPipeline
import concurrent.futures
from typing import List, Dict

class BatchProcessor:
    def __init__(self, 
                 output_base_dir="batch_output",
                 marker_size_mm=100,
                 max_workers=1,
                 bake_texture=True,
                 texture_resolution=2048):
        """
        Initialize batch processor
        
        Args:
            output_base_dir: Base directory for all outputs
            marker_size_mm: ArUco marker size in mm
            max_workers: Maximum parallel workers (1 for GPU memory)
            bake_texture: Whether to bake textures
            texture_resolution: Texture resolution
        """
        self.output_base_dir = Path(output_base_dir)
        self.marker_size_mm = marker_size_mm
        self.max_workers = max_workers
        self.bake_texture = bake_texture
        self.texture_resolution = texture_resolution
        
        # Create base output directory
        self.output_base_dir.mkdir(exist_ok=True)
        
        # Batch results
        self.batch_results = {
            "start_time": None,
            "end_time": None,
            "total_images": 0,
            "successful": 0,
            "failed": 0,
            "results": []
        }
    
    def process_single_image(self, image_path: str, output_dir: str) -> Dict:
        """
        Process a single image
        
        Args:
            image_path: Path to input image
            output_dir: Output directory for this image
            
        Returns:
            Dictionary with processing results
        """
        image_path = Path(image_path)
        output_dir = Path(output_dir)
        
        print(f"\n🔄 Processing: {image_path.name}")
        print("-" * 40)
        
        try:
            # Initialize pipeline for this image
            pipeline = TripoSRPipeline(
                output_dir=output_dir,
                marker_size_mm=self.marker_size_mm,
                bake_texture=self.bake_texture,
                texture_resolution=self.texture_resolution
            )
            
            # Run pipeline
            results = pipeline.run_full_pipeline(str(image_path))
            
            print(f"✅ Completed: {image_path.name}")
            return {
                "image": str(image_path),
                "status": "success",
                "results": results,
                "error": None
            }
            
        except Exception as e:
            print(f"❌ Failed: {image_path.name} - {e}")
            return {
                "image": str(image_path),
                "status": "failed",
                "results": None,
                "error": str(e)
            }
    
    def process_batch(self, image_paths: List[str], scale_detection: bool = True) -> Dict:
        """
        Process batch of images
        
        Args:
            image_paths: List of image file paths
            scale_detection: Whether to attempt scale detection
            
        Returns:
            Batch processing results
        """
        print(f"🚀 Starting batch processing of {len(image_paths)} images")
        print("=" * 60)
        
        self.batch_results["start_time"] = time.time()
        self.batch_results["total_images"] = len(image_paths)
        
        # Process images
        if self.max_workers == 1:
            # Sequential processing (recommended for GPU)
            for i, image_path in enumerate(image_paths, 1):
                print(f"\n📸 Image {i}/{len(image_paths)}")
                
                # Create output directory for this image
                image_name = Path(image_path).stem
                output_dir = self.output_base_dir / image_name
                
                result = self.process_single_image(image_path, output_dir)
                self.batch_results["results"].append(result)
                
                if result["status"] == "success":
                    self.batch_results["successful"] += 1
                else:
                    self.batch_results["failed"] += 1
        else:
            # Parallel processing (use with caution for GPU)
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                
                for i, image_path in enumerate(image_paths):
                    image_name = Path(image_path).stem
                    output_dir = self.output_base_dir / image_name
                    
                    future = executor.submit(self.process_single_image, image_path, output_dir)
                    futures.append(future)
                
                # Collect results
                for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
                    print(f"\n📸 Completed {i}/{len(image_paths)}")
                    result = future.result()
                    self.batch_results["results"].append(result)
                    
                    if result["status"] == "success":
                        self.batch_results["successful"] += 1
                    else:
                        self.batch_results["failed"] += 1
        
        self.batch_results["end_time"] = time.time()
        
        # Print summary
        self.print_summary()
        
        # Save batch results
        self.save_batch_results()
        
        return self.batch_results
    
    def print_summary(self):
        """Print batch processing summary"""
        total_time = self.batch_results["end_time"] - self.batch_results["start_time"]
        avg_time = total_time / self.batch_results["total_images"] if self.batch_results["total_images"] > 0 else 0
        
        print("\n" + "=" * 60)
        print("📊 BATCH PROCESSING SUMMARY")
        print("=" * 60)
        print(f"Total images: {self.batch_results['total_images']}")
        print(f"Successful: {self.batch_results['successful']}")
        print(f"Failed: {self.batch_results['failed']}")
        print(f"Success rate: {(self.batch_results['successful'] / self.batch_results['total_images'] * 100):.1f}%")
        print(f"Total time: {total_time:.2f}s")
        print(f"Average time per image: {avg_time:.2f}s")
        print(f"Output directory: {self.output_base_dir}")
        
        # List failed images
        failed_images = [r["image"] for r in self.batch_results["results"] if r["status"] == "failed"]
        if failed_images:
            print(f"\n❌ Failed images:")
            for img in failed_images:
                print(f"  - {Path(img).name}")
    
    def save_batch_results(self):
        """Save batch results to JSON"""
        results_path = self.output_base_dir / "batch_results.json"
        
        # Convert Path objects to strings
        json_results = {}
        for key, value in self.batch_results.items():
            if key == "results":
                json_results[key] = []
                for result in value:
                    json_result = {}
                    for k, v in result.items():
                        if isinstance(v, Path):
                            json_result[k] = str(v)
                        else:
                            json_result[k] = v
                    json_results[key].append(json_result)
            else:
                json_results[key] = value
        
        with open(results_path, 'w') as f:
            json.dump(json_results, f, indent=2)
        
        print(f"\n💾 Batch results saved: {results_path}")
    
    def create_batch_viewer(self):
        """Create web viewer for all generated GLB files"""
        print("🌐 Creating batch viewer...")
        
        # Find all GLB files
        glb_files = []
        for result in self.batch_results["results"]:
            if result["status"] == "success" and result["results"]:
                # Get the final GLB file (scaled if available, otherwise optimized)
                if result["results"].get("mesh_scaled"):
                    glb_files.append(result["results"]["mesh_scaled"])
                elif result["results"].get("mesh_glb_optimized"):
                    glb_files.append(result["results"]["mesh_glb_optimized"])
        
        if glb_files:
            from glb_converter import create_web_viewer_html
            viewer_path = self.output_base_dir / "batch_viewer.html"
            create_web_viewer_html(glb_files, viewer_path)
            print(f"✅ Batch viewer created: {viewer_path}")
        else:
            print("❌ No GLB files found for viewer")

def find_images(directory: str, extensions: List[str] = None) -> List[str]:
    """
    Find all image files in directory
    
    Args:
        directory: Directory to search
        extensions: List of file extensions to include
        
    Returns:
        List of image file paths
    """
    if extensions is None:
        extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
    
    directory = Path(directory)
    image_files = []
    
    for ext in extensions:
        image_files.extend(directory.glob(f"*{ext}"))
        image_files.extend(directory.glob(f"*{ext.upper()}"))
    
    return sorted([str(f) for f in image_files])

def main():
    """Main batch processing entry point"""
    parser = argparse.ArgumentParser(description="Batch process images with TripoSR")
    parser.add_argument("input", help="Input directory or file")
    parser.add_argument("--output-dir", default="batch_output", help="Output directory")
    parser.add_argument("--marker-size", type=float, default=100, help="ArUco marker size in mm")
    parser.add_argument("--max-workers", type=int, default=1, help="Maximum parallel workers")
    parser.add_argument("--no-scaling", action="store_true", help="Skip scale detection")
    parser.add_argument("--no-texture", action="store_true", help="Skip texture baking")
    parser.add_argument("--texture-resolution", type=int, default=2048, help="Texture resolution")
    parser.add_argument("--create-viewer", action="store_true", help="Create batch viewer")
    
    args = parser.parse_args()
    
    # Find images
    input_path = Path(args.input)
    if input_path.is_file():
        image_files = [str(input_path)]
    elif input_path.is_dir():
        image_files = find_images(input_path)
    else:
        print(f"❌ Input not found: {input_path}")
        return
    
    if not image_files:
        print(f"❌ No images found in: {input_path}")
        return
    
    print(f"📁 Found {len(image_files)} images to process")
    
    # Initialize batch processor
    processor = BatchProcessor(
        output_base_dir=args.output_dir,
        marker_size_mm=args.marker_size,
        max_workers=args.max_workers,
        bake_texture=not args.no_texture,
        texture_resolution=args.texture_resolution
    )
    
    # Process batch
    try:
        results = processor.process_batch(image_files, scale_detection=not args.no_scaling)
        
        # Create batch viewer if requested
        if args.create_viewer:
            processor.create_batch_viewer()
        
    except KeyboardInterrupt:
        print("\n⚠️  Batch processing interrupted by user")
    except Exception as e:
        print(f"\n❌ Batch processing failed: {e}")

if __name__ == "__main__":
    main()

