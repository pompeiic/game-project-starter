"""Probe the isolated game tool environment without reading project content."""
import asyncio
import json
from pathlib import Path
import struct
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.async_api import async_playwright


def triangle(path):
    # A self-contained GLB with one triangle and no external dependencies.
    vertices = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    data = {
        "asset": {"version": "2.0"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(vertices)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(vertices)}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3,
                       "type": "VEC3", "min": [0, 0, 0], "max": [1, 1, 0]}],
    }
    header = json.dumps(data).encode()
    header += b" " * (-len(header) % 4)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(vertices),
                                 len(header), b"JSON") + header +
                     struct.pack("<I4s", len(vertices), b"BIN\0") + vertices)


async def verify(server, blender):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        try:
            page = await browser.new_page()
            await page.set_content("<button onclick='this.textContent=42'>Start</button>")
            await page.get_by_role("button").click()
            if await page.get_by_role("button").inner_text() != "42":
                raise RuntimeError("Browser input check failed")
        finally:
            await browser.close()
    print("PASS Playwright and local Edge")
    with tempfile.TemporaryDirectory(prefix="Game tools ") as folder:
        source = Path(folder) / "ArtSource"
        source.mkdir()
        triangle(source / "sample.glb")
        params = StdioServerParameters(command=sys.executable, args=["-I", server, folder, blender])
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                found = await session.call_tool("find_parts", {"query": "sample"})
                if found.isError or (found.structuredContent or json.loads(found.content[0].text))["files"] != ["sample.glb"]:
                    raise RuntimeError("Blender project inventory failed")
                result = await session.call_tool("assemble", {"parts": [{"file": "sample.glb"}]})
                if result.isError:
                    raise RuntimeError(result.content[0].text)
                name = (result.structuredContent or json.loads(result.content[0].text))["assembly"]
                preview = await session.call_tool("preview", {"assembly": name})
                if preview.isError or preview.content[0].mimeType != "image/png":
                    raise RuntimeError("Missing Blender PNG")
    print("PASS Blender MCP inventory, background assembly and preview")


if __name__ == "__main__":
    asyncio.run(verify(*sys.argv[1:]))
