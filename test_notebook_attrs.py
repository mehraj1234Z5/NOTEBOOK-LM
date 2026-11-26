"""Test script to inspect Notebook object attributes."""
import asyncio
from notebooklm import NotebookLMClient


async def test():
    async with NotebookLMClient.from_storage() as client:
        nbs = await client.notebooks.list()
        if nbs:
            nb = nbs[0]
            print("Notebook object type:", type(nb))
            print("\nNon-private attributes:")
            attrs = [a for a in dir(nb) if not a.startswith('_')]
            for attr in attrs:
                print(f"  - {attr}")
            
            print("\nKey values:")
            print(f"  title: {getattr(nb, 'title', 'N/A')}")
            print(f"  name: {getattr(nb, 'name', 'N/A')}")
            print(f"  notebook_id: {getattr(nb, 'notebook_id', 'N/A')}")
            print(f"  display_name: {getattr(nb, 'display_name', 'N/A')}")
        else:
            print("No notebooks found")


asyncio.run(test())
