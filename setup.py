#!/usr/bin/env python3
"""
Setup script for generation-pipeline
Creates virtual environments and installs dependencies for OpenLRM and TripoSR
"""

import os
import sys
import subprocess
import argparse
import shutil
from pathlib import Path


class Setup:
    def __init__(self, verbose=False):
        self.root_dir = Path(__file__).parent
        self.verbose = verbose
        
    def print_step(self, msg: str):
        print(f"\n[*] {msg}")
        print("=" * 60)
        
    def print_ok(self, msg: str):
        print(f"  [+] {msg}")
        
    def print_warn(self, msg: str):
        print(f"  [!] {msg}")
        
    def print_error(self, msg: str):
        print(f"  [X] {msg}")
        sys.exit(1)
        
    def run_command(self, cmd: list, cwd=None, check=True):
        """Run command and return success status"""
        if self.verbose:
            print(f"  $ {' '.join(cmd)}")
            
        try:
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=not self.verbose,
                text=True,
                check=check
            )
            return result.returncode == 0
        except Exception as e:
            if check:
                self.print_error(f"Command failed: {e}")
            return False
            
    def create_directories(self):
        """Create data and output directories"""
        self.print_step("Creating directories")
        
        dirs = [
            self.root_dir / "data" / "castle_images",
            self.root_dir / "outputs",
        ]
        
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
            self.print_ok(f"{dir_path.relative_to(self.root_dir)}/")
            
    def setup_project(self, project_name: str, project_path: str, venv_name: str):
        """Setup a single project"""
        self.print_step(f"Setting up {project_name}")
        
        project_dir = self.root_dir / project_path
        venv_dir = project_dir / venv_name
        
        if not project_dir.exists():
            self.print_error(f"Project directory not found: {project_dir}")
            
        # Get python executable in venv
        if sys.platform == "win32":
            python_exe = venv_dir / "Scripts" / "python.exe"
        else:
            python_exe = venv_dir / "bin" / "python"
        
        # Check if venv already exists and has torch installed
        venv_ready = False
        if venv_dir.exists() and python_exe.exists():
            result = subprocess.run(
                [str(python_exe), "-c", "import torch"],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                self.print_ok(f"Virtual environment already set up and ready")
                return
        
        # 1. Create venv if needed
        if not venv_dir.exists():
            print(f"  1. Creating virtual environment...")
            if not self.run_command([sys.executable, "-m", "venv", str(venv_dir)]):
                self.print_error(f"Failed to create venv")
            self.print_ok("Virtual environment created")
        else:
            print(f"  1. Using existing virtual environment")
            
        if not python_exe.exists():
            self.print_error(f"Python executable not found: {python_exe}")
            
        # 2. Upgrade pip
        print(f"  2. Upgrading pip and setuptools...")
        if not self.run_command([str(python_exe), "-m", "pip", "install", "--upgrade", "pip", "setuptools"]):
            self.print_error("Failed to upgrade pip")
        self.print_ok("pip and setuptools upgraded")
        
        # 3. Install requirements
        print(f"  3. Installing requirements...")
        req_file = project_dir / "requirements.txt"
        
        if not req_file.exists():
            self.print_error(f"requirements.txt not found: {req_file}")
        
        # Read requirements and find torch
        with open(req_file, 'r') as f:
            reqs = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        torch_req = None
        other_reqs = []
        for req in reqs:
            if req.startswith('torch'):
                torch_req = req
            else:
                other_reqs.append(req)
        
        # Install torch first if found
        if torch_req:
            print(f"    - Installing PyTorch...")
            if not self.run_command([str(python_exe), "-m", "pip", "install", torch_req]):
                self.print_warn(f"PyTorch installation had issues")
        
        # Install remaining requirements
        if other_reqs:
            print(f"    - Installing other packages...")
            if not self.run_command([str(python_exe), "-m", "pip", "install"] + other_reqs):
                self.print_warn(f"Some requirements may have failed to install. Check output above.")
            
        self.print_ok(f"{project_name} setup complete")
        
    def setup_all(self, openlrm=True, triposr=True):
        """Setup all projects"""
        print("\n" + "=" * 60)
        print("[*] Generation Pipeline Setup")
        print("=" * 60)
        
        # Check Python version
        print(f"\n[*] Checking Python installation...")
        print(f"  Python {sys.version}")
        
        # Create directories
        self.create_directories()
        
        # Setup projects
        if openlrm:
            self.setup_project(
                "OpenLRM",
                "subprojects/openlrm",
                ".venv-openlrm"
            )
            
        if triposr:
            self.setup_project(
                "TripoSR",
                "subprojects/triposr",
                ".venv-triposr"
            )
            
        # Summary
        print("\n" + "=" * 60)
        print("[OK] Setup complete!")
        print("=" * 60)
        print("\n[*] Next steps:")
        print("  1. Copy castle images to data/castle_images/")
        print("  2. cp config.example.yaml config.yaml")
        print("  3. python run_pipeline.py --config config.yaml")
        print("\n[*] For more info, see README.md")


def main():
    parser = argparse.ArgumentParser(
        description="Setup generation-pipeline with OpenLRM and TripoSR",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python setup.py                    # Setup both projects
  python setup.py --openlrm-only     # Only OpenLRM
  python setup.py --triposr-only     # Only TripoSR
  python setup.py --verbose          # Verbose output
        """
    )
    
    parser.add_argument(
        "--openlrm-only",
        action="store_true",
        help="Only setup OpenLRM"
    )
    
    parser.add_argument(
        "--triposr-only",
        action="store_true",
        help="Only setup TripoSR"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output"
    )
    
    args = parser.parse_args()
    
    # Determine what to setup
    openlrm = not args.triposr_only
    triposr = not args.openlrm_only
    
    setup = Setup(verbose=args.verbose)
    setup.setup_all(openlrm=openlrm, triposr=triposr)


if __name__ == "__main__":
    main()
