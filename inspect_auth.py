from notebooklm import NotebookLMClient
import inspect

# Try to get more details about the sub-APIs
print("=" * 60)
print("NotebookLMClient Sub-APIs (would be accessed on an instance)")
print("=" * 60)

# Print documented sub-APIs from docstring
doc = NotebookLMClient.__doc__
print(doc)

# Try to find what attributes we need to construct AuthTokens
print("\n" + "=" * 60)
print("AuthTokens")
print("=" * 60)
from notebooklm import AuthTokens
print(f"AuthTokens: {AuthTokens}")
print(f"AuthTokens signature: {inspect.signature(AuthTokens.__init__)}")

# Check what auth module provides
print("\n" + "=" * 60)
print("Auth Module")
print("=" * 60)
from notebooklm import auth
for name in dir(auth):
    if not name.startswith('_'):
        print(f"  {name}")
