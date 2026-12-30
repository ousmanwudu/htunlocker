#!/usr/bin/env python3
import os

root = '/home/osman/Pictures/gsm-platform/ht-unlocker'

# Check old desktop/ui/ dir
ui_path = os.path.join(root, 'desktop', 'ui')
if os.path.isdir(ui_path):
    print('=== desktop/ui/ files ===')
    for f in sorted(os.listdir(ui_path)):
        fp = os.path.join(ui_path, f)
        print(f'  {f} ({os.path.getsize(fp)} bytes)')
else:
    print('=== desktop/ui/ does not exist ===')

# Check desktop/src/flash_desktop/ui/ 
print()
print('=== desktop/src/flash_desktop/ui/ ===')
ui2_path = os.path.join(root, 'desktop', 'src', 'flash_desktop', 'ui')
if os.path.isdir(ui2_path):
    for dp, dn, filenames in os.walk(ui2_path):
        for f in filenames:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, ui2_path)
            print(f'  {rel} ({os.path.getsize(fp)} bytes)')

# Check web-frontend componentes vs components
print()
print('=== web-frontend/src/componentes/ ===')
comp_path = os.path.join(root, 'web-frontend', 'src', 'componentes')
if os.path.isdir(comp_path):
    for f in sorted(os.listdir(comp_path)):
        print(f'  {f}')
else:
    print('  Does not exist')

print()
print('=== web-frontend/src/components/ ===')
comp2_path = os.path.join(root, 'web-frontend', 'src', 'components')
if os.path.isdir(comp2_path):
    for f in sorted(os.listdir(comp2_path)):
        print(f'  {f}')
else:
    print('  Does not exist')

# Check web-backend routes
print()
print('=== web-backend/routes/ ===')
routes_path = os.path.join(root, 'web-backend', 'routes')
if os.path.isdir(routes_path):
    for f in sorted(os.listdir(routes_path)):
        print(f'  {f}')

# Check web-backend src/ structure
print()
print('=== web-backend/src/ structure ===')
src_path = os.path.join(root, 'web-backend', 'src')
for dp, dn, filenames in os.walk(src_path):
    for f in filenames:
        fp = os.path.join(dp, f)
        size = os.path.getsize(fp)
        print(f'  {os.path.relpath(fp, src_path)} ({size} bytes)')

# Check if there's also a desktop/ui at top level
print()
print('=== All desktop/ui dirs ===')
for dp, dn, filenames in os.walk(os.path.join(root, 'desktop')):
    if '/ui' in dp and '__pycache__' not in dp:
        rel = os.path.relpath(dp, root)
        print(f'  {rel}/')

print()
print('=== backend/ (non-venv, non-pycache) files ===')
backend_root = os.path.join(root, 'backend')
for dp, dn, filenames in os.walk(backend_root):
    if '.venv' in dp or '__pycache__' in dp:
        continue
    for f in filenames:
        fp = os.path.join(dp, f)
        rel = os.path.relpath(fp, backend_root)
        print(f'  {rel} ({os.path.getsize(fp)} bytes)')
