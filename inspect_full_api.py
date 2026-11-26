"""Inspect specific API methods."""
from notebooklm import NotebookLMClient
import inspect

# Get type annotations to find API classes
api_mapping = {
    'notebooks': 'NotebooksAPI',
    'sources': 'SourcesAPI',
    'artifacts': 'ArtifactsAPI',
    'chat': 'ChatAPI',
}

print("=" * 60)
print("Looking for API classes")
print("=" * 60)

# Try to import the API classes directly
try:
    from notebooklm._notebooks import NotebooksAPI
    print("\nNotebooksAPI methods:")
    for name in dir(NotebooksAPI):
        if not name.startswith('_') and callable(getattr(NotebooksAPI, name)):
            try:
                sig = inspect.signature(getattr(NotebooksAPI, name))
                print(f"  {name}{sig}")
            except:
                print(f"  {name}(...)")
except ImportError as e:
    print(f"Could not import NotebooksAPI: {e}")

try:
    from notebooklm._sources import SourcesAPI
    print("\nSourcesAPI methods:")
    for name in dir(SourcesAPI):
        if not name.startswith('_') and callable(getattr(SourcesAPI, name)):
            try:
                sig = inspect.signature(getattr(SourcesAPI, name))
                print(f"  {name}{sig}")
            except:
                print(f"  {name}(...)")
except ImportError as e:
    print(f"Could not import SourcesAPI: {e}")

try:
    from notebooklm._artifacts import ArtifactsAPI
    print("\nArtifactsAPI methods:")
    for name in dir(ArtifactsAPI):
        if not name.startswith('_') and callable(getattr(ArtifactsAPI, name)):
            try:
                sig = inspect.signature(getattr(ArtifactsAPI, name))
                print(f"  {name}{sig}")
            except:
                print(f"  {name}(...)")
except ImportError as e:
    print(f"Could not import ArtifactsAPI: {e}")

try:
    from notebooklm._chat import ChatAPI
    print("\nChatAPI methods:")
    for name in dir(ChatAPI):
        if not name.startswith('_') and callable(getattr(ChatAPI, name)):
            try:
                sig = inspect.signature(getattr(ChatAPI, name))
                print(f"  {name}{sig}")
            except:
                print(f"  {name}(...)")
except ImportError as e:
    print(f"Could not import ChatAPI: {e}")
