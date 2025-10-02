#!/usr/bin/env python3
"""
TripoSR Repository Setup and Test Script
Clones TripoSR and runs initial tests
"""

import subprocess
import sys
import os
from pathlib import Path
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

def clone_triposr():
    """Clone TripoSR repository"""
    if Path("TripoSR").exists():
        print("TripoSR already cloned")
        return
    
    print("Cloning TripoSR repository...")
    run_command("git clone https://github.com/VAST-AI-Research/TripoSR.git")

def download_example_images():
    """Download example images for testing"""
    example_dir = Path("TripoSR/examples")
    if not example_dir.exists():
        example_dir.mkdir(parents=True)
    
    # Create a simple test image if examples don't exist
    test_image = example_dir / "test_chair.png"
    if not test_image.exists():
        print("Creating test image...")
        # We'll create a simple colored rectangle as a test image
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (512, 512), color='white')
        draw = ImageDraw.Draw(img)
        # Draw a simple chair-like shape
        draw.rectangle([100, 200, 400, 400], fill='brown', outline='black')
        draw.rectangle([100, 100, 150, 200], fill='brown', outline='black')  # back
        draw.rectangle([350, 100, 400, 200], fill='brown', outline='black')  # back
        img.save(test_image)
        print(f"Created test image: {test_image}")

def test_triposr():
    """Test TripoSR with example image"""
    print("Testing TripoSR inference...")
    
    # Create output directory
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # Run TripoSR
    cmd = "python TripoSR/run.py TripoSR/examples/test_chair.png --output-dir output --bake-texture --texture-resolution 2048"
    run_command(cmd)
    
    # Check if output was created
    obj_files = list(output_dir.glob("*.obj"))
    if obj_files:
        print(f"TripoSR test successful! Generated: {obj_files[0]}")
    else:
        print("TripoSR test failed - no output files found")

def setup_gradio_ui():
    """Set up Gradio UI"""
    print("Setting up Gradio UI...")
    
    # Create a simple Gradio app
    gradio_app = """
import gradio as gr
import os
from pathlib import Path
import subprocess

def process_image(image, bake_texture, texture_resolution):
    if image is None:
        return None, "Please upload an image"
    
    # Save uploaded image
    input_path = "temp_input.png"
    image.save(input_path)
    
    # Create output directory
    output_dir = "gradio_output"
    os.makedirs(output_dir, exist_ok=True)
    
    # Run TripoSR
    cmd = f"python TripoSR/run.py {input_path} --output-dir {output_dir}"
    if bake_texture:
        cmd += f" --bake-texture --texture-resolution {texture_resolution}"
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            # Find generated files
            obj_files = list(Path(output_dir).glob("*.obj"))
            if obj_files:
                return str(obj_files[0]), "✅ Mesh generated successfully!"
            else:
                return None, "❌ No output files found"
        else:
            return None, f"❌ Error: {result.stderr}"
    except Exception as e:
        return None, f"❌ Error: {str(e)}"

# Create Gradio interface
with gr.Blocks(title="TripoSR 3D Generator") as demo:
    gr.Markdown("# TripoSR: Single Image to 3D Mesh")
    
    with gr.Row():
        with gr.Column():
            input_image = gr.Image(label="Upload Image", type="pil")
            bake_texture = gr.Checkbox(label="Bake Texture", value=True)
            texture_resolution = gr.Slider(512, 4096, 2048, step=512, label="Texture Resolution")
            generate_btn = gr.Button("Generate 3D Mesh", variant="primary")
        
        with gr.Column():
            output_file = gr.File(label="Generated OBJ File")
            status = gr.Textbox(label="Status", interactive=False)
    
    generate_btn.click(
        process_image,
        inputs=[input_image, bake_texture, texture_resolution],
        outputs=[output_file, status]
    )

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
"""
    
    with open("gradio_app.py", "w") as f:
        f.write(gradio_app)
    
    print("Gradio UI created: gradio_app.py")
    print("Run with: python gradio_app.py")

def main():
    print("Setting up TripoSR")
    print("=" * 30)
    
    # Clone repository
    clone_triposr()
    
    # Download example images
    download_example_images()
    
    # Test TripoSR
    test_triposr()
    
    # Setup Gradio UI
    setup_gradio_ui()
    
    print("\nTripoSR setup complete!")
    print("\nAvailable commands:")
    print("1. Test inference: python TripoSR/run.py TripoSR/examples/test_chair.png --output-dir output")
    print("2. Launch Gradio UI: python gradio_app.py")
    print("3. Run full pipeline: python pipeline.py")

if __name__ == "__main__":
    main()
