"""Detailed API inspection."""
import inspect
from notebooklm import NotebookLMClient, Notebook

print("NotebookLMClient instance attributes (would be available after client creation):")
print("""
The NotebookLMClient has these sub-APIs:
- notebooks: NotebooksAPI for notebook operations
- sources: SourcesAPI for source management
- artifacts: ArtifactsAPI for AI-generated content
- chat: ChatAPI for conversations
- research: ResearchAPI for web/drive research
- notes: NotesAPI for user notes
- mind_maps: MindMapsAPI for note-backed and interactive mind maps
- settings: SettingsAPI for user settings
- sharing: SharingAPI for notebook sharing
- labels: LabelsAPI for source labels
- collections: CollectionsAPI for account-level notebook collections
""")

print("\nNotebook class docstring:")
print(Notebook.__doc__)

print("\n" + "=" * 60)
print("Checking Notebook properties:")
print("=" * 60)

# Try to get property names
for name, prop in inspect.getmembers(Notebook, lambda x: isinstance(x, property)):
    print(f"Property: {name}")

print("\n" + "=" * 60)
print("All public attributes on Notebook:")
print("=" * 60)
for name in dir(Notebook):
    if not name.startswith('_'):
        print(f"  {name}")
