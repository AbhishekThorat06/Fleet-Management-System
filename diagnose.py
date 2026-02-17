import os
import sys

print("=" * 60)
print("DIAGNOSTICS FOR LOGISTICS MANAGEMENT PLATFORM")
print("=" * 60)

# Check current directory
print("\n1. Current Working Directory:")
print(f"   {os.getcwd()}")

# Check if templates folder exists
print("\n2. Templates Folder:")
templates_path = os.path.join(os.getcwd(), 'templates')
if os.path.exists(templates_path):
    print(f"   ✓ Found at: {templates_path}")
    print(f"   Files in templates:")
    for file in os.listdir(templates_path):
        print(f"     - {file}")
else:
    print(f"   ✗ NOT FOUND! Expected at: {templates_path}")

# Check if static folder exists
print("\n3. Static Folder:")
static_path = os.path.join(os.getcwd(), 'static')
if os.path.exists(static_path):
    print(f"   ✓ Found at: {static_path}")
    if os.path.exists(os.path.join(static_path, 'css')):
        print(f"   ✓ CSS folder found")
        if os.path.exists(os.path.join(static_path, 'css', 'style.css')):
            print(f"   ✓ style.css found")
        else:
            print(f"   ✗ style.css NOT FOUND")
else:
    print(f"   ✗ NOT FOUND! Expected at: {static_path}")

# Check if app.py exists
print("\n4. Main Application File:")
app_path = os.path.join(os.getcwd(), 'app.py')
if os.path.exists(app_path):
    print(f"   ✓ app.py found")
else:
    print(f"   ✗ app.py NOT FOUND")

# Check Python version
print("\n5. Python Version:")
print(f"   {sys.version}")

# Check Flask installation
print("\n6. Flask Installation:")
try:
    import flask
    print(f"   ✓ Flask installed (version {flask.__version__})")
except ImportError:
    print(f"   ✗ Flask NOT installed!")

# Check Werkzeug installation
print("\n7. Werkzeug Installation:")
try:
    import werkzeug
    print(f"   ✓ Werkzeug installed (version {werkzeug.__version__})")
except ImportError:
    print(f"   ✗ Werkzeug NOT installed!")

# Check if database exists
print("\n8. Database File:")
db_path = os.path.join(os.getcwd(), 'logistics.db')
if os.path.exists(db_path):
    print(f"   ✓ logistics.db found")
else:
    print(f"   ⚠ logistics.db not found (will be created on first run)")

print("\n" + "=" * 60)
print("DIAGNOSIS COMPLETE")
print("=" * 60)
