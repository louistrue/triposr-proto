#!/usr/bin/env python3
"""
GLB/GLTF Conversion and Compression Pipeline
Converts OBJ files from TripoSR to web-ready GLB format with compression
"""

import os
import subprocess
import sys
from pathlib import Path
import json
import tempfile
import shutil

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

def check_dependencies():
    """Check if required tools are installed"""
    tools = {
        'blender': 'Blender (for OBJ to GLTF conversion)',
        'node': 'Node.js (for gltf-transform)',
        'npm': 'npm (for installing gltf-transform)'
    }
    
    missing = []
    for tool, description in tools.items():
        try:
            run_command(f"{tool} --version", check=False)
            print(f"✅ {description} found")
        except:
            print(f"❌ {description} not found")
            missing.append(tool)
    
    return missing

def install_gltf_transform():
    """Install gltf-transform CLI tool"""
    print("Installing gltf-transform...")
    try:
        run_command("npm install -g @gltf-transform/cli", check=False)
        print("✅ gltf-transform installed")
        return True
    except:
        print("❌ Failed to install gltf-transform")
        return False

def create_blender_export_script():
    """Create Blender script for OBJ to GLTF conversion"""
    script_content = '''
import bpy
import sys
import os

# Get command line arguments
argv = sys.argv
argv = argv[argv.index("--") + 1:]  # get all args after "--"

if len(argv) < 2:
    print("Usage: blender -b -P export_gltf.py -- input.obj output.gltf")
    sys.exit(1)

input_obj = argv[0]
output_gltf = argv[1]

# Clear existing mesh
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import OBJ
bpy.ops.import_scene.obj(filepath=input_obj)

# Select all objects
bpy.ops.object.select_all(action='SELECT')

# Export as GLTF
bpy.ops.export_scene.gltf(
    filepath=output_gltf,
    export_format='GLB',
    use_selection=True,
    export_materials='EXPORT',
    export_colors=True,
    export_cameras=False,
    export_lights=False,
    export_yup=True,
    export_apply=True
)

print(f"Exported {input_obj} to {output_gltf}")
'''
    
    with open("export_gltf.py", "w") as f:
        f.write(script_content)
    
    return "export_gltf.py"

def convert_obj_to_glb(obj_path, output_path, use_blender=True):
    """Convert OBJ file to GLB format"""
    obj_path = Path(obj_path)
    output_path = Path(output_path)
    
    if not obj_path.exists():
        raise FileNotFoundError(f"OBJ file not found: {obj_path}")
    
    print(f"Converting {obj_path} to {output_path}")
    
    if use_blender:
        # Use Blender for conversion
        export_script = create_blender_export_script()
        cmd = f"blender -b -P {export_script} -- {obj_path} {output_path}"
        run_command(cmd)
    else:
        # Alternative: Use trimesh (Python library)
        try:
            import trimesh
            import pygltflib
            
            # Load OBJ with trimesh
            mesh = trimesh.load(str(obj_path))
            
            # Convert to GLB
            gltf = trimesh.exchange.gltf.export_gltf(mesh)
            
            # Save as GLB
            with open(output_path, 'wb') as f:
                f.write(gltf)
                
        except ImportError:
            print("❌ trimesh not available. Install with: pip install trimesh pygltflib")
            raise
    
    if output_path.exists():
        print(f"✅ Converted to GLB: {output_path}")
        return output_path
    else:
        raise RuntimeError("GLB conversion failed")

def optimize_glb(input_glb, output_glb, aggressive=False):
    """Optimize GLB file for web delivery"""
    input_glb = Path(input_glb)
    output_glb = Path(output_glb)
    
    if not input_glb.exists():
        raise FileNotFoundError(f"Input GLB not found: {input_glb}")
    
    print(f"Optimizing {input_glb} -> {output_glb}")
    
    if aggressive:
        # Use gltfpack for aggressive compression
        try:
            cmd = f"gltfpack -i {input_glb} -o {output_glb} -cc"
            run_command(cmd)
        except:
            print("⚠️  gltfpack not available, using gltf-transform instead")
            aggressive = False
    
    if not aggressive:
        # Use gltf-transform for optimization
        try:
            cmd = f"gltf-transform optimize {input_glb} {output_glb} --meshopt --texture-compress webp"
            run_command(cmd)
        except:
            print("⚠️  gltf-transform not available, copying original file")
            shutil.copy2(input_glb, output_glb)
    
    if output_glb.exists():
        # Compare file sizes
        original_size = input_glb.stat().st_size
        optimized_size = output_glb.stat().st_size
        compression_ratio = (1 - optimized_size / original_size) * 100
        
        print(f"✅ Optimized GLB created: {output_glb}")
        print(f"   Original size: {original_size / 1024 / 1024:.2f} MB")
        print(f"   Optimized size: {optimized_size / 1024 / 1024:.2f} MB")
        print(f"   Compression: {compression_ratio:.1f}%")
        
        return output_glb
    else:
        raise RuntimeError("GLB optimization failed")

def batch_convert_objs_to_glb(input_dir, output_dir, optimize=True):
    """Convert all OBJ files in directory to optimized GLB"""
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    obj_files = list(input_dir.glob("*.obj"))
    if not obj_files:
        print(f"No OBJ files found in {input_dir}")
        return []
    
    converted_files = []
    
    for obj_file in obj_files:
        try:
            # Convert to GLB
            glb_name = obj_file.stem + ".glb"
            temp_glb = output_dir / f"temp_{glb_name}"
            final_glb = output_dir / glb_name
            
            convert_obj_to_glb(obj_file, temp_glb)
            
            if optimize:
                optimize_glb(temp_glb, final_glb)
                temp_glb.unlink()  # Remove temp file
            else:
                temp_glb.rename(final_glb)
            
            converted_files.append(final_glb)
            
        except Exception as e:
            print(f"❌ Failed to convert {obj_file}: {e}")
    
    return converted_files

def create_web_viewer_html(glb_files, output_path="viewer.html"):
    """Create a simple web viewer for GLB files"""
    html_content = f'''
<!DOCTYPE html>
<html>
<head>
    <title>TripoSR 3D Viewer</title>
    <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/examples/js/loaders/GLTFLoader.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/examples/js/controls/OrbitControls.js"></script>
    <style>
        body {{ margin: 0; padding: 20px; font-family: Arial, sans-serif; }}
        #container {{ width: 100%; height: 80vh; border: 1px solid #ccc; }}
        .controls {{ margin-bottom: 10px; }}
        select {{ padding: 5px; margin-right: 10px; }}
    </style>
</head>
<body>
    <h1>TripoSR 3D Mesh Viewer</h1>
    <div class="controls">
        <select id="modelSelect">
            <option value="">Select a model...</option>
            {chr(10).join([f'            <option value="{glb}">{Path(glb).name}</option>' for glb in glb_files])}
        </select>
        <button onclick="loadModel()">Load Model</button>
    </div>
    <div id="container"></div>
    
    <script>
        let scene, camera, renderer, controls;
        let currentModel = null;
        
        function init() {{
            // Scene setup
            scene = new THREE.Scene();
            scene.background = new THREE.Color(0xf0f0f0);
            
            // Camera
            camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
            camera.position.set(0, 0, 5);
            
            // Renderer
            renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(document.getElementById('container').clientWidth, document.getElementById('container').clientHeight);
            document.getElementById('container').appendChild(renderer.domElement);
            
            // Controls
            controls = new THREE.OrbitControls(camera, renderer.domElement);
            controls.enableDamping = true;
            
            // Lighting
            const ambientLight = new THREE.AmbientLight(0x404040, 0.6);
            scene.add(ambientLight);
            
            const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
            directionalLight.position.set(1, 1, 1);
            scene.add(directionalLight);
            
            // Grid
            const gridHelper = new THREE.GridHelper(10, 10);
            scene.add(gridHelper);
            
            // Render loop
            animate();
        }}
        
        function loadModel() {{
            const select = document.getElementById('modelSelect');
            const modelPath = select.value;
            
            if (!modelPath) return;
            
            // Remove existing model
            if (currentModel) {{
                scene.remove(currentModel);
            }}
            
            // Load new model
            const loader = new THREE.GLTFLoader();
            loader.load(modelPath, (gltf) => {{
                currentModel = gltf.scene;
                scene.add(currentModel);
                
                // Center and scale model
                const box = new THREE.Box3().setFromObject(currentModel);
                const center = box.getCenter(new THREE.Vector3());
                const size = box.getSize(new THREE.Vector3());
                const maxDim = Math.max(size.x, size.y, size.z);
                const scale = 2 / maxDim;
                
                currentModel.scale.setScalar(scale);
                currentModel.position.sub(center.multiplyScalar(scale));
                
                console.log('Model loaded:', modelPath);
            }}, undefined, (error) => {{
                console.error('Error loading model:', error);
                alert('Error loading model: ' + error);
            }});
        }}
        
        function animate() {{
            requestAnimationFrame(animate);
            controls.update();
            renderer.render(scene, camera);
        }}
        
        // Handle window resize
        window.addEventListener('resize', () => {{
            const container = document.getElementById('container');
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        }});
        
        // Initialize
        init();
    </script>
</body>
</html>
'''
    
    with open(output_path, "w") as f:
        f.write(html_content)
    
    print(f"✅ Web viewer created: {output_path}")

def main():
    """Main conversion pipeline"""
    print("🔄 GLB Conversion Pipeline")
    print("=" * 30)
    
    # Check dependencies
    missing = check_dependencies()
    if 'node' in missing or 'npm' in missing:
        print("⚠️  Node.js/npm not found. Some optimization features will be disabled.")
    
    # Install gltf-transform if possible
    if 'node' not in missing and 'npm' not in missing:
        install_gltf_transform()
    
    # Convert OBJ files to GLB
    input_dir = Path("output")  # TripoSR output directory
    output_dir = Path("glb_output")
    
    if not input_dir.exists():
        print(f"❌ Input directory not found: {input_dir}")
        print("Run TripoSR first to generate OBJ files")
        return
    
    print(f"Converting OBJ files from {input_dir} to GLB...")
    converted_files = batch_convert_objs_to_glb(input_dir, output_dir, optimize=True)
    
    if converted_files:
        print(f"\n✅ Converted {len(converted_files)} files to GLB")
        
        # Create web viewer
        create_web_viewer_html(converted_files, output_dir / "viewer.html")
        
        print(f"\n📁 Output directory: {output_dir}")
        print("🌐 Open viewer.html in your browser to view the 3D models")
    else:
        print("❌ No files were converted")

if __name__ == "__main__":
    main()

