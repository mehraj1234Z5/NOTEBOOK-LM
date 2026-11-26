from notebooklm import NotebookLMClient, Notebook, Source
import inspect

print("=" * 60)
print("NotebookLMClient Initialization")
print("=" * 60)
print(inspect.signature(NotebookLMClient.__init__))

print("\n" + "=" * 60)
print("NotebookLMClient Public Methods and Attributes")
print("=" * 60)
for name in sorted(dir(NotebookLMClient)):
    if not name.startswith('_'):
        attr = getattr(NotebookLMClient, name)
        if callable(attr):
            try:
                sig = inspect.signature(attr)
                print(f"{name}{sig}")
            except:
                print(f"{name}(...)")
        else:
            print(f"{name} (property/attribute)")

print("\n" + "=" * 60)
print("Notebook Methods")
print("=" * 60)
for name in sorted(dir(Notebook)):
    if not name.startswith('_'):
        attr = getattr(Notebook, name)
        if callable(attr):
            try:
                sig = inspect.signature(attr)
                print(f"{name}{sig}")
            except:
                print(f"{name}(...)")

print("\n" + "=" * 60)
print("Source and related types")
print("=" * 60)
print(f"Source: {Source}")

# Try to get docstrings
print("\n" + "=" * 60)
print("NotebookLMClient docstring")
print("=" * 60)
print(NotebookLMClient.__doc__)
