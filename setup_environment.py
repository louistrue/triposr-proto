#!/usr/bin/env python3
"""
TripoSR Local Prototype Setup Script
Sets up environment for single-image to 3D mesh generation on RTX 4070 Ti
"""

import subprocess
import sys
import os
import platform
from pathlib import Path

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

def check_cuda():
    """Check CUDA availability"""
    try:
        result = run_command("nvidia-smi", check=False)
        if result.returncode == 0:
            print("NVIDIA GPU detected")
            return True
        else:
            print("NVIDIA GPU not detected")
            return False
    except:
        print("nvidia-smi not found")
        return False

def setup_venv():
    """Create and activate virtual environment"""
    venv_path = Path(".venv")
    if venv_path.exists():
        print("Virtual environment already exists")
        return
    
    print("Creating virtual environment...")
    run_command(f"{sys.executable} -m venv .venv")
    
    # Determine activation script based on OS
    if platform.system() == "Windows":
        activate_script = ".venv\\Scripts\\activate"
        pip_path = ".venv\\Scripts\\pip"
    else:
        activate_script = ".venv/bin/activate"
        pip_path = ".venv/bin/pip"
    
    print(f"Virtual environment created. Activate with: {activate_script}")
    return pip_path

def install_pytorch(pip_path):
    """Install PyTorch with CUDA support"""
    print("Installing PyTorch with CUDA support...")
    
    # PyTorch installation command for CUDA 12.1 (adjust based on your CUDA version)
    pytorch_cmd = f"{pip_path} install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121"
    
    print("Installing PyTorch...")
    run_command(pytorch_cmd)
    
    # Verify CUDA installation
    verify_cmd = f"{pip_path} run python -c \"import torch; print(f'PyTorch version: {{torch.__version__}}'); print(f'CUDA available: {{torch.cuda.is_available()}}'); print(f'CUDA version: {{torch.version.cuda}}')\""
    run_command(verify_cmd)

def install_triposr_deps(pip_path):
    """Install TripoSR dependencies"""
    print("Installing TripoSR dependencies...")
    
    # Install basic requirements
    run_command(f"{pip_path} install --upgrade pip setuptools wheel")
    
    # Install TripoSR requirements
    if Path("TripoSR/requirements.txt").exists():
        run_command(f"{pip_path} install -r TripoSR/requirements.txt")
    else:
        # Install common dependencies if requirements.txt doesn't exist yet
        deps = [
            "gradio",
            "opencv-python",
            "numpy",
            "pillow",
            "trimesh",
            "pygltflib",
            "meshio"
        ]
        for dep in deps:
            run_command(f"{pip_path} install {dep}")

def fix_torchmcubes(pip_path):
    """Fix torchmcubes CUDA compilation"""
    print("Installing torchmcubes with CUDA support...")
    
    # Uninstall existing version
    run_command(f"{pip_path} uninstall -y torchmcubes", check=False)
    
    # Install from source with CUDA support
    run_command(f"{pip_path} install git+https://github.com/tatsy/torchmcubes.git")

def main():
    print("Setting up TripoSR Local Prototype")
    print("=" * 50)
    
    # Check CUDA
    if not check_cuda():
        print("Warning: CUDA not detected. TripoSR will run on CPU (slower)")
    
    # Setup virtual environment
    pip_path = setup_venv()
    
    # Install PyTorch
    install_pytorch(pip_path)
    
    # Install TripoSR dependencies
    install_triposr_deps(pip_path)
    
    # Fix torchmcubes
    fix_torchmcubes(pip_path)
    
    print("\nEnvironment setup complete!")
    print("\nNext steps:")
    print("1. Activate virtual environment:")
    if platform.system() == "Windows":
        print("   .venv\\Scripts\\activate")
    else:
        print("   source .venv/bin/activate")
    print("2. Clone TripoSR: git clone https://github.com/VAST-AI-Research/TripoSR.git")
    print("3. Run: python setup_triposr.py")

if __name__ == "__main__":
    main()
