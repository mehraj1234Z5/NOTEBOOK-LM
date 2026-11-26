"""Inspect NotebookLMClient sub-APIs."""
import inspect
from notebooklm import NotebookLMClient

# Get the type hints to see what sub-APIs exist
print("NotebookLMClient annotations and type info:")
if hasattr(NotebookLMClient, '__annotations__'):
    for name, type_hint in NotebookLMClient.__annotations__.items():
        print(f"  {name}: {type_hint}")

print("\n" + "=" * 60)
print("Looking for API classes in notebooklm module:")
print("=" * 60)

from notebooklm import types
import notebooklm

# Find API classes
api_classes = []
for name in dir(notebooklm):
    obj = getattr(notebooklm, name)
    if inspect.isclass(obj) and ('API' in name or 'api' in name.lower()):
        api_classes.append(name)

for cls_name in sorted(api_classes):
    print(f"\n{cls_name}:")
    cls = getattr(notebooklm, cls_name)
    # List public methods
    methods = []
    for method_name in dir(cls):
        if not method_name.startswith('_'):
            attr = getattr(cls, method_name)
            if callable(attr):
                methods.append(method_name)
    for m in sorted(methods)[:10]:  # First 10 methods
        print(f"  - {m}")
    if len(methods) > 10:
        print(f"  ... and {len(methods) - 10} more")

print("\n" + "=" * 60)
print("Looking for Async context managers and utils:")
print("=" * 60)

# Check what's available on NotebookLMClient
from notebooklm.client import NotebookLMClient as Client
for name in dir(Client):
    if 'notebook' in name.lower() or 'source' in name.lower() or 'artifact' in name.lower():
        print(f"  {name}")
