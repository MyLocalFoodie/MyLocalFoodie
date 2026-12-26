#!/usr/bin/env python3
"""
Development Environment Setup Script

Sets up a Flask-MongoDB-Tailwind development environment with all necessary
dependencies, configurations, and directory structure.
"""

import os
import sys
import subprocess
from pathlib import Path


def print_status(message, status="info"):
    """Print colored status messages"""
    colors = {
        "info": "\033[94m",
        "success": "\033[92m",
        "warning": "\033[93m",
        "error": "\033[91m",
        "reset": "\033[0m"
    }
    
    prefix = {
        "info": "ℹ️",
        "success": "✅",
        "warning": "⚠️",
        "error": "❌"
    }
    
    print(f"{colors[status]}{prefix[status]} {message}{colors['reset']}")


def check_python_version():
    """Check if Python version is 3.8 or higher"""
    if sys.version_info < (3, 8):
        print_status("Python 3.8 or higher is required", "error")
        return False
    print_status(f"Python {sys.version_info.major}.{sys.version_info.minor} detected", "success")
    return True


def create_directory_structure(base_path):
    """Create Flask application directory structure"""
    directories = [
        "app",
        "app/api/v1",
        "app/config",
        "app/models",
        "app/modules",
        "app/registries/blueprint",
        "app/registries/config",
        "app/registries/models",
        "app/registries/modules",
        "app/registries/routes",
        "app/registries/utils",
        "app/routes",
        "app/utils/validation",
        "app/templates",
        "app/static/css",
        "app/static/js",
        "app/static/img",
        "tests",
    ]
    
    print_status("Creating directory structure...", "info")
    
    for directory in directories:
        dir_path = Path(base_path) / directory
        dir_path.mkdir(parents=True, exist_ok=True)
        
        # Create __init__.py for Python packages
        if directory.startswith("app"):
            init_file = dir_path / "__init__.py"
            if not init_file.exists():
                init_file.touch()
    
    print_status("Directory structure created", "success")


def create_env_template(base_path):
    """Create .env.example template"""
    env_content = """# Flask Configuration
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-change-in-production
DEBUG=True

# MongoDB Configuration
MONGODB_HOST=localhost
MONGODB_PORT=27017
MONGODB_DB=your_database_name
MONGODB_USERNAME=your_username
MONGODB_PASSWORD=your_password
MONGODB_AUTH_SOURCE=admin

# Redis Configuration (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Google OAuth (optional)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:5000/auth/callback

# Server Configuration
PORT=5000
WORKERS=4

# API Keys (add as needed)
# ANTHROPIC_API_KEY=your-api-key
"""
    
    env_file = Path(base_path) / ".env.example"
    env_file.write_text(env_content)
    print_status("Created .env.example template", "success")


def create_requirements_txt(base_path):
    """Create requirements.txt with essential packages"""
    requirements = """# Flask Core
Flask==3.0.0
Werkzeug==3.0.1

# MongoDB
mongoengine==0.27.0
pymongo==4.6.1

# Environment
python-dotenv==1.0.0

# Authentication
Flask-Login==0.6.3
authlib==1.3.0

# Utilities
requests==2.31.0

# Development
pytest==7.4.3
pytest-flask==1.3.0
black==23.12.1
flake8==7.0.0

# Production Server
gunicorn==21.2.0
"""
    
    req_file = Path(base_path) / "requirements.txt"
    req_file.write_text(requirements)
    print_status("Created requirements.txt", "success")


def create_package_json(base_path):
    """Create package.json for Tailwind CSS"""
    package_json = """{
  "name": "flask-tailwind-app",
  "version": "1.0.0",
  "description": "Flask application with Tailwind CSS",
  "scripts": {
    "build:css": "tailwindcss -i ./app/static/css/input.css -o ./app/static/css/output.css --minify",
    "watch:css": "tailwindcss -i ./app/static/css/input.css -o ./app/static/css/output.css --watch"
  },
  "devDependencies": {
    "tailwindcss": "^3.4.0",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32"
  }
}
"""
    
    package_file = Path(base_path) / "package.json"
    package_file.write_text(package_json)
    print_status("Created package.json", "success")


def create_tailwind_config(base_path):
    """Create Tailwind CSS configuration"""
    tailwind_config = """/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./app/static/js/**/*.js"
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
"""
    
    config_file = Path(base_path) / "tailwind.config.js"
    config_file.write_text(tailwind_config)
    
    # Create input.css
    input_css = """@tailwind base;
@tailwind components;
@tailwind utilities;

/* Custom styles can be added here */
"""
    
    css_file = Path(base_path) / "app" / "static" / "css" / "input.css"
    css_file.write_text(input_css)
    
    print_status("Created Tailwind configuration", "success")


def create_gitignore(base_path):
    """Create .gitignore file"""
    gitignore = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Flask
instance/
.webassets-cache

# Environment
.env
.env.local

# IDEs
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Node
node_modules/
package-lock.json

# Tailwind
app/static/css/output.css

# Logs
*.log
"""
    
    gitignore_file = Path(base_path) / ".gitignore"
    gitignore_file.write_text(gitignore)
    print_status("Created .gitignore", "success")


def create_run_file(base_path):
    """Create run.py entry point"""
    run_py = """#!/usr/bin/env python3
\"\"\"
Application entry point
\"\"\"

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=app.config.get('PORT', 5000),
        debug=app.config.get('DEBUG', False)
    )
"""
    
    run_file = Path(base_path) / "run.py"
    run_file.write_text(run_py)
    run_file.chmod(0o755)
    print_status("Created run.py", "success")


def main():
    """Main setup function"""
    print("\n" + "="*60)
    print("Flask-MongoDB-Tailwind Development Environment Setup")
    print("="*60 + "\n")
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Get base path
    base_path = input("Enter project directory path (default: current directory): ").strip()
    if not base_path:
        base_path = "."
    
    base_path = Path(base_path).resolve()
    
    if not base_path.exists():
        print_status(f"Creating directory: {base_path}", "info")
        base_path.mkdir(parents=True, exist_ok=True)
    
    print(f"\nSetting up project in: {base_path}\n")
    
    # Create structure
    create_directory_structure(base_path)
    create_env_template(base_path)
    create_requirements_txt(base_path)
    create_package_json(base_path)
    create_tailwind_config(base_path)
    create_gitignore(base_path)
    create_run_file(base_path)
    
    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    
    print("\nNext steps:")
    print("1. Copy .env.example to .env and configure your settings")
    print("2. Create a virtual environment: python -m venv venv")
    print("3. Activate virtual environment:")
    print("   - Linux/Mac: source venv/bin/activate")
    print("   - Windows: venv\\Scripts\\activate")
    print("4. Install Python dependencies: pip install -r requirements.txt")
    print("5. Install Node dependencies: npm install")
    print("6. Build Tailwind CSS: npm run build:css")
    print("7. Start development server: python run.py")
    
    print("\nFor Tailwind development, run: npm run watch:css")
    print()
    
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print_status(f"Setup failed: {str(e)}", "error")
        sys.exit(1)
