# TripoSR Local Prototype

A complete pipeline for generating 3D meshes from single images using TripoSR, with automatic scaling via ArUco markers and web-ready GLB export.

## Features

- ✅ **Single-image → 3D mesh** with TripoSR (optimized for RTX 4070 Ti)
- ✅ **ArUco marker-based scaling** for real-world dimensions
- ✅ **GLB/GLTF export** with compression for web delivery
- ✅ **Gradio web UI** for easy testing
- ✅ **End-to-end automation** pipeline
- ✅ **Web viewer** for 3D model inspection

## Quick Start

### 1. Environment Setup

```bash
# Run the automated setup script
python setup_environment.py

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# Clone and setup TripoSR
python setup_triposr.py
```

### 2. Create ArUco Marker (for scaling)

```bash
# Create a printable ArUco marker
python scaling_system.py --create-marker

# Or create an ArUco board (better detection)
python scaling_system.py --create-board
```

Print the generated marker at the specified size (default: 100mm x 100mm) and place it near your object when taking photos.

### 3. Run the Pipeline

```bash
# Complete pipeline: image → scaled 3D mesh
python pipeline.py your_image.jpg

# Skip scaling (if no ArUco markers)
python pipeline.py your_image.jpg --no-scaling

# Custom output directory
python pipeline.py your_image.jpg --output-dir my_results
```

### 4. View Results

Open `pipeline_output/viewer.html` in your browser to view the generated 3D models.

## Manual Steps

### TripoSR Inference Only

```bash
# Basic inference
python TripoSR/run.py your_image.jpg --output-dir output

# With texture baking (recommended)
python TripoSR/run.py your_image.jpg --output-dir output --bake-texture --texture-resolution 2048
```

### Gradio Web UI

```bash
# Launch interactive web interface
python gradio_app.py
```

Then open http://localhost:7860 in your browser.

### GLB Conversion

```bash
# Convert OBJ files to optimized GLB
python glb_converter.py
```

### Scaling with ArUco

```bash
# Detect markers and scale mesh
python scaling_system.py --image your_image.jpg --mesh output/mesh.obj

# Manual scaling from known measurement
python scaling_system.py --mesh output/mesh.obj
# (Then use manual_scale_from_measurement method)
```

## System Requirements

- **GPU**: NVIDIA RTX 4070 Ti (or similar with 8GB+ VRAM)
- **CUDA**: 11.8 or 12.x
- **Python**: 3.8+
- **RAM**: 16GB+ recommended
- **Storage**: 10GB+ free space

## Dependencies

The setup script automatically installs:

- PyTorch with CUDA support
- TripoSR and dependencies
- OpenCV for ArUco detection
- Gradio for web UI
- glTF tools for optimization
- Blender (optional, for OBJ→GLB conversion)

## Troubleshooting

### CUDA Issues

```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Reinstall PyTorch with correct CUDA version
pip uninstall torch torchvision torchaudio
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

### torchmcubes Compilation Error

```bash
# Reinstall from source
pip uninstall -y torchmcubes
pip install git+https://github.com/tatsy/torchmcubes.git
```

### Large GLB Files

```bash
# Use aggressive compression
gltfpack -i input.glb -o output.glb -cc

# Or use gltf-transform
gltf-transform optimize input.glb output.glb --meshopt --texture-compress webp
```

### No ArUco Markers Detected

1. Ensure good lighting and contrast
2. Use larger markers (increase `--marker-size`)
3. Print markers at exact specified dimensions
4. Use ArUco board instead of single marker
5. Skip scaling with `--no-scaling` flag

## File Structure

```
triposr-proto/
├── setup_environment.py      # Environment setup
├── setup_triposr.py          # TripoSR installation
├── pipeline.py               # End-to-end pipeline
├── scaling_system.py         # ArUco scaling
├── glb_converter.py          # GLB conversion
├── gradio_app.py             # Web UI
├── TripoSR/                  # TripoSR repository
├── .venv/                    # Virtual environment
├── pipeline_output/          # Generated files
│   ├── triposr_output/       # Raw TripoSR output
│   ├── *.glb                 # Generated GLB files
│   ├── viewer.html           # Web viewer
│   └── pipeline_results.json # Processing results
└── aruco_marker.png          # Printable ArUco marker
```

## Advanced Usage

### Custom Camera Calibration

Edit `scaling_system.py` and update the `camera_matrix` and `dist_coeffs` with your camera's calibration parameters.

### Multi-Image Pipeline (Future)

For higher quality results, you can extend this with COLMAP + OpenMVS:

```bash
# COLMAP reconstruction
colmap feature_extractor --database_path db.db --image_path images
colmap exhaustive_matcher --database_path db.db
colmap mapper --database_path db.db --image_path images --output_path sparse

# OpenMVS processing
InterfaceCOLMAP -i undistorted -o scene.mvs
DensifyPointCloud scene.mvs
ReconstructMesh scene_dense.mvs
```

### Batch Processing

```python
# Process multiple images
from pipeline import TripoSRPipeline

pipeline = TripoSRPipeline()
for image_path in image_files:
    results = pipeline.run_full_pipeline(image_path)
```

## Performance Notes

- **RTX 4070 Ti**: ~6GB VRAM usage for default TripoSR settings
- **Processing time**: 30-60 seconds per image (depending on complexity)
- **Output size**: 5-50MB GLB files (after optimization)
- **Memory usage**: 8-12GB RAM during processing

## License

This prototype uses TripoSR (Apache 2.0) and other open-source tools. See individual repositories for specific licenses.

## Contributing

Feel free to extend this prototype with:
- Multi-image reconstruction
- Advanced texture optimization
- Real-time processing
- Cloud deployment scripts
- Mobile app integration

