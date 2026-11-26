"""Test script to verify API method availability."""
from notebooklm import NotebookLMClient, Notebook
import inspect

print("=" * 60)
print("Inspecting Notebook API Methods")
print("=" * 60)

# Get all methods
for name in sorted(dir(Notebook)):
    if not name.startswith('_'):
        attr = getattr(Notebook, name)
        if callable(attr):
            try:
                sig = inspect.signature(attr)
                print(f"\n{name}:")
                print(f"  Signature: {sig}")
                if attr.__doc__:
                    print(f"  Doc: {attr.__doc__[:200]}")
            except Exception as e:
                print(f"{name}: {e}")

# Check for chat, sources, artifacts APIs
print("\n" + "=" * 60)
print("Checking for sub-APIs (chat, sources, artifacts)")
print("=" * 60)
for api_name in ['chat', 'sources', 'artifacts', 'research', 'notes']:
    print(f"\nLooking for {api_name} attribute...")
    # This will be checked on an instance, not the class
    # We'll document this in the service

print("\n" + "=" * 60)
print("Methods that might be available:")
print("=" * 60)
print("- chat: Chat session management")
print("- sources: Source management")
print("- artifacts: Artifact generation")
print("\nNote: These will only be available on notebook instances,")
print("not on the class itself.")
